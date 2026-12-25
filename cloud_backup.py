"""Cloud の保存データのバックアップ／選択的な復元（Streamlit に依存しない処理だけ）。

方針（2026-12-04 試作）
- バックアップは読み取りだけ。対象ファイルを ZIP に入れて返すだけで、どのファイルも書き換えない。
- 入れるのは許可リストのファイルだけ。画像・素材・出力・Secrets（.env / .streamlit）は入れない。
- 「復元できる」のは Cloud のコンテナ内にしか保存されないファイルだけ（DATA_FILES）。
  店舗一覧（store_settings/_*.json）と、Cloud が保存のたびに GitHub へ送る4ファイル（GH_SYNCED）は
  「参考」として入れるだけで、復元の対象にしない（古いバックアップで GitHub の新しい内容を戻さないため）。
- 復元はファイルを丸ごと上書きしない。JSON の一番上のキー（店舗設定は設定項目、入力値は Excel/店舗、
  X投稿は配置キー）ごとに選んだものだけを、今のファイルへ差し込む。選ばなかったキー・今だけにあるキーは触らない。
- 書き込みの前に、変わるファイルの今の中身を退避 ZIP にまとめる。書き込みは一時ファイル→置き換えで、
  途中で失敗したら置き換え済みのファイルを退避した中身へ戻す。
"""
from __future__ import annotations

import contextlib
import copy
import datetime as _dt
import hashlib
import io
import json
import os
import re
import threading
import zipfile

FORMAT = "guild-cloud-backup"
VERSION = 1

# 2026-12-18：auto_page_inputs.json の「読む→更新→書く」を同じプロセスの中で1つずつにする鍵。
# アプリ（streamlit_app.py の保存）・Cloud自動復元（cloud_autosave）・手動復元（apply_restore）が同じ鍵を使う。
# Streamlit は画面の再実行のたびに streamlit_app.py を読み直すため、鍵は読み直されないこのモジュールに置く。
# 対象は auto_page_inputs.json だけ（他のファイルには鍵を掛けない）。
# 2026-12-22：auto_page_persistent_inputs.json・article_page_inputs.json にも同じ鍵を使う（Cloud 自動保存の書き戻しと排他）。
AUTO_INPUTS_REL = "auto_page_inputs.json"
_AUTO_INPUTS_LOCK = threading.RLock()
# 2026-12-25：X投稿の配置（_tmp_xpost/layouts.json）も同じ鍵（アプリの保存・自動保存の書き戻し・手動復元で排他）。
LOCKED_RELS = frozenset({AUTO_INPUTS_REL, "auto_page_persistent_inputs.json", "article_page_inputs.json",
                         "_tmp_xpost/layouts.json"})


def is_locked_rel(rel) -> bool:
    """共有の鍵を使うファイルか。2026-12-22：store_settings 直下の店舗ごとの設定（_ で始まる店舗一覧は除く）も対象。"""
    if rel in LOCKED_RELS:
        return True
    if not isinstance(rel, str):
        return False
    parts = rel.split("/")
    return len(parts) == 2 and parts[0] == STORE_DIR and _is_store_data_name(parts[1])


def file_lock(rel: str):
    """鍵の対象（is_locked_rel）なら共有の鍵、それ以外は何もしない文脈を返す（with で使う）。"""
    return _AUTO_INPUTS_LOCK if is_locked_rel(rel) else contextlib.nullcontext()


def files_lock(rels):
    """複数ファイルをまとめて書くとき：1つでも鍵の対象に入っていれば共有の鍵。"""
    return _AUTO_INPUTS_LOCK if any(is_locked_rel(r) for r in rels) else contextlib.nullcontext()

# 復元できるファイル（Cloud のコンテナ内にしか保存されない）
DATA_FILES = (
    "auto_page_inputs.json",
    "auto_page_persistent_inputs.json",
    "article_page_inputs.json",
    "wrt_machines.json",
    "_tmp_xpost/layouts.json",
)
STORE_DIR = "store_settings"
# Cloud が保存のたびに GitHub API で送っている（＝GitHub が正）。参考として入れるだけ
GH_SYNCED = ("weekly_items.json", "rote_machines.json", "article_shared_inputs.json", "work_progress.json")

# 上限（ZIP 爆弾・誤ったファイル対策）
MAX_ZIP_BYTES = 30 * 1024 * 1024
MAX_ENTRIES = 400
MAX_ENTRY_BYTES = 10 * 1024 * 1024
MAX_TOTAL_BYTES = 60 * 1024 * 1024
MAX_RATIO = 200

