"""Cloud の保存データの自動保存・自動復元（Streamlit に依存しない処理だけ・試作 v2・2026-12-05）。

方針
- 保存先は「非公開の」GitHub リポジトリの専用ブランチ（Git Data API・force なしの早送り更新）。
  公開リポジトリ（このアプリ本体を含む）には保存しない。
- 対象は TARGET_FILES の5ファイルだけ（2026-12-10：store_settings は S00864 のため対象外・店舗一覧 `_*.json` も対象外）。
  GitHub 自動保存済みの4ファイル（cloud_backup.GH_SYNCED）・画像・素材・出力・Secrets は扱わない。
- 保存するのは「main の内容（base）から Cloud で変わった一番上のキー」だけ。各キーに base の指紋を付ける。
  base は次の順で決める（v2）：
    1. コンテナ内の git の HEAD（＝Cloud が実際に取り出した main のコミット）
    2. GitHub の main（公開リポジトリを読むだけ）
    3. どちらも取れないとき：保存データがあれば起動時の内容（従来どおり）、保存データが空（初回）なら初回保存を保留して警告
  → 導入前から Cloud にだけあった値も「main と違う」ので、初回保存の対象になる。
- 復元はキーごとの判定（新しいデータを古いデータで上書きしない）：
    今の値 == 保存値             → 何もしない
    今の値 == 保存時の base        → 保存値を書き戻す
    保存値 == 保存時の base        → 今の値を残す
    両方が変わった               → 今の値を残し、保存値は「競合」として保存先に残す（管理者が選ぶまで消さない）
- 初回（保存先が空）はファイルを書き換えない。初回保存は保存先から読み戻して SHA256 まで一致を確認する。
- 失敗したら成功と表示しない。データ消失につながりそうなとき（壊れたデータ・大量削除・未復元のまま保存）は自動処理を止めて警告する。
"""
from __future__ import annotations

import base64
import copy
import datetime as _dt
import hashlib
import json
import os
import subprocess
import threading
import time
import uuid
import zipfile

import cloud_backup as _cb

FORMAT = "guild-cloud-autosave"
VERSION = 1
PREFIX = "v1"
META_PATH = f"{PREFIX}/meta.json"
APP_REPO = "tama0520/guild-image-app"       # 公開リポジトリ。ここへは絶対に保存しない（読むのは初期データの base だけ）
DEFAULT_BRANCH = "cloud-autosave"
MAX_META_BYTES = 20 * 1024 * 1024
MAX_ENTRY_BYTES = _cb.MAX_ENTRY_BYTES
DELETE_GUARD_MIN_KEYS = 5
DELETE_GUARD_RATIO = 0.5
# 2026-12-22（A2）：main の更新で作業ツリーが HEAD に戻ったときの保存済みキーの保護
PROTECT_CONFIRM_SEC = 30.0       # 書き戻しの前に、HEAD に戻った状態が続いていることを確かめる最短時間
PROTECT_NOTICE_SEC = 120.0       # これより長く保護が続いたら管理者へ知らせる

# 自動保存の対象（2026-12-10 確定案）：この5ファイル。
# 2026-12-22：store_settings 直下の店舗ごとの JSON（_ で始まる店舗一覧は除く）も対象に加えた（is_store_rel）
TARGET_FILES = (
    "auto_page_inputs.json",
    "auto_page_persistent_inputs.json",
    "article_page_inputs.json",
    "wrt_machines.json",
    "_tmp_xpost/layouts.json",
)
assert set(TARGET_FILES) <= set(_cb.DATA_FILES)

_INDENT = {"_tmp_xpost/layouts.json": 1}   # アプリ側の書き方に合わせる（他は indent=2）


