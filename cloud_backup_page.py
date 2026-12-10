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

    # ── 自動保存・自動復元の状態（2026-12-05 試作）──
    _render_autosave_status(is_cloud)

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


def _render_autosave_status(is_cloud: bool) -> None:
    """④ 自動保存・自動復元の状態（認証済みの管理者だけが見る）。データを変えるボタンには確認チェックを付ける。"""
    st.markdown("### ④ 自動保存・自動復元の状態")
    try:
        import cloud_autosave as cas
    except Exception:
        st.caption("自動保存の部品が読み込めません。")
        return
    s = cas.status()
    st.caption(f"状態：{s.get('state')}　／　基準（main の初期データ）：{s.get('base_source') or '—'}")
    _HINT = {"auth": "トークンが無効・期限切れ・権限不足の可能性があります。Secrets の CLOUD_AUTOSAVE_TOKEN を確認してください。",
             "network": "保存先（GitHub）に接続できません。時間をおいて自動で再試行します。",
             "conflict": "別のプロセスと保存が重なりました。自動で読み直して再試行します。",
             "base": "main の初期データを取得できないため、初回保存を保留しています。手動バックアップを取ってください。",
             "data": "保存データの内容に問題があります。下の警告を確認してください。"}
    if s.get("halted"):
        st.error("停止中：" + str(s["halted"]))
    if s.get("last_error"):
        st.warning(f"{s['last_error']}（連続 {s.get('fail_count', 0)} 回）")
        if s.get("last_error_kind") in _HINT:
            st.caption("確認すること：" + _HINT[s["last_error_kind"]])
    fr = s.get("first_run")
    if fr:
        (st.success if fr.get("verified") else st.warning)(
            f"初回保存：{fr.get('state')}・Cloud にだけある値 {fr.get('keys')} キー（{len(fr.get('files') or [])} ファイル）")
    lr, ls = s.get("last_restore"), s.get("last_save")
    if lr and not lr.get("first_run"):
        st.caption(f"起動時の復元：{lr['at']}・{len(lr['files'])}ファイル {lr['keys']}キー・競合 {lr['conflicts']}・"
                   f"起動後の編集を優先 {lr['kept_local']}")
    if ls:
        st.caption(f"最後に保存できた時刻：{ls['at']}・保存中のキー {ls['keys']}・{ls['commit']}")
    for w in (s.get("warnings") or [])[-10:]:
        st.caption("・" + str(w))
    eng = cas.engine()
    if not is_cloud or eng is None:
        return
    pend = eng.pending_summary()
    if pend.get("pending_keys"):
        st.warning(f"まだ保存先に送れていない変更：{pend['pending_keys']} 件（Reboot の前に「今すぐ保存」で 0 にしてください）")
    elif pend.get("pending_keys") == 0:
        st.caption("未送信の変更：0 件（Reboot しても失われません）")
    c1, c2 = st.columns(2)
    if c1.button("💾 今すぐ保存", key="cas_save"):
        r = eng.save_now("manual")
        (st.success if r["ok"] else st.error)(r["msg"])
    if s.get("halted") or not s.get("restored"):
        ok = c2.checkbox("警告の内容を確認しました（再開すると「今の値 == 保存時の基準」のキーだけ保存値で書き換わります）",
                         key="cas_resume_ok")
        if c2.button("▶ 復元をやり直して自動保存を再開", key="cas_resume", disabled=not ok):
            r = cas.resume_after_check()
            st.cache_data.clear()
            st.info(f"状態：{r.get('state')}")
    confl = s.get("conflicts") or []
    if confl:
        st.markdown("#### 競合（管理者が選ぶまで、保存側の値は消しません）")
        for c in confl[:30]:
            with st.expander(f"{c['file']} / {c['key']}（{c.get('reason') or ''}・{c.get('detected_at') or ''}）"):
                ch = st.radio("どちらを残しますか", ["今の値（ファイルを変えない）", "保存側の値（ファイルへ書く・書く前に退避）"],
                              key=f"cas_c|{c['file']}|{c['key']}", index=0)
                okc = st.checkbox("内容を確認しました", key=f"cas_cok|{c['file']}|{c['key']}")
                if st.button("決定", key=f"cas_cbtn|{c['file']}|{c['key']}", disabled=not okc):
                    r = eng.resolve_conflict(c["file"], c["key"], "use_saved" if ch.startswith("保存側") else "keep_current")
                    if ch.startswith("保存側"):
                        st.cache_data.clear()
                    (st.success if r["ok"] else st.error)(r["msg"])