_STORE_FN_RE = re.compile(r"^[^/\\:*?\"<>|\x00-\x1f]+\.json$")


def _is_store_data_name(fn: str) -> bool:
    return bool(_STORE_FN_RE.match(fn)) and not fn.startswith((".", "_")) and ".." not in fn


def _is_registry_name(fn: str) -> bool:
    return bool(_STORE_FN_RE.match(fn)) and fn.startswith("_") and ".." not in fn


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def collect_targets(base_dir: str) -> list[dict]:
    """バックアップに入れるファイルの一覧（存在するものだけ）。読み取りのみ。"""
    out = []
    for rel in DATA_FILES:
        if os.path.isfile(os.path.join(base_dir, rel)):
            out.append({"path": rel, "role": "data"})
    sd = os.path.join(base_dir, STORE_DIR)
    if os.path.isdir(sd):
        for fn in sorted(os.listdir(sd)):
            if not os.path.isfile(os.path.join(sd, fn)):
                continue
            if _is_store_data_name(fn):
                out.append({"path": f"{STORE_DIR}/{fn}", "role": "data"})
            elif _is_registry_name(fn):
                out.append({"path": f"{STORE_DIR}/{fn}", "role": "reference"})
    for rel in GH_SYNCED:
        if os.path.isfile(os.path.join(base_dir, rel)):
            out.append({"path": rel, "role": "reference"})
    return out


def build_backup(base_dir: str, now: "_dt.datetime | None" = None, note: str = "") -> tuple[bytes, dict]:
    """バックアップ ZIP（bytes）と manifest を返す。どのファイルも変更しない。"""
    now = now or _dt.datetime.now()
    files = []
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for t in collect_targets(base_dir):
            with open(os.path.join(base_dir, t["path"]), "rb") as fh:
                data = fh.read()
            arc = ("data/" if t["role"] == "data" else "reference/") + t["path"]
            zf.writestr(arc, data)
            files.append({"path": t["path"], "role": t["role"], "sha256": _sha(data), "size": len(data)})
        manifest = {"format": FORMAT, "version": VERSION,
                    "created_at": now.strftime("%Y-%m-%dT%H:%M:%S"), "note": note[:200], "files": files}
        zf.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=1))
    return buf.getvalue(), manifest


class BackupError(Exception):
    pass


def _allowed_arc(name: str) -> "tuple[str, str] | None":
    """ZIP 内の名前 → (role, 相対パス)。許可されない名前は None。"""
    if name == "manifest.json":
        return ("manifest", name)
    if "\\" in name or name.startswith("/") or "\x00" in name or ":" in name:
        return None
    parts = name.split("/")
    if any(p in ("", ".", "..") for p in parts):
        return None
    if parts[0] not in ("data", "reference"):
        return None
    role = parts[0]
    rel = "/".join(parts[1:])
    if role == "data":
        if rel in DATA_FILES:
            return (role, rel)
        if len(parts) == 3 and parts[1] == STORE_DIR and _is_store_data_name(parts[2]):
            return (role, rel)
        return None
    if rel in GH_SYNCED:
        return (role, rel)
    if len(parts) == 3 and parts[1] == STORE_DIR and _is_registry_name(parts[2]):
        return (role, rel)
    return None