# ── 小物 ─────────────────────────────────────────────────────────────
def canon(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def git_blob_sha(b: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def entry_bytes(rel: str, key: str, value) -> bytes:
    return canon({"f": rel, "k": key, "v": value})


def key_path(rel: str, key: str) -> str:
    return f"{PREFIX}/k/" + hashlib.sha256((rel + "\0" + key).encode("utf-8")).hexdigest() + ".json"


def conflict_path(rel: str, key: str, blob: str) -> str:
    return f"{PREFIX}/c/" + hashlib.sha256((rel + "\0" + key + "\0" + blob).encode("utf-8")).hexdigest() + ".json"


def is_store_rel(rel) -> bool:
    """store_settings 直下の店舗ごとの設定（store_settings/<店舗>.json）。店舗一覧（_*.json）・下のフォルダ・不正な名前は除く。"""
    if not isinstance(rel, str):
        return False
    parts = rel.split("/")
    return len(parts) == 2 and parts[0] == _cb.STORE_DIR and _cb._is_store_data_name(parts[1])


def is_tracked_rel(rel: str) -> bool:
    if not isinstance(rel, str):
        return False
    return rel in TARGET_FILES or is_store_rel(rel)


def store_files(base_dir: str) -> list:
    sd = os.path.join(base_dir, _cb.STORE_DIR)
    if not os.path.isdir(sd):
        return []
    out = []
    for fn in sorted(os.listdir(sd)):
        rel = f"{_cb.STORE_DIR}/{fn}"
        if is_store_rel(rel) and os.path.isfile(os.path.join(sd, fn)):
            out.append(rel)
    return out


def tracked_files(base_dir: str) -> list:
    return [r for r in TARGET_FILES if os.path.isfile(os.path.join(base_dir, r))] + store_files(base_dir)


BROKEN = object()


def parse_obj(b):
    try:
        obj = json.loads(b.decode("utf-8"))
    except Exception:
        return BROKEN
    return obj if isinstance(obj, dict) else BROKEN


def read_json(base_dir: str, rel: str):
    """dict / None（ファイルなし）/ BROKEN（読めない・dict でない）"""
    p = os.path.join(base_dir, rel)
    if not os.path.exists(p):
        return None
    try:
        with open(p, "rb") as fh:
            return parse_obj(fh.read())
    except OSError:
        return BROKEN


def key_blobs(rel: str, obj) -> dict:
    if not isinstance(obj, dict):
        return {}
    return {k: git_blob_sha(entry_bytes(rel, k, v)) for k, v in obj.items()}


def file_signature(base_dir: str, rels) -> tuple:
    sig = []
    for r in rels:
        try:
            s = os.stat(os.path.join(base_dir, r))
            sig.append((r, s.st_mtime_ns, s.st_size))
        except OSError:
            sig.append((r, None, None))
    return tuple(sig)


def _scrub(msg, secrets=()) -> str:
    s = str(msg)
    for x in secrets:
        if x:
            s = s.replace(x, "***")
    return s[:300]


def _now_iso() -> str:
    return _dt.datetime.now().isoformat(timespec="seconds")


# ── 失敗の種類 ───────────────────────────────────────────────────────
class RemoteError(Exception):
    """通信・権限などの失敗"""
    kind = "network"


class RemoteAuthError(RemoteError):
    """トークンが無効・期限切れ・権限不足"""
    kind = "auth"


class RemoteConflict(RemoteError):
    """他のプロセスが先に保存した（早送りできない）"""
    kind = "conflict"


class BaseUnavailable(Exception):
    """main の初期データ（base）を取得できない"""


def _http_error(code: int, what: str) -> RemoteError:
    if code == 401:
        return RemoteAuthError(f"トークンが無効か期限切れです（HTTP 401・{what}）")
    if code == 403:
        return RemoteAuthError(f"権限が足りないか、API の回数制限です（HTTP 403・{what}）")
    if code == 404:
        return RemoteAuthError(f"保存先が見つからないか、トークンにこのリポジトリの権限がありません（HTTP 404・{what}）")
    return RemoteError(f"HTTP {code}（{what}）")


def _make_opener(opener):
    if opener is not None:
        return opener
    import urllib.request
    return urllib.request.urlopen


def _gh_json(open_, url: str, token: str, method: str = "GET", body=None, timeout: float = 10.0):
    import urllib.error
    import urllib.request
    hdr = {"Accept": "application/vnd.github+json", "User-Agent": "guild-image-app-autosave"}
    if token:
        hdr["Authorization"] = "Bearer " + token
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        hdr["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=hdr)
    with open_(req, timeout=timeout) as r:
        raw = r.read()
    return json.loads(raw) if raw else {}


# ── 保存先（非公開リポジトリ）──────────────────────────────────────────
class GitHubRemote:
    """非公開 GitHub リポジトリの専用ブランチ（Git Data API）。token はログ・例外文に出さない。"""

    def __init__(self, repo: str, token: str, branch: str = DEFAULT_BRANCH, timeout: float = 10.0, opener=None):
        self.repo = repo
        self._token = token
        self.branch = branch
        self.timeout = timeout
        self._open = _make_opener(opener)

    def _req(self, method: str, path: str, body=None, ok404: bool = False):
        import urllib.error
        what = f"{method} {path.split('?')[0][:50]}"
        try:
            return _gh_json(self._open, "https://api.github.com/repos/" + self.repo + path, self._token,
                            method, body, self.timeout)
        except urllib.error.HTTPError as e:
            if ok404 and e.code == 404:
                return None
            if e.code in (409, 422) and method == "PATCH":
                raise RemoteConflict(f"HTTP {e.code}")
            raise _http_error(e.code, what)
        except RemoteError:
            raise
        except Exception as e:
            raise RemoteError(_scrub(f"通信失敗：{type(e).__name__}（{what}）", (self._token,)))

    def check_private(self) -> None:
        j = self._req("GET", "")
        if (j.get("full_name") or self.repo).lower() == APP_REPO:
            raise RemoteError("アプリ本体のリポジトリには保存しません")
        if not isinstance(j, dict) or j.get("private") is not True:
            raise RemoteError("保存先が非公開リポジトリではないため、自動保存を使いません")
        perm = j.get("permissions")
        if isinstance(perm, dict) and perm.get("push") is False:
            raise RemoteAuthError("保存先へ書き込む権限がありません")

    def _q(self, s: str) -> str:
        import urllib.parse
        return urllib.parse.quote(s, safe="")

    def head(self):
        j = self._req("GET", "/git/ref/heads/" + self._q(self.branch), ok404=True)
        return None if j is None else j["object"]["sha"]

    def ensure_branch(self) -> str:
        h = self.head()
        if h:
            return h
        repo = self._req("GET", "")
        dj = self._req("GET", "/git/ref/heads/" + self._q(repo["default_branch"]))
        try:
            self._req("POST", "/git/refs", {"ref": "refs/heads/" + self.branch, "sha": dj["object"]["sha"]})
        except RemoteAuthError:
            raise
        except RemoteError:
            pass
        h = self.head()
        if not h:
            raise RemoteError("保存用ブランチを作れませんでした")
        return h

    def tree_entries(self, commit: str) -> dict:
        c = self._req("GET", "/git/commits/" + commit)
        t = self._req("GET", "/git/trees/" + c["tree"]["sha"] + "?recursive=1")
        if t.get("truncated"):
            raise RemoteError("保存先の一覧が大きすぎます")
        return {e["path"]: e["sha"] for e in t.get("tree", [])
                if e.get("type") == "blob" and e.get("path", "").startswith(PREFIX + "/")}

    def blob(self, sha: str) -> bytes:
        j = self._req("GET", "/git/blobs/" + sha)
        if j.get("encoding") != "base64":
            raise RemoteError("想定外のデータ形式です")
        return base64.b64decode(j.get("content", ""))

    def commit(self, parent: str, changes: dict, message: str) -> str:
        """changes = {path: bytes（新しい中身）| None（削除）| ("sha", 既存blob)}"""
        c = self._req("GET", "/git/commits/" + parent)
        tree = []
        for p, b in changes.items():
            ent = {"path": p, "mode": "100644", "type": "blob"}
            if b is None:
                ent["sha"] = None
            elif isinstance(b, tuple):
                ent["sha"] = b[1]
            else:
                ent["content"] = b.decode("utf-8")
            tree.append(ent)
        t = self._req("POST", "/git/trees", {"base_tree": c["tree"]["sha"], "tree": tree})
        nc = self._req("POST", "/git/commits", {"message": message, "tree": t["sha"], "parents": [parent]})
        self._req("PATCH", "/git/refs/heads/" + self._q(self.branch), {"sha": nc["sha"], "force": False})
        return nc["sha"]


# ── main の初期データ（base）────────────────────────────────────────────
class GitHeadBase:
    """コンテナ内の git の HEAD から読む（読み取り専用のコマンドだけ）。"""
    name = "git_head"

    def __init__(self, base_dir: str, run=None):
        self.base_dir = base_dir
        self._run = run or (lambda args: subprocess.run(args, capture_output=True, timeout=10))
        self.commit = None

    def _git(self, *a):
        r = self._run(["git", "-C", self.base_dir, *a])
        if r.returncode != 0:
            raise BaseUnavailable("git が使えません")
        return r.stdout

    def prepare(self) -> None:
        top = self._git("rev-parse", "--show-toplevel").decode("utf-8", "replace").strip()
        if os.path.normcase(os.path.realpath(top)) != os.path.normcase(os.path.realpath(self.base_dir)):
            raise BaseUnavailable("アプリのフォルダが git の最上位ではありません")
        self.commit = self._git("rev-parse", "HEAD").decode().strip()

    def load(self, rel: str, local_bytes):
        out = self._git("ls-tree", "-z", "HEAD", "--", rel)
        if not out:
            return None
        return self._git("cat-file", "blob", f"HEAD:{rel}")


class GitHubMainBase:
    """GitHub の main（公開リポジトリ）を読むだけ。手元と同じ中身なら手元をそのまま使う（通信を減らす）。"""
    name = "github_main"

    def __init__(self, token: str = "", opener=None, repo: str = APP_REPO, ref: str = "main"):
        self._token = token
        self._open = _make_opener(opener)
        self.repo, self.ref = repo, ref
        self._map = None
        self.commit = None

    def _get(self, path: str):
        import urllib.error
        url = "https://api.github.com/repos/" + self.repo + path
        try:
            return _gh_json(self._open, url, self._token)
        except urllib.error.HTTPError as e:
            if self._token and e.code in (401, 403):
                # 既存の GITHUB_TOKEN が期限切れ等：公開リポジトリなのでトークンなしで読み直す（以後もなし）
                self._token = ""
                try:
                    return _gh_json(self._open, url, "")
                except urllib.error.HTTPError as e2:
                    raise BaseUnavailable(f"main を読めません（HTTP {e2.code}）")
                except Exception as e2:
                    raise BaseUnavailable(f"main を読めません（{type(e2).__name__}）")
            raise BaseUnavailable(f"main を読めません（HTTP {e.code}）")
        except Exception as e:
            raise BaseUnavailable(_scrub(f"main を読めません（{type(e).__name__}）", (self._token,)))

    def prepare(self) -> None:
        root = self._get(f"/git/trees/{self.ref}")
        self.commit = root.get("sha")
        # 対象はリポジトリ直下（layouts.json は main に無い）と store_settings 直下（2026-12-22）
        self._map = {e["path"]: e["sha"] for e in root.get("tree", []) if e.get("type") == "blob"}
        for e in root.get("tree", []):
            if e.get("type") == "tree" and e.get("path") == _cb.STORE_DIR:
                sub = self._get(f"/git/trees/{e['sha']}")
                for s in sub.get("tree", []):
                    rel = f"{_cb.STORE_DIR}/{s.get('path')}"
                    if s.get("type") == "blob" and is_store_rel(rel):
                        self._map[rel] = s["sha"]

    def load(self, rel: str, local_bytes):
        sha = self._map.get(rel)
        if sha is None:
            return None
        if local_bytes is not None and git_blob_sha(local_bytes) == sha:
            return local_bytes
        j = self._get(f"/git/blobs/{sha}")
        b = base64.b64decode(j.get("content", ""))
        if git_blob_sha(b) != sha:
            raise BaseUnavailable(f"main の中身が一致しません：{rel}")
        return b


class ChainBase:
    """最初に使えたものを使う（git の HEAD → GitHub の main）。"""

    def __init__(self, providers):
        self.providers = list(providers)
        self.name = None
        self.commit = None
        self._p = None
        self.errors = []

    def prepare(self) -> None:
        self.errors = []
        for p in self.providers:
            try:
                p.prepare()
                self._p, self.name, self.commit = p, p.name, getattr(p, "commit", None)
                return
            except BaseUnavailable as e:
                self.errors.append(f"{p.name}: {e}")
        raise BaseUnavailable("、".join(self.errors) or "取得方法がありません")

    def load(self, rel: str, local_bytes):
        return self._p.load(rel, local_bytes)


# ── 本体 ────────────────────────────────────────────────────────────
class Engine:
    def __init__(self, base_dir: str, remote, *, base_provider=None, clock=time.time,
                 instance_id: "str | None" = None, started_at: "float | None" = None,
                 quiet_sec: float = 3.0, min_interval: float = 10.0, max_retry: int = 3,
                 head_reader=None, confirm_sec: float = PROTECT_CONFIRM_SEC):
        self.base_dir = base_dir
        self.remote = remote
        self.base_provider = base_provider
        self.clock = clock
        self.instance_id = instance_id or uuid.uuid4().hex[:12]
        self.started_at = float(started_at if started_at is not None else clock())
        self.quiet_sec, self.min_interval, self.max_retry = quiet_sec, min_interval, max_retry
        self.lock = threading.RLock()
        self.startup: dict = {}         # {rel: {key: blob}} 起動時の内容
        self.main_base = None           # {rel: {key: blob}} main の内容（取れなければ None）
        self.base_source = "startup"
        self.baseline: dict = {}        # {rel: {key: blob}} 保存の基準
        self.restored = False
        self.first_run = None           # 保存先が空だったとき {"state", "keys", "files", "verified"}
        self.halted = ""
        self.remote_head = None
        self.remote_entries: dict = {}
        self.remote_files: dict = {}
        self.remote_conflicts: dict = {}
        self.conflicts: dict = {}       # {rel: {key: info}} 管理者が選ぶまで残す保存側の値
        self.adopted: dict = {}         # {(rel, key): info} 他プロセスが保存した別キー（取り込み）
        self.status = {"state": "起動前", "last_restore": None, "last_save": None, "last_error": None,
                       "last_error_kind": None, "fail_count": 0, "last_success_at": None,
                       "warnings": [], "commits": 0, "restored_keys": 0}
        self._sig = None
        self._last_change = 0.0
        self._last_attempt = -1e18
        self._backoff = 0.0
        self._dirty = False
        # A2：{(rel, key): {"since", "kind": "revert"|"unknown", "head", "seen"}} 保存済みの値を残しているキー
        self._protect: dict = {}
        self._head_reader = head_reader or self._git_head_reader
        self.confirm_sec = confirm_sec
        self._heal_at: "float | None" = None      # 書き戻しを最後に試した時刻（保存先への問い合わせを confirm_sec に1回までにする）

    # 状態 --------------------------------------------------------------
    def _warn(self, msg: str) -> None:
        w = self.status["warnings"]
        if msg not in w:
            w.append(msg)
            del w[:-30]

    def _halt(self, msg: str) -> None:
        self.halted = msg
        self.status["state"] = "停止"
        self._warn("自動保存を停止しました：" + msg)

    def _err(self, prefix: str, e) -> str:
        msg = _scrub(e)
        self.status["last_error"] = prefix + msg
        self.status["last_error_kind"] = getattr(e, "kind", "data")
        self.status["fail_count"] += 1
        return msg

    def snapshot_status(self) -> dict:
        with self.lock:
            s = copy.deepcopy(self.status)
            s.update(halted=self.halted, restored=self.restored, instance=self.instance_id,
                     base_source=self.base_source, first_run=copy.deepcopy(self.first_run),
                     conflicts=[{"file": r, "key": k, **{x: i.get(x) for x in ("detected_at", "remote_commit", "reason")}}
                                for r, ks in self.conflicts.items() for k, i in ks.items()])
            now = self.clock()
            s["protected"] = [{"file": r, "key": k, "kind": p["kind"], "since": p["since"]}
                              for (r, k), p in self._protect.items()]
            s["protected_long"] = any(now - p["since"] >= PROTECT_NOTICE_SEC for p in self._protect.values())
            return s

    # 起動時 ------------------------------------------------------------
    def capture_startup(self) -> None:
        with self.lock:
            st_ = {}
            for rel in tracked_files(self.base_dir):
                obj = read_json(self.base_dir, rel)
                if obj is BROKEN:
                    self._warn(f"起動時に読めないファイル（自動保存の対象外）：{rel}")
                    continue
                st_[rel] = key_blobs(rel, obj)
            self.startup = st_
            self._load_main_base()
            src = self.main_base if self.main_base is not None else self.startup
            self.baseline = {r: dict(v) for r, v in src.items()}
            self._sig = file_signature(self.base_dir, tracked_files(self.base_dir))

    def _load_main_base(self) -> bool:
        if self.base_provider is None:
            return False
        try:
            self.base_provider.prepare()
            mb = {}
            rels = sorted(set(tracked_files(self.base_dir)) | set(TARGET_FILES))
            for rel in rels:
                p = os.path.join(self.base_dir, rel)
                local = None
                if os.path.isfile(p):
                    with open(p, "rb") as fh:
                        local = fh.read()
                b = self.base_provider.load(rel, local)
                if b is None:
                    continue                                   # main に無い（layouts.json・Cloud で作った店舗）→ 空
                obj = parse_obj(b)
                if obj is BROKEN:
                    raise BaseUnavailable(f"main のファイルが読めません：{rel}")
                mb[rel] = key_blobs(rel, obj)
            self.main_base = mb
            self.base_source = getattr(self.base_provider, "name", None) or "main"
            return True
        except BaseUnavailable as e:
            self.main_base = None
            self._warn("main の初期データを取得できません：" + _scrub(e))
            return False
        except Exception as e:  # 想定外でも起動は止めない
            self.main_base = None
            self._warn("main の初期データを取得できません：" + _scrub(type(e).__name__))
            return False

    def _validate_entry(self, rel, k, info, path_fn):
        if not isinstance(info, dict) or info.get("path") != path_fn(info):
            raise ValueError(f"キー情報が不正です：{rel} {k}")
        for f in ("blob", "base"):
            if info.get(f) is not None and not (isinstance(info[f], str) and len(info[f]) == 40):
                raise ValueError(f"指紋が不正です：{rel} {k}")
        if info.get("blob") is not None and not isinstance(info.get("sha256"), str):
            raise ValueError(f"SHA256 がありません：{rel} {k}")

    def _validate_meta(self, meta) -> "tuple[dict, dict]":
        if not isinstance(meta, dict) or meta.get("format") != FORMAT:
            raise ValueError("保存データの形式が違います")
        if meta.get("version") != VERSION:
            raise ValueError(f"対応していない版です（version={meta.get('version')}）")
        files = meta.get("files")
        confl = meta.get("conflicts", {})
        if not isinstance(files, dict) or not isinstance(confl, dict):
            raise ValueError("files が不正です")
        for rel, fent in files.items():
            if not is_tracked_rel(rel):
                raise ValueError(f"対象外のファイルが含まれています：{rel}")
            if not isinstance(fent, dict) or not isinstance(fent.get("keys"), dict) \
                    or not isinstance(fent.get("order"), list) or not all(isinstance(x, str) for x in fent["order"]):
                raise ValueError(f"キー一覧が不正です：{rel}")
            for k, info in fent["keys"].items():
                self._validate_entry(rel, k, info, lambda i, rel=rel, k=k: key_path(rel, k))
                if info.get("blob") == info.get("base"):
                    raise ValueError(f"変更のないキーが含まれています：{rel} {k}")
        for rel, ks in confl.items():
            if not is_tracked_rel(rel) or not isinstance(ks, dict):
                raise ValueError(f"対象外のファイルが含まれています：{rel}")
            for k, info in ks.items():
                self._validate_entry(rel, k, info, lambda i, rel=rel, k=k: conflict_path(rel, k, str(i.get("blob"))))
                if info.get("blob") is None:
                    raise ValueError(f"競合の値がありません：{rel} {k}")
        return files, confl

    def _fetch_remote(self):
        """(head, entries, files, conflicts, meta)。保存先が空なら (head or None, entries, {}, {}, None)"""
        head = self.remote.head()
        if not head:
            return None, {}, {}, {}, None
        entries = self.remote.tree_entries(head)
        msha = entries.get(META_PATH)
        if not msha:
            if any(p.startswith(PREFIX + "/") for p in entries):
                raise ValueError("保存データの目録（meta.json）がありません")
            return head, entries, {}, {}, None
        mb = self.remote.blob(msha)
        if len(mb) > MAX_META_BYTES or git_blob_sha(mb) != msha:
            raise ValueError("目録（meta.json）が壊れています")
        meta = json.loads(mb.decode("utf-8"))
        files, confl = self._validate_meta(meta)
        for rel, fent in files.items():
            for k, info in fent["keys"].items():
                if info.get("blob") is not None and entries.get(info["path"]) != info["blob"]:
                    raise ValueError(f"目録と中身が一致しません：{rel} {k}")
        for rel, ks in confl.items():
            for k, info in ks.items():
                if entries.get(info["path"]) != info["blob"]:
                    raise ValueError(f"目録と中身が一致しません（競合）：{rel} {k}")
        return head, entries, files, confl, meta

    def _load_value(self, rel: str, key: str, info: dict):
        b = self.remote.blob(info["blob"])
        if len(b) > MAX_ENTRY_BYTES:
            raise ValueError(f"大きすぎるデータ：{rel} {key}")
        if git_blob_sha(b) != info["blob"] or sha256(b) != info.get("sha256"):
            raise ValueError(f"SHA256 が一致しません（壊れています）：{rel} {key}")
        obj = json.loads(b.decode("utf-8"))
        if not isinstance(obj, dict) or obj.get("f") != rel or obj.get("k") != key or "v" not in obj:
            raise ValueError(f"中身が目録と違います：{rel} {key}")
        return obj["v"]

    def restore(self) -> dict:
        """起動時（または通信回復後・再開時）の復元。例外は外へ出さず status に記録する。"""
        with self.lock:
            res = {"ok": False, "written": [], "restored_keys": 0, "conflicts": [], "kept_local": 0, "first_run": False}
            self.status["state"] = "復元中"
            if self.main_base is None and self.base_provider is not None:
                if self._load_main_base():
                    self.baseline = {r: dict(v) for r, v in self.main_base.items()}
            try:
                self.remote.check_private()
                head, entries, files, confl, meta = self._fetch_remote()
            except (RemoteError, ValueError, json.JSONDecodeError, KeyError, TypeError) as e:
                msg = self._err("復元できません：", e)
                if isinstance(e, RemoteError):
                    self.status["state"] = "未復元（再試行待ち）"
                    self._warn("Cloud自動復元に失敗しました。復元できるまで自動保存はしません：" + msg)
                else:
                    self._halt("保存データが壊れている可能性があります：" + msg)
                return res
            # ── 初回（保存先が空）──
            if meta is None:
                if self.main_base is None:
                    self.status["state"] = "初回保存を保留（main の初期データを取得できない）"
                    self._warn("保存先が空で、main の初期データも取得できないため、初回保存を保留しています。"
                               "Cloud にある値は変更していません（手動バックアップを取ってください）")
                    self.status["last_error"] = "初回保存の保留：main の初期データを取得できません"
                    self.status["last_error_kind"] = "base"
                    return res
                self.baseline = {r: dict(v) for r, v in self.main_base.items()}
                self.remote_head, self.remote_entries, self.remote_files, self.remote_conflicts = head, entries, {}, {}
                self.restored = True
                files_now, _c = self.build_files(record=False)
                n = sum(len(v["keys"]) for v in files_now.values())
                self.first_run = {"state": "初回保存待ち", "keys": n, "files": sorted(files_now), "verified": False,
                                  "base_source": self.base_source, "base_commit": getattr(self.base_provider, "commit", None)}
                self.status["state"] = "有効（初回保存待ち）"
                self.status["last_restore"] = {"at": _now_iso(), "files": [], "keys": 0, "conflicts": 0, "kept_local": 0,
                                               "first_run": True}
                self.status["last_error"] = None
                self._dirty = True
                res.update(ok=True, first_run=True)
                return res
            # ── 保存データあり：キーごとの判断 ──
            if self.main_base is None:
                self._warn("main の初期データを取得できないため、起動時の内容を基準にしました"
                           "（停止直前に未送信だった編集は保存対象にならない可能性があります）")
            plan, orders = {}, {}
            new_base = {r: dict(v) for r, v in self.baseline.items()}
            new_conf = copy.deepcopy(confl)
            try:
                for rel, fent in files.items():
                    keys = fent["keys"]
                    orders[rel] = fent["order"]
                    cur = read_json(self.base_dir, rel)
                    if cur is BROKEN:
                        self._halt(f"今のファイルが読めないため復元しません：{rel}")
                        continue
                    cur_b = key_blobs(rel, cur)
                    start_b = self.startup.get(rel, {})
                    nb = new_base.setdefault(rel, {})
                    for k, info in keys.items():
                        L, S = cur_b.get(k), start_b.get(k)
                        D, B = info.get("blob"), info.get("base")
                        if L != S:
                            res["kept_local"] += 1          # 起動後にこの Cloud で編集された（こちらが新しい）
                            continue
                        if L == D:
                            if B is None:
                                nb.pop(k, None)
                            else:
                                nb[k] = B
                            continue
                        if L == B:
                            val = None if D is None else self._load_value(rel, k, info)
                            plan.setdefault(rel, {})[k] = ("del", None) if D is None else ("set", val)
                            if B is None:
                                nb.pop(k, None)
                            else:
                                nb[k] = B
                            continue
                        # 今の値が main とも違う＝このコンテナで保存先へ送る前に止まった Cloud の編集（保存値より新しい）。
                        # 今の値を残し、base を main にして次の保存で送る（main の基準が取れたときだけ判断できる）
                        # git の HEAD（コンテナが実際に取り出した版）のときだけ。GitHub の main は
                        # 「コンテナが main の更新をまだ取り込んでいない」場合と区別できないので競合として扱う
                        if self.main_base is not None and self.base_source == "git_head":
                            M = self.main_base.get(rel, {}).get(k)
                            if L != M:
                                res["kept_unsent"] = res.get("kept_unsent", 0) + 1
                                if M is None:
                                    nb.pop(k, None)
                                else:
                                    nb[k] = M
                                continue
                        # 両方変わった（今の値＝main の新しい値）：今の値を残す。保存値は競合として残す（削除の競合は記録だけ）
                        c = {"file": rel, "key": k, "remote_commit": head}
                        res["conflicts"].append(c)
                        if D is not None:
                            new_conf.setdefault(rel, {})[k] = {
                                "blob": D, "sha256": info.get("sha256"), "base": B,
                                "path": conflict_path(rel, k, D), "detected_at": _now_iso(),
                                "remote_commit": head, "reason": "main と Cloud の両方で変更"}
                        if L is None:
                            nb.pop(k, None)
                        else:
                            nb[k] = L
            except (RemoteError, ValueError, json.JSONDecodeError) as e:
                msg = self._err("復元できません：", e)
                if isinstance(e, RemoteError):
                    self.status["state"] = "未復元（再試行待ち）"
                    self._warn("Cloud自動復元に失敗しました：" + msg)
                else:
                    self._halt("保存データが壊れている可能性があります：" + msg)
                return res
            if self.halted:
                return res
            try:
                written = self._write_plan(plan, orders)
            except Exception as e:
                self._halt("復元の書き込みに失敗しました（復元前の状態へ戻しました）：" + _scrub(e))
                return res
            for c in res["conflicts"]:
                self._warn(f"main と Cloud の両方で変更されたため今の値を残し、保存値は競合として保管しました：{c['file']} / {c['key']}")
            self.conflicts = new_conf
            self.baseline = new_base
            self.remote_head, self.remote_entries, self.remote_files, self.remote_conflicts = head, entries, files, confl
            self.restored = True
            res.update(ok=True, written=written, restored_keys=sum(len(v) for v in plan.values()))
            self.status["restored_keys"] = res["restored_keys"]
            self.status["last_restore"] = {"at": _now_iso(), "files": written, "keys": res["restored_keys"],
                                           "conflicts": len(res["conflicts"]), "kept_local": res["kept_local"],
                                           "kept_unsent": res.get("kept_unsent", 0), "first_run": False}
            self.status["last_error"] = None
            self.status["state"] = "有効"
            self._sig = file_signature(self.base_dir, tracked_files(self.base_dir))
            self._dirty = True
            return res

    def _write_plan(self, plan: dict, orders: "dict | None" = None, expect: "dict | None" = None) -> list:
        # 2026-12-18：auto_page_inputs.json を書くときは、アプリの保存と同じ鍵の中で「今の中身を読む→置き換える」
        with _cb.files_lock(plan):
            return self._write_plan_unlocked(plan, orders, expect)

    def _write_plan_unlocked(self, plan: dict, orders: "dict | None" = None, expect: "dict | None" = None) -> list:
        jobs = []
        raw: dict = {}
        for rel, ops in plan.items():
            if expect is not None:
                _p = os.path.join(self.base_dir, rel)
                raw[rel] = open(_p, "rb").read() if os.path.isfile(_p) else None
            cur = read_json(self.base_dir, rel)
            if cur is BROKEN:
                raise ValueError(f"今のファイルが読めません：{rel}")
            if expect is not None:
                # A2：判定したときの値のままのキーだけ書く（その後に入力された値は古い値で上書きしない）
                ex = expect.get(rel) or {}
                ops = {k: o for k, o in ops.items()
                       if (git_blob_sha(entry_bytes(rel, k, cur[k])) if isinstance(cur, dict) and k in cur else None)
                       == ex.get(k, "-")}
                if not ops:
                    continue
            merged = copy.deepcopy(cur or {})
            for k, (op, v) in ops.items():
                if op == "del":
                    merged.pop(k, None)
                else:
                    merged[k] = v
            od = (orders or {}).get(rel)
            if od:
                sod = set(od)
                seq = [k for k in od if k in merged] + [k for k in merged if k not in sod]
                merged = {k: merged[k] for k in seq}
            if cur is not None and merged == cur and list(merged) == list(cur):
                continue
            jobs.append((rel, merged))
        if not jobs:
            return []
        snap_dir = os.path.join(self.base_dir, "_cloud_backup")
        os.makedirs(snap_dir, exist_ok=True)
        snap = os.path.join(snap_dir, "autorestore_before_" + _dt.datetime.now().strftime("%Y%m%d_%H%M%S_%f") + ".zip")
        with zipfile.ZipFile(snap, "w", zipfile.ZIP_DEFLATED) as zf:
            for rel, _m in jobs:
                p = os.path.join(self.base_dir, rel)
                if os.path.exists(p):
                    zf.write(p, rel)
        tmps = []
        try:
            for rel, merged in jobs:
                p = os.path.join(self.base_dir, rel)
                os.makedirs(os.path.dirname(p), exist_ok=True)
                tp = p + ".autorestore_tmp"
                with open(tp, "w", encoding="utf-8") as fh:
                    json.dump(merged, fh, ensure_ascii=False, indent=_INDENT.get(rel, 2))
                tmps.append((rel, tp))
            done = []
            try:
                for rel, tp in tmps:
                    if expect is not None:
                        _p = os.path.join(self.base_dir, rel)
                        if (open(_p, "rb").read() if os.path.isfile(_p) else None) != raw.get(rel):
                            continue                           # A2：読んだ後にファイルが変わった：書かない
                    os.replace(tp, os.path.join(self.base_dir, rel))
                    done.append(rel)
            except Exception:
                with zipfile.ZipFile(snap) as zf:
                    saved = set(zf.namelist())
                    for rel in done:
                        p = os.path.join(self.base_dir, rel)
                        if rel in saved:
                            with open(p, "wb") as fh:
                                fh.write(zf.read(rel))
                        elif os.path.exists(p):
                            os.remove(p)
                raise
        finally:
            for _r, tp in tmps:
                if os.path.exists(tp):
                    os.remove(tp)
        return done if expect is not None else [r for r, _ in jobs]

    # 保存 --------------------------------------------------------------
    def build_files(self, record: bool = True) -> "tuple[dict, dict]":
        """今のファイルと base から、保存すべき目録 files と中身 {path: bytes} を作る。"""
        files, contents = {}, {}
        rels = set(tracked_files(self.base_dir)) | set(self.baseline) | set(self.remote_files) \
            | {r for r, _k in self.adopted}
        for rel in sorted(rels):
            if not is_tracked_rel(rel):
                continue
            cur = read_json(self.base_dir, rel)
            prev = self.remote_files.get(rel)
            if cur is BROKEN:
                if prev:
                    files[rel] = prev
                if record:
                    self._warn(f"読めないファイルは保存を保留しました：{rel}")
                continue
            base = self.baseline.get(rel, {})
            cur_obj = cur or {}
            # 2026-12-10：消えたかどうかは main（base）だけでなく「保存済みの値」とも比べる
            # （layouts.json は main に無い＝base が空なので、base だけでは大量削除を止められないため）
            saved = {k for k, i in ((prev or {}).get("keys") or {}).items() if i.get("blob") is not None}
            known = set(base) | saved
            if cur is None and known:
                # ファイルそのものが無い（アプリはこの5ファイルを消さない）＝異常。削除として送らない
                if prev:
                    files[rel] = prev
                if record:
                    self._warn(f"ファイルが見つからないため保存を保留しました（保存側の値は消しません）：{rel}")
                continue
            if len(known) >= DELETE_GUARD_MIN_KEYS and len(cur_obj) < len(known) * DELETE_GUARD_RATIO:
                if prev:
                    files[rel] = prev                      # ガードは従来どおり：保存は保留（削除を送らない）
                # 2026-12-25（対策②）：main の HEAD に丸ごと戻った形のときだけ、保存は保留したまま A2 の書き戻し候補にする
                if record and not self._guard_revert(rel, cur_obj, prev):
                    self._warn(f"キーが大量に消えたため保存を保留しました（確認してください）：{rel} {len(known)}→{len(cur_obj)}")
                continue
            keys = {}
            for k in list(base) + [k for k in cur_obj if k not in base]:
                if k in cur_obj:
                    eb = entry_bytes(rel, k, cur_obj[k])
                    cb_ = git_blob_sha(eb)
                else:
                    eb, cb_ = None, None
                bb = base.get(k)
                if cb_ == bb:
                    ad = self.adopted.get((rel, k))
                    if ad is not None:
                        keys[k] = ad                      # 他プロセスが保存した別キー（こちらは未編集）
                    continue
                p = key_path(rel, k)
                keys[k] = {"blob": cb_, "sha256": sha256(eb) if eb is not None else None, "base": bb, "path": p}
                if eb is not None:
                    contents[p] = eb
            for (r2, k2), ad in self.adopted.items():
                if r2 == rel and k2 not in keys and k2 not in cur_obj and k2 not in base:
                    keys[k2] = ad
            self._guard_lost(rel, cur_obj, prev, keys, record)
            if keys:
                files[rel] = {"keys": keys, "order": list(cur_obj)}
        return files, contents

    # A2：保存済みキーの保護 -------------------------------------------------
    def _git_head_reader(self, rel: str):
        """(HEAD の commit, HEAD のファイルの中身 or None)。読めない・途中で HEAD が変わったら BaseUnavailable。"""
        def g(*a):
            r = subprocess.run(["git", "-C", self.base_dir, *a], capture_output=True, timeout=10)
            if r.returncode != 0:
                raise BaseUnavailable("git が使えません")
            return r.stdout
        c1 = g("rev-parse", "HEAD").decode().strip()
        b = g("cat-file", "blob", f"{c1}:{rel}") if g("ls-tree", "-z", c1, "--", rel) else None
        if g("rev-parse", "HEAD").decode().strip() != c1:
            raise BaseUnavailable("HEAD が途中で変わりました")
        return c1, b

    def _head_state(self, rel: str):
        """(commit, {key: blob})。判定できないときは (None, None)。"""
        try:
            commit, b = self._head_reader(rel)
        except Exception:
            return None, None
        if b is None:
            return commit, {}
        obj = parse_obj(b)
        if obj is BROKEN:
            return None, None
        return commit, key_blobs(rel, obj)

    def _guard_revert(self, rel: str, cur_obj: dict, prev) -> bool:
        """2026-12-25（対策②）：大量削除ガードに当たったファイルが「main の HEAD に丸ごと戻った」形なら、
        保存は保留したまま、保存済みの値を A2 の書き戻し候補（kind="revert"・guard=True）にする。
        書き戻しは _heal（30秒以上・2回の確認・直前の照合）に任せる。対象にしたときだけ True。

        ・対象外（False・従来どおりガードの警告だけ）：X投稿の配置／main に無いファイル／HEAD を判定できない／
          今の中身が HEAD と1キーでも違う（破損・不存在は呼び出し前に別の経路で止まる）
        ・待機中に新しい入力があり丸ごとではなくなったとき：既に候補にしたキーのうち、まだ HEAD の値のままの
          キーだけ確認を続ける（書き戻しは別キーの新しい入力を残して合わせる。同じキーの入力は書き戻さず、
          ガードが外れた後の保存で新しい値を保存し、保存値は競合として保管する＝_guard_lost の既存処理）"""
        if rel.startswith("_tmp_xpost/"):
            return False
        pk = {k: i for k, i in ((prev or {}).get("keys") or {}).items() if i.get("blob") is not None}
        if not pk:
            return False
        commit, head = self._head_state(rel)
        if not head:                                        # None＝判定できない／{}＝main に無いファイル
            return False
        cur_kb = key_blobs(rel, cur_obj)
        now = self.clock()
        mine = {k: p for (r, k), p in self._protect.items() if r == rel and p.get("guard")}
        if cur_kb == head:
            lost = [k for k, i in pk.items()
                    if cur_kb.get(k) != i["blob"] and not self._moved_to_conflict(rel, k, i, head)]
            if not lost:
                return False
            new = [k for k in lost if (rel, k) not in self._protect]
            for k in lost:
                p = self._protect.get((rel, k))
                if p is None:
                    self._protect[(rel, k)] = {"since": now, "kind": "revert", "head": commit, "seen": 1, "guard": True}
                elif p["kind"] != "revert" or p["head"] != commit:
                    p.update(kind="revert", head=commit, since=now, seen=1, guard=True)
                else:
                    p["seen"] += 1
                    p["guard"] = True
            if new:
                self._warn(f"main の内容に丸ごと戻ったため、保存を保留したまま保存値の書き戻しを待っています"
                           f"（大量削除ガード中・自動で確認します）：{rel} {len(lost)}キー")
            return True
        if mine:
            for k, p in mine.items():
                if cur_kb.get(k) != head.get(k):
                    continue                                # 同じキーに新しい入力：書き戻さない（_heal も照合で止める）
                if p["head"] != commit:
                    p.update(head=commit, since=now, seen=1)
                else:
                    p["seen"] += 1
            self._warn(f"書き戻しを待つ間に新しい入力がありました。保存値を書き戻した後に新しい入力を保存します"
                       f"（大量削除ガード中）：{rel}")
            return True
        return False

    def _keep_as_conflict(self, rel: str, k: str, info: dict, reason: str) -> None:
        """保存済みの値を既存の「競合」として残す（管理者が選ぶまで消さない）。"""
        if not info or info.get("blob") is None or k in (self.conflicts.get(rel) or {}):
            return
        self.conflicts.setdefault(rel, {})[k] = {
            "blob": info["blob"], "sha256": info.get("sha256"), "base": info.get("base"),
            "path": conflict_path(rel, k, info["blob"]), "detected_at": _now_iso(),
            "remote_commit": self.remote_head, "reason": reason}
        self._warn(f"{reason}：{rel} / {k}")

    def _moved_to_conflict(self, rel: str, k: str, info: dict, head: "dict | None") -> bool:
        """保存値を競合へ移し終えたキーか＝main 側がこのキーを変えていて、保存値が競合に保管済み（_heal と同じ判定）。
        main 側が変えていなければ、競合に同じ値があっても今も有効な保存値なので、保護を省略しない（2026-12-28）。"""
        c = (self.conflicts.get(rel) or {}).get(k) or {}
        return head is not None and c.get("blob") == info["blob"] and head.get(k) != info.get("base")

    def _guard_lost(self, rel: str, cur_obj: dict, prev, keys: dict, record: bool) -> None:
        """保存済みのキーの値が目録から外れる・変わるとき、その原因が「作業ツリーが main の HEAD に戻った」形なら
        （または HEAD を判定できないなら）保存済みの値を目録に残す（keys へ戻す）。それ以外は従来どおり。"""
        pk = ((prev or {}).get("keys") or {})
        # 外れる（消えた・base の値に戻った）または値が変わる、保存済みのキー
        lost = [k for k, i in pk.items()
                if i.get("blob") is not None and (keys.get(k) or {}).get("blob") != i["blob"]]
        now = self.clock()
        mine = {k for r, k in self._protect if r == rel and k in lost}   # まだ保護が必要なキー
        if record:
            # 保護していたキーの値が保存値へ戻った：保護を外す
            for k in [k for r, k in list(self._protect) if r == rel and k not in lost]:
                self._protect.pop((rel, k), None)
        if not lost:
            return
        commit, head = self._head_state(rel)

        def cb(k):
            return git_blob_sha(entry_bytes(rel, k, cur_obj[k])) if k in cur_obj else None
        if head is None:
            protect = {k: "unknown" for k in lost}         # 判定できない：外さずに次回もう一度判断する
        else:
            cand = [k for k in lost if cb(k) == head.get(k)]   # 今の値が HEAD の値と同じ（HEAD に戻った形）
            # 1キーだけ HEAD の値になり、HEAD と違う保存値を持つ他のキーが保存値のまま＝利用者の正当な変更とみなす。
            # 2キー以上が同時に HEAD の値になった（部分的な巻き戻りを含む）・保護中のファイル・他に保存値が残っていない
            # ときは保護する
            holds = any(cb(k) == i["blob"] for k, i in pk.items()
                        if i.get("blob") is not None and i["blob"] != head.get(k))
            protect = {k: "revert" for k in cand} if (mine or not holds or len(cand) >= 2) else {}
        # main 側が変えたため保存値を競合へ移したキーは、今の値で保存してよい（保存値は競合側に残る）
        protect = {k: v for k, v in protect.items() if not self._moved_to_conflict(rel, k, pk[k], head)}
        for k in lost:
            if k not in protect:
                if record and (rel, k) in self._protect:
                    # 保護中に新しい値が入力された：新しい値を保存し、以前の保存値は競合として残す
                    self._protect.pop((rel, k), None)
                    self._keep_as_conflict(rel, k, pk[k], "保護中に新しい値が入力されたため新しい値を保存し、以前の保存値を保管")
                continue
            keys[k] = pk[k]                                 # 保存済みの値を残す
            if record:
                p = self._protect.get((rel, k))
                if p is None:
                    self._protect[(rel, k)] = {"since": now, "kind": protect[k], "head": commit, "seen": 1}
                    self._warn(("main の内容に戻ったため、保存済みの値を残しました（自動で確認します）"
                                if protect[k] == "revert" else
                                "HEAD を判定できないため、保存済みの値を残しました（次回もう一度判断します）")
                               + f"：{rel} / {k}")
                elif p["kind"] != protect[k] or p["head"] != commit:
                    p.update(kind=protect[k], head=commit, since=now, seen=1)
                else:
                    p["seen"] += 1

    def _heal(self) -> list:
        """HEAD に戻った状態が続いているキーだけ、保存値をファイルへ書き戻す（起動時の復元と同じ判定）。
        直前に 保存先の HEAD・git の HEAD・ファイルの今の値 を確かめ、変わっていれば書かない。"""
        now = self.clock()
        due = [x for x, p in self._protect.items()
               if p["kind"] == "revert" and p["seen"] >= 2 and now - p["since"] >= self.confirm_sec]
        if not due or (self._heal_at is not None and now - self._heal_at < self.confirm_sec):
            return []
        self._heal_at = now
        try:
            if self.remote.head() != self.remote_head:
                return []                                   # 他のプロセスが保存した：先に保存処理で取り込む
        except RemoteError:
            return []
        plan, expect, orders = {}, {}, {}
        for rel in sorted({r for r, _k in due}):
            commit, head = self._head_state(rel)
            cur = read_json(self.base_dir, rel)
            fent = self.remote_files.get(rel) or {}
            if head is None or cur is BROKEN:
                continue
            cur = cur or {}
            for r, k in due:
                if r != rel:
                    continue
                p, info = self._protect[(r, k)], (fent.get("keys") or {}).get(k)
                if commit != p["head"]:
                    p.update(head=commit, since=now, seen=1)        # HEAD が変わった：判断し直す
                    continue
                c = git_blob_sha(entry_bytes(rel, k, cur[k])) if k in cur else None
                if not info or info.get("blob") is None or c != head.get(k):
                    continue                                   # 入力値が変わった：次の保存で判断する
                if head.get(k) != info.get("base"):
                    self._keep_as_conflict(rel, k, info, "main の値が変わっていたため書き戻さず、保存値を保管")
                    self._protect.pop((r, k), None)
                    self._dirty = True                         # 競合の記録を次の定期処理で保存先へ送る
                    continue
                plan.setdefault(rel, {})[k] = ("set", self._load_value(rel, k, info))
                expect.setdefault(rel, {})[k] = c
            if rel in plan:
                orders[rel] = fent.get("order")
        if not plan:
            return []
        try:
            if self.remote.head() != self.remote_head:
                return []
        except RemoteError:
            return []
        guarded = {r for (r, _k), p in self._protect.items() if p.get("guard")}
        written = self._write_plan(plan, orders, expect=expect)
        for rel in written:
            self._warn((f"main の内容に丸ごと戻っていたため（大量削除ガード中）、保存値を書き戻しました：{rel} {len(plan[rel])}キー"
                        if rel in guarded else
                        f"main の内容に戻っていたため、保存値を書き戻しました：{rel} {len(plan[rel])}キー"))
        if written:
            self._sig = None
            self._dirty = True
        return written

    def _merge_remote(self, rfiles: dict, rconf: dict, rhead: str) -> list:
        """競合（早送り不可）時：他プロセスが保存した変更を取り込む。別キーは取り込み、同じキーは競合として残す。"""
        mine, _c = self.build_files(record=False)
        same_key = []
        for rel, fent in rfiles.items():
            known = (self.remote_files.get(rel) or {}).get("keys", {})
            for k, info in fent["keys"].items():
                if known.get(k) == info:
                    continue                                   # 前回から変わっていない
                my = (mine.get(rel) or {}).get("keys", {}).get(k)
                if my is None or my == known.get(k):
                    self.adopted[(rel, k)] = info              # こちらは未編集 → 取り込み
                elif my.get("blob") != info.get("blob"):
                    same_key.append((rel, k))
                    if info.get("blob") is not None:
                        self.conflicts.setdefault(rel, {})[k] = {
                            "blob": info["blob"], "sha256": info.get("sha256"), "base": info.get("base"),
                            "path": conflict_path(rel, k, info["blob"]), "detected_at": _now_iso(),
                            "remote_commit": rhead, "reason": "別のプロセスと同じキーを同時に変更"}
        for rel, ks in rconf.items():
            for k, info in ks.items():
                self.conflicts.setdefault(rel, {}).setdefault(k, info)
        return same_key

    def save_now(self, reason: str = "auto") -> dict:
        """変更があれば保存。成功は「ブランチの更新まで終わった」ときだけ。"""
        with self.lock:
            if self.halted:
                return {"ok": False, "committed": False, "msg": "停止中：" + self.halted}
            if not self.restored:
                return {"ok": False, "committed": False, "msg": "復元が終わっていないため保存しません"}
            self._last_attempt = self.clock()
            for _attempt in range(self.max_retry):
                files, contents = self.build_files()
                if files == self.remote_files and self.conflicts == self.remote_conflicts:
                    if self.first_run and not self.first_run["verified"] and self.remote_head:
                        self._verify_first()
                    return {"ok": True, "committed": False, "msg": "変更なし"}
                changes = {}
                for p, b in contents.items():
                    if self.remote_entries.get(p) != git_blob_sha(b):
                        changes[p] = b
                live = {info["path"] for fent in files.values() for info in fent["keys"].values() if info["blob"]}
                for rel, ks in self.conflicts.items():
                    for k, info in ks.items():
                        live.add(info["path"])
                        if self.remote_entries.get(info["path"]) != info["blob"]:
                            changes[info["path"]] = ("sha", info["blob"])
                for p in self.remote_entries:
                    if (p.startswith(PREFIX + "/k/") or p.startswith(PREFIX + "/c/")) and p not in live:
                        changes[p] = None
                meta = {"format": FORMAT, "version": VERSION,
                        "instance": {"id": self.instance_id, "started_at": self.started_at},
                        "base_source": self.base_source, "saved_at": _now_iso(),
                        "files": files, "conflicts": self.conflicts}
                changes[META_PATH] = json.dumps(meta, ensure_ascii=False, indent=1, sort_keys=True).encode("utf-8")
                try:
                    parent = self.remote_head
                    if parent is None:
                        parent = self.remote.ensure_branch()
                        if META_PATH in self.remote.tree_entries(parent):
                            raise RemoteConflict("復元の後に他のプロセスが保存しました")
                    n = sum(len(v["keys"]) for v in files.values())
                    new_head = self.remote.commit(parent, changes, f"autosave({reason}): {n}キー")
                except RemoteConflict:
                    try:
                        head, entries, rfiles, rconf, rmeta = self._fetch_remote()
                    except (RemoteError, ValueError, json.JSONDecodeError) as e:
                        return self._fail("競合後の読み直しに失敗：", e)
                    inst = (rmeta or {}).get("instance") or {}
                    if inst and inst.get("id") != self.instance_id \
                            and float(inst.get("started_at") or 0) > self.started_at:
                        self._halt("新しい Cloud プロセスが保存しているため、このプロセスの自動保存を止めました")
                        return {"ok": False, "committed": False, "msg": self.halted}
                    same = self._merge_remote(rfiles, rconf, head)
                    for rel, k in same:
                        self._warn(f"別のプロセスと同じキーを同時に変更しました（こちらを保存し、相手の値は競合として保管）：{rel} / {k}")
                    self.remote_head, self.remote_entries, self.remote_files, self.remote_conflicts = head, entries, rfiles, rconf
                    continue
                except RemoteError as e:
                    return self._fail("", e)
                self.remote_head = new_head
                for p, b in changes.items():
                    if b is None:
                        self.remote_entries.pop(p, None)
                    elif isinstance(b, tuple):
                        self.remote_entries[p] = b[1]
                    else:
                        self.remote_entries[p] = git_blob_sha(b)
                self.remote_files = files
                self.remote_conflicts = copy.deepcopy(self.conflicts)
                self.status["commits"] += 1
                self.status["last_save"] = {"at": _now_iso(), "keys": sum(len(v["keys"]) for v in files.values()),
                                            "commit": new_head[:10]}
                self.status["last_success_at"] = _now_iso()
                self.status["last_error"] = None
                self.status["last_error_kind"] = None
                self.status["fail_count"] = 0
                self.status["state"] = "有効"
                self._backoff = 0.0
                if self.first_run and not self.first_run["verified"]:
                    if not self._verify_first():
                        return {"ok": False, "committed": True, "msg": "初回保存の確認に失敗しました（再確認します）"}
                return {"ok": True, "committed": True, "msg": "保存しました"}
            return self._fail("", RemoteError("競合が続いたため保存できませんでした"))

    def _verify_first(self) -> bool:
        """初回保存を保存先から読み戻し、目録・各キーの SHA256・今のファイルの値と一致するか確かめる。"""
        try:
            head, entries, rfiles, _rc, _m = self._fetch_remote()
            if head != self.remote_head:
                raise ValueError("保存直後に別の保存が入りました")
            mine, _ = self.build_files(record=False)
            for rel, fent in mine.items():
                rk = (rfiles.get(rel) or {}).get("keys", {})
                for k, info in fent["keys"].items():
                    if rk.get(k, {}).get("blob") != info["blob"]:
                        raise ValueError(f"保存先と今の値が違います：{rel} {k}")
                    if info["blob"] is not None:
                        self._load_value(rel, k, info)       # SHA256 まで確認
            self.first_run.update(state="初回保存済み（読み戻して確認済み）", verified=True, verified_at=_now_iso(),
                                  keys=sum(len(v["keys"]) for v in mine.values()), files=sorted(mine))
            return True
        except (RemoteError, ValueError, json.JSONDecodeError) as e:
            self.first_run.update(state="初回保存の確認に失敗（再確認します）", verified=False)
            self._err("初回保存の確認に失敗：", e)
            self._dirty = True
            return False

    def _fail(self, prefix: str, e) -> dict:
        msg = self._err("保存に失敗：" + prefix, e)
        kind = getattr(e, "kind", "data")
        self.status["state"] = "保存失敗（トークンを確認してください）" if kind == "auth" else "保存失敗（再試行待ち）"
        self._backoff = min(600.0, (self._backoff * 2) or 30.0)
        if self.first_run and not self.first_run["verified"]:
            self.first_run["state"] = "初回保存に失敗（Cloud の値はそのまま・再試行します）"
        return {"ok": False, "committed": False, "msg": msg}

    def pending_summary(self) -> dict:
        """まだ保存先に送れていない変更（Reboot 前の確認用）。ファイルは変更しない。"""
        with self.lock:
            if not self.restored:
                return {"pending_keys": None, "msg": "未復元のため判定できません"}
            files, _ = self.build_files(record=False)
            n = 0
            for rel in set(files) | set(self.remote_files):
                a = (files.get(rel) or {}).get("keys", {})
                b = (self.remote_files.get(rel) or {}).get("keys", {})
                n += sum(1 for k in set(a) | set(b) if a.get(k) != b.get(k))
            n += 0 if self.conflicts == self.remote_conflicts else 1
            n += len(self._protect)                         # A2：保存値を残しているキー（送れていない変更として数える）
            return {"pending_keys": n, "protected_keys": len(self._protect), "last_change_ago": (round(self.clock() - self._last_change, 1)
                                                           if self._last_change else None)}

    def resolve_conflict(self, rel: str, key: str, choice: str) -> dict:
        """管理者の選択。use_saved＝保存側の値を今のファイルへ書く（退避あり）／keep_current＝今の値のまま保存側を消す。"""
        with self.lock:
            info = (self.conflicts.get(rel) or {}).get(key)
            if info is None:
                return {"ok": False, "msg": "その競合はありません"}
            if choice == "use_saved":
                try:
                    val = self._load_value(rel, key, info)
                    cur = read_json(self.base_dir, rel)
                    od = list(cur) if isinstance(cur, dict) else None
                    self._write_plan({rel: {key: ("set", val)}}, {rel: od} if od else None)
                except Exception as e:
                    return {"ok": False, "msg": "書き込めませんでした（今のファイルは変えていません）：" + _scrub(e)}
            elif choice != "keep_current":
                return {"ok": False, "msg": "選択が不正です"}
            self.conflicts[rel].pop(key, None)
            if not self.conflicts[rel]:
                self.conflicts.pop(rel)
            self._dirty = True
            r = self.save_now("resolve")
            return {"ok": r["ok"], "msg": ("保存側の値をファイルへ書きました。" if choice == "use_saved" else "今の値を残しました。")
                    + ("保存先へ反映しました" if r["ok"] else "保存先への反映は失敗（" + r["msg"] + "）")}

    # 認証情報の差し替え（2026-12-10 追加）---------------------------------
    def update_token(self, new_token: str) -> str:
        """Secrets のトークンが変わったときに、保存先 API の認証情報だけを差し替える。
        保存先・基準値・競合・復元済みかどうか・未保存の変更には触れない（初期化しない・復元をやり直さない）。
        保存の途中（lock 使用中）なら何もしないで "busy"（次の画面表示でもう一度）。値は返さず・記録しない。"""
        import hmac
        if not new_token or not isinstance(new_token, str):
            return "empty"
        if not self.lock.acquire(blocking=False):
            return "busy"
        try:
            old = getattr(self.remote, "_token", None)
            if old is not None and hmac.compare_digest(old.encode("utf-8"), new_token.encode("utf-8")):
                return "same"
            self.remote._token = new_token
            self.status["token_updated_at"] = _now_iso()
            # 認証エラーで待っていた保存・復元をすぐ試せるように、待ち時間だけ戻す（復元済みなら復元はしない）
            self._backoff = 0.0
            self._last_attempt = -1e18
            if self.restored:
                self._dirty = True
            self._warn("トークンの更新を検出し、新しいトークンに切り替えました（保存データ・基準値・競合はそのまま）")
            return "updated"
        finally:
            self.lock.release()

    # 定期処理 ----------------------------------------------------------
    def tick(self) -> "dict | None":
        now = self.clock()
        with self.lock:
            if self.halted:
                return None
            if not self.restored:
                if now - self._last_attempt >= max(60.0, self._backoff):
                    self._last_attempt = now
                    r = self.restore()
                    if not r["ok"]:
                        self._backoff = min(600.0, (self._backoff * 2) or 60.0)
                    return {"restore": r}
                return None
            if self._protect:
                try:
                    self._heal()
                except Exception as e:
                    self._warn("書き戻しに失敗しました（ファイルは変えていません）：" + _scrub(e))
                if str(self.status.get("state", "")).startswith("有効"):
                    self.status["state"] = f"有効（保護中 {len(self._protect)} キー）" if self._protect else "有効"
                # 確認が済んでいない保護キーがある間は、入力や保存の操作が無くても confirm_sec ごとに判断し直す
                # （保存が成功すると _dirty が下り、2回目の確認が来ないまま書き戻しが止まっていた）
                if now - self._last_attempt >= self.confirm_sec \
                        and any(p["kind"] != "revert" or p["seen"] < 2 for p in self._protect.values()):
                    self._dirty = True
            sig = file_signature(self.base_dir, tracked_files(self.base_dir))
            if sig != self._sig:
                self._sig = sig
                self._last_change = now
                self._dirty = True
                return None
            if not self._dirty:
                return None
            if now - self._last_change < self.quiet_sec:
                return None
            if now - self._last_attempt < max(self.min_interval, self._backoff):
                return None
            r = self.save_now("auto")
            if r["ok"]:
                self._dirty = False
            return r


# ── プロセスに1つだけ（Streamlit から呼ぶ入口）────────────────────────────
_BOOT_LOCK = threading.Lock()
_ENGINE: "Engine | None" = None
_BOOT_STATUS: dict = {"state": "未起動"}


def default_base_provider(base_dir: str, get_secret, opener=None):
    tok = ""
    try:
        tok = str(get_secret("GITHUB_TOKEN", "") or "")     # 公開リポジトリを読むだけ（回数制限を避けるため）。書き込みには使わない
    except Exception:
        pass
    return ChainBase([GitHeadBase(base_dir), GitHubMainBase(tok, opener=opener)])


def boot(base_dir: str, get_secret, *, is_cloud: bool, remote_factory=None, base_factory=None,
         start_thread: bool = True, poll_sec: float = 5.0) -> dict:
    """Cloud のときだけ、プロセスごとに1回：起動時の内容と main の初期データを記録→復元→定期保存スレッド開始。
    Secrets が未設定なら何もしない（後から設定されたら次の画面表示で開始する）。例外は出さない。"""
    global _ENGINE, _BOOT_STATUS
    if not is_cloud:
        return {"state": "ローカルでは使いません"}
    with _BOOT_LOCK:
        if _ENGINE is not None:
            # 2026-12-10：Secrets のトークンが変わっていたら認証情報だけ差し替える（boot はやり直さない）。
            # 保存先（REPO・BRANCH）の変更は対象外（Reboot 後に反映）。
            try:
                repo = str(get_secret("CLOUD_AUTOSAVE_REPO", "") or "").strip()
                token = str(get_secret("CLOUD_AUTOSAVE_TOKEN", "") or "").strip()
                branch = str(get_secret("CLOUD_AUTOSAVE_BRANCH", "") or "").strip() or DEFAULT_BRANCH
                rem = _ENGINE.remote
                if token and repo == getattr(rem, "repo", repo) and branch == getattr(rem, "branch", branch):
                    _ENGINE.update_token(token)
                elif repo and (repo != getattr(rem, "repo", repo) or branch != getattr(rem, "branch", branch)):
                    if _ENGINE.lock.acquire(blocking=False):
                        try:
                            _ENGINE._warn("保存先（REPO・BRANCH）の変更は、Reboot の後に反映されます（今は元の保存先のまま）")
                        finally:
                            _ENGINE.lock.release()
            except Exception:
                pass
            return _ENGINE.snapshot_status()
        if _BOOT_STATUS.get("state") == "停止":
            return dict(_BOOT_STATUS)
        try:
            repo = str(get_secret("CLOUD_AUTOSAVE_REPO", "") or "").strip()
            token = str(get_secret("CLOUD_AUTOSAVE_TOKEN", "") or "").strip()
            branch = str(get_secret("CLOUD_AUTOSAVE_BRANCH", "") or "").strip() or DEFAULT_BRANCH
        except Exception:
            repo = token = ""
            branch = DEFAULT_BRANCH
        if not repo or not token:
            _BOOT_STATUS = {"state": "未設定（自動保存は使っていません）"}
            return dict(_BOOT_STATUS)
        if repo.lower() == APP_REPO or repo.count("/") != 1:
            _BOOT_STATUS = {"state": "停止", "halted": "保存先の指定が不正です（公開のアプリ本体リポジトリには保存しません）"}
            return dict(_BOOT_STATUS)
        try:
            remote = (remote_factory or GitHubRemote)(repo, token, branch)
            base = (base_factory or (lambda: default_base_provider(base_dir, get_secret)))()
            eng = Engine(base_dir, remote, base_provider=base)
            eng.capture_startup()
            eng.restore()
        except Exception as e:
            _BOOT_STATUS = {"state": "停止", "halted": "起動処理に失敗：" + _scrub(e, (token,))}
            return dict(_BOOT_STATUS)
        _ENGINE = eng
        if start_thread:
            def _loop():
                while True:
                    time.sleep(poll_sec)
                    try:
                        eng.tick()
                    except Exception as e:
                        with eng.lock:
                            eng.status["last_error"] = "定期処理の例外：" + _scrub(e, (token, getattr(eng.remote, "_token", "")))
            threading.Thread(target=_loop, name="guild-cloud-autosave", daemon=True).start()
        return eng.snapshot_status()


def engine() -> "Engine | None":
    return _ENGINE


def status() -> dict:
    return _ENGINE.snapshot_status() if _ENGINE is not None else dict(_BOOT_STATUS)


def needs_attention() -> bool:
    s = status()
    fr = s.get("first_run") or {}
    # 初回保存は数秒〜十数秒かかるので「待ち」の間は知らせない（失敗・保留になったときだけ）
    return bool(s.get("halted") or s.get("conflicts") or s.get("last_error") or s.get("protected_long")
                or (fr and not fr.get("verified") and "失敗" in str(fr.get("state"))))


def resume_after_check() -> dict:
    """管理者が内容を確認した後：停止を解除し、main の初期データと保存先を読み直して復元をやり直す。
    書き換わるのは「今の値 == 保存時の base」のキーだけ（書く前に退避 ZIP を作る）。"""
    e = _ENGINE
    if e is None:
        return status()
    with e.lock:
        e.halted = ""
        e.restored = False
        e.status["warnings"] = []
        e.restore()
        return e.snapshot_status()
