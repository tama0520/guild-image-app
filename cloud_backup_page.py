"""管理者専用ページ「🛟 Cloudデータのバックアップ／復元」（page=cloud_backup・トップには出さない）。

- Secrets の CLOUD_BACKUP_PASSWORD、またはリポジトリの cloud_backup_admin.json（PBKDF2 のハッシュだけ）で認証。どちらも無ければ何もできない
- パスワードはこのセッションでだけ有効。5回間違えるとこのセッションでは入力を受け付けない
- バックアップはファイルを一切変更しない。復元は Cloud（またはテスト用に CLOUD_BACKUP_ALLOW_LOCAL=1 の環境）だけ
"""
from __future__ import annotations

import datetime as _dt
import hmac
import json
import os

import streamlit as st

import cloud_backup as cb

_PW_KEY = "CLOUD_BACKUP_PASSWORD"
_OK = "_cb_admin_ok"
_FAIL = "_cb_admin_fail"
_LABEL = {"same": "同じ", "backup_only": "バックアップにだけある", "differs": "違う", "current_only": "今だけにある（触らない）"}


def _short(v, n=80) -> str:
    s = json.dumps(v, ensure_ascii=False)
    return s if len(s) <= n else s[:n] + "…"


def render(base_dir: str, get_secret, is_cloud: bool, extra_stores: "set | None" = None) -> None:
    st.markdown("## 🛟 Cloudデータのバックアップ／復元（管理者用）")
    # 認証：Secrets の CLOUD_BACKUP_PASSWORD があればそれ。無ければリポジトリの cloud_backup_admin.json（ハッシュだけ）。
    # どちらも無いときは使えない（Secrets を追加しなくても導入できるようにするため）
    pw = get_secret(_PW_KEY)
    rec = None if pw else cb.load_admin_record(base_dir)
    if not pw and not rec:
        st.info("管理者パスワードが設定されていないため、この機能は使えません。")
        return
    if not st.session_state.get(_OK):
        if st.session_state.get(_FAIL, 0) >= 5:
            st.error("パスワードを5回間違えたため、このセッションでは入力できません。ページを開き直してください。")
            return
        _wait = cb.auth_locked(base_dir)
        if _wait:
            # 全セッション共通：15分間に10回失敗したら、15分間はだれも試せない（ページを開き直しても同じ）
            st.error(f"パスワードの失敗が続いたため、しばらく入力できません（あと約{int(_wait // 60) + 1}分）。")
            return
        with st.form("cb_login"):
            v = st.text_input("管理者パスワード", type="password")
            if st.form_submit_button("開く"):
                ok = (hmac.compare_digest(str(v).encode("utf-8"), str(pw).encode("utf-8")) if pw
                      else cb.verify_admin(v, rec))
                if ok:
                    st.session_state[_OK] = True
                    st.rerun()
                else:
                    import time
                    time.sleep(1.0)
                    cb.auth_record_fail(base_dir)
                    st.session_state[_FAIL] = st.session_state.get(_FAIL, 0) + 1
                    st.error("パスワードが違います。")
        return

    allow_restore = is_cloud or os.getenv("CLOUD_BACKUP_ALLOW_LOCAL") == "1"
    st.caption("バックアップに入るもの：店舗ごとの設定（store_settings の各店舗）・各ページの入力値・X投稿の配置。"
               "画像・素材・出力・Secrets は入りません。店舗一覧と GitHub 同期済みの4ファイルは「参考」として入り、復元はしません。")

    # ── 1. バックアップ（読み取りだけ）──
    st.markdown("### ① バックアップ")
    tg = cb.collect_targets(base_dir)
    st.caption(f"対象 {sum(1 for t in tg if t['role'] == 'data')} ファイル（参考 {sum(1 for t in tg if t['role'] == 'reference')}）")
    if st.button("📦 バックアップを作る", key="cb_make"):
        data, man = cb.build_backup(base_dir)
        st.session_state["_cb_zip"] = (data, man["created_at"])
    if st.session_state.get("_cb_zip"):
        data, ts = st.session_state["_cb_zip"]
        st.download_button("📥 バックアップをダウンロード", data=data,
                           file_name="cloud_backup_" + ts.replace(":", "").replace("-", "").replace("T", "_") + ".zip",
                           mime="application/zip", key="cb_dl")
        try:
            insp = cb.inspect_backup(data)
            if insp.get("broken"):
                st.warning("壊れている（JSONとして読めない）ファイルがあります。バックアップには入っていますが、復元はできません："
                           + "、".join(insp["broken"]))
            reg = insp["reference"].get("store_settings/_sloverse_stores.json")
            if reg:
                n = len((json.loads(reg.decode("utf-8")) or {}).get("stores") or {})
                st.caption(f"参考：このコンテナのスロバース用店舗一覧は {n} 店舗です。")
        except Exception:
            pass

    # ── 2. 設定の読み直し（キャッシュだけ消す・ファイルは変えない）──
    st.markdown("### ② 店舗一覧・設定を読み直す")
    st.caption("ファイルは変更しません。読み込み済みの内容（キャッシュ）を消して、次の表示でファイルから読み直します。")
    if st.button("🔄 読み直す", key="cb_clear"):
        st.cache_data.clear()
        st.success("読み直しました。トップへ戻って確認してください。")

    # ── 3. 復元（選んだものだけ）──
    st.markdown("### ③ バックアップから復元（選んだものだけ）")
    if not allow_restore:
        st.info("復元は Cloud でだけ使えます（ローカルは GitHub と自動で同期するため）。")
        return
    up = st.file_uploader("バックアップZIP", type=["zip"], key="cb_up")
    if not up:
        return
    try:
        insp = cb.inspect_backup(up.getvalue())
    except cb.BackupError as e:
        st.error(f"このファイルは使えません：{e}")
        return
    st.success(f"検査OK：{insp['manifest'].get('created_at')} 作成・復元できるファイル {len(insp['data'])}")
    if insp.get("broken"):
        st.warning("バックアップした時点で壊れていた（JSONとして読めない）ため復元できないファイル：" + "、".join(insp["broken"]))
    plans = cb.plan_restore(base_dir, insp, cb.known_stores(base_dir, extra_stores))
    sel: dict = {}
    for pl in plans:
        cnt = {k: sum(1 for u in pl["units"] if u["status"] == k) for k in _LABEL}
        title = f"{pl['path']}（違う {cnt['differs']}・バックアップだけ {cnt['backup_only']}・同じ {cnt['same']}）"
        with st.expander(title, expanded=False):
            if pl["current_state"] in ("読めない", "形式が違う"):
                st.error("今のファイルが読めないため、このファイルは復元しません。")
                continue
            if pl["unknown_store"]:
                st.warning(f"「{pl['store']}」は今の店舗一覧にありません（選ぶ前に確認してください）。")
            for u in pl["units"]:
                if u["status"] in ("same", "current_only"):
                    continue
                k = u["key"]
                bv = insp["data"][pl["path"]].get(k)
                lab = f"{k}　［{_LABEL[u['status']]}］　バックアップ：{_short(bv)}"
                if st.checkbox(lab, key=f"cb_sel|{pl['path']}|{k}", value=False):
                    sel.setdefault(pl["path"], []).append(k)
    n = sum(len(v) for v in sel.values())
    st.markdown(f"選んだもの：**{n} 件**（選ばなかったもの・今だけにあるものは変更しません）")
    if n:
        ok = st.checkbox("上の内容で復元します（復元前の状態は自動で退避します）", key="cb_confirm")
        if st.button("♻️ 選んだものを復元", key="cb_apply", disabled=not ok, type="primary"):
            try:
                res = cb.apply_restore(base_dir, insp, sel)
            except cb.BackupError as e:
                st.error(str(e))
                return
            st.cache_data.clear()
            st.success(f"復元しました：{', '.join(res['written']) or '変更なし'}")
            if res.get("snapshot"):
                with open(res["snapshot"], "rb") as fh:
                    st.download_button("📥 復元前の状態（退避ZIP）をダウンロード", fh.read(),
                                       file_name=os.path.basename(res["snapshot"]), mime="application/zip",
                                       key="cb_snap_dl")
            st.info("開いている他のページは、ページを開き直す（F5）と復元後の値で表示されます。")