def inspect_backup(zip_bytes: bytes) -> dict:
    """ZIP を検査して中身を返す。不正なら BackupError（何も書き込まない）。
    戻り値: {"manifest": dict, "data": {相対パス: dict}, "reference": {相対パス: bytes}}"""
    if not isinstance(zip_bytes, (bytes, bytearray)) or not zip_bytes:
        raise BackupError("ファイルが空です")
    if len(zip_bytes) > MAX_ZIP_BYTES:
        raise BackupError(f"ファイルが大きすぎます（{len(zip_bytes):,} bytes）")
    try:
        zf = zipfile.ZipFile(io.BytesIO(zip_bytes))
    except zipfile.BadZipFile:
        raise BackupError("ZIP ファイルではありません")
    with zf:
        infos = zf.infolist()
        if len(infos) > MAX_ENTRIES:
            raise BackupError(f"ファイル数が多すぎます（{len(infos)}）")
        names = [i.filename for i in infos]
        if len(names) != len(set(names)):
            raise BackupError("同じ名前のファイルが重複しています")
        total = 0
        for i in infos:
            if i.is_dir():
                raise BackupError(f"想定外のフォルダがあります：{i.filename}")
            if i.flag_bits & 0x1:
                raise BackupError("暗号化された ZIP には対応していません")
            if _allowed_arc(i.filename) is None:
                raise BackupError(f"想定外のファイルがあります：{i.filename}")
            if i.file_size > MAX_ENTRY_BYTES:
                raise BackupError(f"大きすぎるファイルがあります：{i.filename}")
            if i.compress_size and i.file_size / max(1, i.compress_size) > MAX_RATIO:
                raise BackupError(f"圧縮率が異常なファイルがあります：{i.filename}")
            total += i.file_size
        if total > MAX_TOTAL_BYTES:
            raise BackupError("展開後の合計サイズが大きすぎます")
        if "manifest.json" not in names:
            raise BackupError("manifest.json がありません（このアプリのバックアップではありません）")
        try:
            man = json.loads(zf.read("manifest.json").decode("utf-8"))
        except Exception:
            raise BackupError("manifest.json を読めません")
        if not isinstance(man, dict) or man.get("format") != FORMAT:
            raise BackupError("このアプリのバックアップ形式ではありません")
        if man.get("version") != VERSION:
            raise BackupError(f"対応していない版です（version={man.get('version')}）")
        mf = man.get("files")
        if not isinstance(mf, list):
            raise BackupError("manifest の files が不正です")
        listed = {}
        for f in mf:
            if not isinstance(f, dict) or f.get("role") not in ("data", "reference") or not isinstance(f.get("path"), str):
                raise BackupError("manifest の files が不正です")
            arc = f["role"] + "/" + f["path"]
            if _allowed_arc(arc) is None:
                raise BackupError(f"manifest に想定外のファイルがあります：{f['path']}")
            listed[arc] = f
        in_zip = {n for n in names if n != "manifest.json"}
        missing = sorted(set(listed) - in_zip)
        extra = sorted(in_zip - set(listed))
        if missing:
            raise BackupError("バックアップに欠けているファイルがあります：" + "、".join(missing))
        if extra:
            raise BackupError("manifest に無いファイルがあります：" + "、".join(extra))
        data, ref, broken = {}, {}, []
        for arc, f in listed.items():
            b = zf.read(arc)
            if _sha(b) != f.get("sha256") or len(b) != f.get("size"):
                raise BackupError(f"中身が manifest と一致しません（壊れています）：{arc}")
            if f["role"] == "data":
                # バックアップした時点で壊れていたファイルは、そのファイルだけ復元できない扱い（他は使える）
                try:
                    obj = json.loads(b.decode("utf-8"))
                except Exception:
                    broken.append(f["path"])
                    continue
                if not isinstance(obj, dict):
                    broken.append(f["path"])
                    continue
                data[f["path"]] = obj
            else:
                ref[f["path"]] = b
    return {"manifest": man, "data": data, "reference": ref, "broken": broken}


def _load_current(base_dir: str, rel: str) -> "tuple[dict | None, str]":
    p = os.path.join(base_dir, rel)
    if not os.path.exists(p):
        return {}, "なし"
    try:
        with open(p, encoding="utf-8") as fh:
            obj = json.load(fh)
    except Exception:
        return None, "読めない"
    if not isinstance(obj, dict):
        return None, "形式が違う"
    return obj, "あり"


def known_stores(base_dir: str, extra: "set[str] | None" = None) -> set:
    """今の店舗一覧（store_settings/_*.json の stores のキー＋呼び出し側が渡す既存店舗）。"""
    names = set(extra or ())
    sd = os.path.join(base_dir, STORE_DIR)
    if os.path.isdir(sd):
        for fn in os.listdir(sd):
            if _is_registry_name(fn):
                try:
                    with open(os.path.join(sd, fn), encoding="utf-8") as fh:
                        st_ = (json.load(fh) or {}).get("stores") or {}
                    if isinstance(st_, dict):
                        names.update(st_.keys())
                except Exception:
                    pass
    return names


def plan_restore(base_dir: str, inspected: dict, known: "set | None" = None) -> list[dict]:
    """ファイルごと・キーごとの比較結果。書き込みはしない。
    status: same（同じ）/ backup_only（バックアップにだけある）/ differs（違う）/ current_only（今だけ・触らない）"""
    plans = []
    for rel in sorted(inspected["data"]):
        bk = inspected["data"][rel]
        cur, state = _load_current(base_dir, rel)
        units = []
        if cur is not None:
            for k in sorted(set(bk) | set(cur), key=str):
                if k in bk and k in cur:
                    stt = "same" if bk[k] == cur[k] else "differs"
                elif k in bk:
                    stt = "backup_only"
                else:
                    stt = "current_only"
                units.append({"key": k, "status": stt})
        store = rel[len(STORE_DIR) + 1:-5] if rel.startswith(STORE_DIR + "/") else None
        plans.append({"path": rel, "current_state": state, "units": units,
                      "store": store,
                      "unknown_store": bool(store and known is not None and store not in known)})
    return plans


def apply_restore(base_dir: str, inspected: dict, selections: "dict[str, list]",
                  now: "_dt.datetime | None" = None, _fail_on: "str | None" = None) -> dict:
    """auto_page_inputs.json を含むときは、アプリの保存と同じ鍵の中で「今の中身を読む→置き換える」を行う（2026-12-18）。"""
    with files_lock(selections):
        return _apply_restore_unlocked(base_dir, inspected, selections, now=now, _fail_on=_fail_on)


def _apply_restore_unlocked(base_dir: str, inspected: dict, selections: "dict[str, list]",
                            now: "_dt.datetime | None" = None, _fail_on: "str | None" = None) -> dict:
    """選んだキーだけを今のファイルへ差し込む。selections = {相対パス: [キー, ...]}。
    書く前に変わるファイルの今の中身を退避 ZIP へ保存。途中で失敗したら置き換え済みを元へ戻す。
    戻り値: {"written": [...], "snapshot": 退避ZIPのパス}"""
    now = now or _dt.datetime.now()
    data = inspected["data"]
    jobs = []
    for rel, keys in selections.items():
        if rel not in data:
            raise BackupError(f"バックアップに無いファイルです：{rel}")
        if _allowed_arc("data/" + rel) is None:
            raise BackupError(f"復元できないファイルです：{rel}")
        keys = [k for k in dict.fromkeys(keys)]
        if not keys:
            continue
        miss = [k for k in keys if k not in data[rel]]
        if miss:
            raise BackupError(f"バックアップに無いキーです：{rel} {miss}")
        cur, state = _load_current(base_dir, rel)
        if cur is None:
            raise BackupError(f"今のファイルが読めないため、このファイルは復元しません：{rel}")
        merged = copy.deepcopy(cur)
        for k in keys:
            merged[k] = copy.deepcopy(data[rel][k])
        if merged == cur:
            continue
        jobs.append((rel, merged, state))
    if not jobs:
        return {"written": [], "snapshot": None}
    # 退避（変わるファイルの今の中身）
    snap_dir = os.path.join(base_dir, "_cloud_backup")
    os.makedirs(snap_dir, exist_ok=True)
    snap = os.path.join(snap_dir, "restore_before_" + now.strftime("%Y%m%d_%H%M%S_%f") + ".zip")
    with zipfile.ZipFile(snap, "w", zipfile.ZIP_DEFLATED) as zf:
        for rel, _m, state in jobs:
            p = os.path.join(base_dir, rel)
            if os.path.exists(p):
                zf.write(p, rel)
    # 一時ファイルへ全部書いてから置き換える
    tmps = []
    try:
        for rel, merged, _s in jobs:
            p = os.path.join(base_dir, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            tp = p + ".restore_tmp"
            with open(tp, "w", encoding="utf-8") as fh:
                json.dump(merged, fh, ensure_ascii=False, indent=2)
            tmps.append((rel, tp))
    except Exception as e:
        for _r, tp in tmps:
            try:
                os.remove(tp)
            except Exception:
                pass
        raise BackupError(f"一時ファイルの作成に失敗しました（何も変更していません）：{e}")
    done = []
    try:
        for rel, tp in tmps:
            if _fail_on == rel:
                raise OSError("テスト用の失敗")
            os.replace(tp, os.path.join(base_dir, rel))
            done.append(rel)
    except Exception as e:
        # 置き換え済みを退避した中身へ戻す（元が無かったファイルは消す）
        with zipfile.ZipFile(snap) as zf:
            saved = set(zf.namelist())
            for rel in done:
                p = os.path.join(base_dir, rel)
                if rel in saved:
                    with open(p, "wb") as fh:
                        fh.write(zf.read(rel))
                elif os.path.exists(p):
                    os.remove(p)
        for _r, tp in tmps:
            if os.path.exists(tp):
                os.remove(tp)
        raise BackupError(f"書き込み中に失敗したため、復元前の状態へ戻しました：{e}")
    return {"written": done, "snapshot": snap}


# ── 管理者パスワード（Secrets を追加せずに導入するための方式・2026-12-04 追加）──
# パスワードそのものはどこにも保存しない。PBKDF2-SHA256 のハッシュと塩だけを
# リポジトリの cloud_backup_admin.json に置く（リポジトリは公開なので、推測できない長い乱数のパスワードが前提）。
ADMIN_FILE = "cloud_backup_admin.json"
ADMIN_MIN_LEN = 20
ADMIN_ITER = 600_000


def make_admin_record(password: str, salt: "bytes | None" = None, iterations: int = ADMIN_ITER) -> dict:
    if not isinstance(password, str) or len(password) < ADMIN_MIN_LEN:
        raise BackupError(f"パスワードは {ADMIN_MIN_LEN} 文字以上にしてください")
    salt = salt or os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, int(iterations))
    return {"format": "guild-cloud-backup-admin", "version": 1, "algo": "pbkdf2_sha256",
            "iterations": int(iterations), "salt": salt.hex(), "hash": dk.hex()}


def load_admin_record(base_dir: str) -> "dict | None":
    p = os.path.join(base_dir, ADMIN_FILE)
    try:
        with open(p, encoding="utf-8") as fh:
            rec = json.load(fh)
    except Exception:
        return None
    ok = (isinstance(rec, dict) and rec.get("format") == "guild-cloud-backup-admin" and rec.get("version") == 1
          and rec.get("algo") == "pbkdf2_sha256" and isinstance(rec.get("iterations"), int)
          and rec["iterations"] >= 100_000 and isinstance(rec.get("salt"), str) and isinstance(rec.get("hash"), str))
    return rec if ok else None


def verify_admin(password: str, rec: dict) -> bool:
    import hmac
    try:
        salt = bytes.fromhex(rec["salt"])
        want = bytes.fromhex(rec["hash"])
        got = hashlib.pbkdf2_hmac("sha256", str(password).encode("utf-8"), salt, int(rec["iterations"]))
    except Exception:
        return False
    return hmac.compare_digest(got, want)


# ── セッションをまたぐ失敗回数の制限（2026-12-04 追加）──
# ページを開き直す（新しいセッション）と、セッション単位の5回制限はやり直せてしまう。
# そこで、アプリ全体（全セッション共通）で「15分間に10回失敗したら15分間はだれも試せない」にする。
# 記録はプロセス内のメモリ（全セッション共有）と _cloud_backup/auth_fail.json の両方（プロセスが変わっても残す）。
# 記録するのは失敗した時刻だけ（入力されたパスワードは記録しない）。
AUTH_WINDOW_SEC = 15 * 60
AUTH_MAX_FAIL = 10
_AUTH_MEM: "dict[str, list[float]]" = {}      # アプリのフォルダごと（本番は1つ）


def _auth_path(base_dir: str) -> str:
    return os.path.join(base_dir, "_cloud_backup", "auth_fail.json")


def _auth_load(base_dir: str, now: float) -> "list[float]":
    ts = list(_AUTH_MEM.get(os.path.abspath(base_dir), []))
    try:
        with open(_auth_path(base_dir), encoding="utf-8") as fh:
            ts += [float(x) for x in (json.load(fh) or []) if isinstance(x, (int, float))]
    except Exception:
        pass
    return sorted({t for t in ts if now - AUTH_WINDOW_SEC < t <= now + 5})


def auth_locked(base_dir: str, now: "float | None" = None) -> "float":
    """ロック中なら解除までの秒数、ロックされていなければ 0。"""
    import time as _t
    now = _t.time() if now is None else now
    ts = _auth_load(base_dir, now)
    if len(ts) >= AUTH_MAX_FAIL:
        return max(1.0, ts[-AUTH_MAX_FAIL] + AUTH_WINDOW_SEC - now)
    return 0.0


def auth_record_fail(base_dir: str, now: "float | None" = None) -> None:
    import time as _t
    now = _t.time() if now is None else now
    ts = _auth_load(base_dir, now) + [now]
    _AUTH_MEM[os.path.abspath(base_dir)] = ts[-50:]
    try:
        os.makedirs(os.path.dirname(_auth_path(base_dir)), exist_ok=True)
        tmp = _auth_path(base_dir) + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(ts[-50:], fh)
        os.replace(tmp, _auth_path(base_dir))
    except Exception:
        pass        # 書けなくてもメモリ側の制限は効く
