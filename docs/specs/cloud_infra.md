# Cloud・GitHub同期・運用

対象：Cloud↔GitHub同期・store_settings運用・機種画像/機種名変換の同期・packages.txt・未知pageの無限rerun

> このファイルは旧 `CLAUDE.md`（blob `fde5030`・commit `bfb9ad5`）から機械的に切り出した正式仕様の原文です。
> `VERBATIM-BEGIN` 〜 `VERBATIM-END` の間は1文字も変更しないこと（要約・統合・削除も禁止）。
> 新しい正式仕様は、このファイルの末尾（マーカーの外）へ追記してください。
> 完全一致の確認：`py -3.14 tools/verify_claude_split.py`

<!-- VERBATIM-BEGIN id=S00353 src=CLAUDE.md@fde5030 lines=353-390 sha256=483c1d8f6a195fe897a5de35897546dc9abe6a1a0ada2244771ee6e33de8854b -->
## Cloud ↔ GitHub 同期の正式仕様（2026-08-05 確定・`f3ff59c`）

`weekly_items.json` / `rote_machines.json` の Cloud 側同期は以下を**正式仕様**とする。
**巻き戻し禁止。**関連コミット: `f3ff59c`（復旧は `5d16a90`）

### 守るべき5点

1. **Cloud 起動時は GitHub 上の最新 JSON を取得してから動作する**
   （`_github_sync_on_start()`・セッション1回のみ・対象は `_GH_SYNC_FILES`）
2. **保存前に読み込み時 SHA と現在の SHA を比較し、不一致なら絶対に PUT しない**
   （`_github_push_file(..., base_sha=)`）
3. **競合時は最新を取得して保存を中止する。自動マージは禁止**
   メッセージは `他の環境で更新されたため保存を中止しました。最新データを読み込みました。`
4. **409 発生時も古い内容を再送しない**（旧リトライループは廃止済み。再導入禁止）
5. **ローカル（Windows）の既存保存フローは変更しない**
   （`_git_auto_pull()` / `_git_auto_push()` は無変更。分岐は `_IS_CLOUD` のみ）

### なぜ

`_IS_CLOUD = platform.system() != "Windows"`。Cloud 側にはローカルの起動時 `git pull` が無く、
コンテナ内 JSON は**デプロイ時スナップショット**のまま古くなる。旧実装は SHA を競合検出にしか
使わず**全文 PUT** していたため、古い session_state がリモートの新しい内容を丸ごと消した。
2026-08-05 12:15 の `805d63d` が 00:57 の `579fd65`（渋谷新館 8/4 分のチェック）を完全に
巻き戻した事故がこれにあたる。旧 409 リトライは**新しい SHA で古い内容を再送**するため、
競合時にむしろ確実に上書きしていた。

### 実装上の注意

- PUT 成功時は応答の `content.sha` を `_gh_sha_key(repo_path)` へ記録し、次回保存の基準にする
- 取得内容が JSON として壊れている場合は書き戻さない（コンテナ内ファイルを守る）
- `base_sha` が未設定（起動時同期に失敗した等）のときは従来どおり保存する
- 競合で中止した場合、そのセッションの未保存編集は入れ直しが必要。**黙ってマージしない**

### 運用

- 「ローカルで入力 → その後 Cloud のセッションが動く」が事故条件だった。修正後は構造的に発生しない
- Cloud への反映には **Reboot／再デプロイが必要**

<!-- VERBATIM-END id=S00353 -->

<!-- VERBATIM-BEGIN id=S00864 src=CLAUDE.md@fde5030 lines=864-928 sha256=8ef9b02b7f65d7d4f72f332e319136dddbe3e54f4651c325163c4a6eb5dd46b4 -->
## store_settings の正データ源と Cloud 運用ルール（2026-08-10 確定・調査のみ／コード変更なし）

**正式運用ルール。巻き戻し禁止。**⑤オススメ機種ピックアップと高田馬場の記事用⑤バラエティが
保存される `store_settings/{store}.json` の扱いを定める。**今回は同期機能を実装していない。**

### 現状の構造（コードで確認済みの事実）

- **`store_settings` には Cloud → GitHub の同期経路が1本も無い。**
  - `_GH_SYNC_FILES`（2512行）は **`weekly_items.json` / `rote_machines.json` のみ**。
    `store_settings` は含まれない。
  - `save_store_settings()`（4898行）は**ファイル書き込みだけ**で、
    `_github_push_file()` も `_git_auto_push()` も呼ばない。
  - `_git_auto_push()`（2672行）の `targets` には `"store_settings"` が入っているが、
    呼び出し4か所（10793 / 12313 / 14851 / 17153行）はすべて **`if not _IS_CLOUD:`**。
  - `_github_push_file()` の呼び出しは2か所だけ（15179＝ローテ／15376＝週間）。
- **Cloud 上の編集値は Cloud コンテナ内のファイルにだけ存在する。**
  再デプロイ／Reboot でコンテナが作り直されると消える。
- **GitHub 側で `store_settings` が更新されても Cloud は自動で取り込まない。**
  `_github_sync_on_start()`（2567行）は `_GH_SYNC_FILES` しか pull しないため、
  反映は**再デプロイ時のみ**。
- ローカルは `_git_auto_pull()` / `_git_auto_push()` で双方向に通っている
  （ただし push は**画像生成時のみ**。⑤を編集しただけでは push されない）。

### store_settings に入っているもの（全12店舗・実キー22種）

| カテゴリ | キー |
|---|---|
| ⑤オススメ機種ピックアップ（19種） | `rec_enabled` / `recommended_machines_1〜6` / `recommended_title_1〜6` / `recommended_filter_1〜6` |
| 高田馬場 記事用⑤バラエティ（3種） | `art_variety_range` / `art_variety_enabled` / `art_variety_mode` |

画像・Excel・日付単位の入力は含まれない（それらは `auto_page_inputs.json` 側）。

### 正式運用ルール

1. **`store_settings` の正データ源は GitHub とする。**
2. **⑤の設定変更はローカルで行う。** ローカルで変更 → GitHub へ反映 → Cloud は
   GitHub 上の正式設定を使う。
3. **Streamlit Cloud 上では⑤オススメ機種ピックアップの設定を編集しない。**
   Cloud で編集してもコンテナ内にしか保存されず、GitHub／ローカルへは同期されない。
   再デプロイ等で消えるため**正式設定として扱わない**。
4. **高田馬場の記事用⑤バラエティ（`art_variety_*`）も同様に Cloud 上では編集しない。**
5. **2026-08-10 に Cloud の新小岩⑤ブロック5に現れた
   「虚構推理／BIRDIE WING／戦国乙女4／バイオRE:3／ULTRAMAN最終決戦」は正式設定ではない。**
   リポジトリの全JSONにも git 全履歴（`git log -S --all`）にも存在せず、
   **Cloud で入力された Cloud-only 値**である。
   **GitHub HEAD の `store_settings/新小岩.json` を正とし、B5空欄が正式状態。**
   新小岩⑤の正式値は **B1=5 / B2=4 / B3=8 / B4=9 の合計26機種、B5・B6は空**。
6. **双方向同期は今回は実装しない。**将来必要になった場合の別案件とする。
   実装する場合は **「起動時 GitHub→Cloud pull ＋ SHA確認付き Cloud→GitHub push」を必ずセット**で
   設計する。**push だけを追加する実装は禁止**（Cloud の古いコンテナ値が GitHub の新しい設定を
   上書きする事故が確実に起きる）。
7. **将来実装する場合に必ず回帰確認する項目**：
   日本語ファイル名のURLエンコード（現行 `_github_fetch_file` / `_github_push_file` は
   `urllib.parse.quote` を通していない）／SHA競合／409／同一店舗の同時編集／
   起動時の複数GET（12店舗＝12往復）／高田馬場 `art_variety_*` への影響／
   ⑤の `39f1f1e` 正式仕様／②の `0e7dc4c` 正式仕様。

### なぜ同期を実装しないか

`store_settings` に入るのは⑤と記事用バラエティだけで変更頻度が低く、
「ローカルで整えて push → Cloud は再デプロイで受け取る」で運用が成立する。
12ファイル×双方向の同期を足すと、日本語パス・起動時の往復回数・同一店舗の同時編集など
新しい事故クラスが増える。今回の Cloud-only 値は**同期の欠如ではなく
「Cloud で編集した」ことが原因**なので、運用ルールで断つのが最小リスク。

<!-- VERBATIM-END id=S00864 -->

<!-- VERBATIM-BEGIN id=S04049 src=CLAUDE.md@fde5030 lines=4049-4125 sha256=a5ff1aeda4863ffdf05c04955347f4afca4f9685bf8b63769d078cb37a0ca0c0 -->
## 機種画像紐づけ：Cloud反映時の注意（2026-09-01 確定・調査のみ／コード変更なし）

**正式な運用ルール。**「ローカル／GitHub には機種画像紐づけがあるのに Cloud の
🖼️ 機種画像紐づけ 一覧に出ない」ときの切り分け手順を定める。**今回コードは変更していない。**

### ① 何が起きたか（戦国恋姫の実例）

- 戦国恋姫の紐づけと画像は **`45025c9`（2026-09-01 14:55:47・`update machine_image_master`）で
  commit・push 済み**で、当時の main にも現在の main にも含まれていた。
  同 commit の変更は次の**5ファイルだけ**である。

  ```
  masters/machine_image_master.xlsx
  assets/machine_images/sengokukoihime_panel.png
  assets/machine_images/sengokukoihime_01.png
  assets/machine_images/sengokukoihime_02.png
  assets/machine_images/sengokukoihime_03.png
  ```

- それにもかかわらず、**Cloud の一覧には当初表示されなかった**。
- **Cloud を Reboot したところ、`🖼️ 機種画像紐づけ` の一覧に戦国恋姫が正常表示された（実機確認済み）**。

  | 簡略名 | 画像グループID | パネル | 液晶 | 状態 |
  |---|---|---|---|---|
  | 戦国恋姫 | `sengokukoihime` | **あり** | **3枚** | **OK** |

- **原因は「未push」ではない。**必要ファイルはすでに push 済みで、
  **Cloud 側が古い状態を保持していたため表示されず、Reboot で最新 main を取り込んで正常反映した**。
  **今後この事象を「未push」と記録しないこと。**

### ② 構造（コードで確認済みの事実）

- 紐づけマスタ：**`masters/machine_image_master.xlsx`**（列 `簡略名` / `画像グループID`）
- 画像：**`assets/machine_images/{画像グループID}_panel.*` / `{画像グループID}_01.*` …**
- 定数：`_MACHINE_IMAGE_MASTER_PATH` / `_MACHINE_IMAGES_DIR`（ともに **`BASE_DIR` 配下＝リポジトリ内**）
- 読み出し：`load_machine_image_master()` → `get_machine_images(簡略名)` →
  `_find_panel_image()` / `_find_screen_images()` → `show_machine_image_page()` が表示
- 外部ストレージ・Secrets・別APIは使わない。**リポジトリ内の実ファイルを直接読む**ため、
  **main へ push したうえで Cloud が新しいコミットを取り込めば反映される**。

### ③ 同じ事象が起きたときの手順（むやみに再登録・再commitしない）

1. **`origin/main` にマスタと画像が存在するか**を先に確認する。
   ```
   git ls-tree -r --name-only origin/main assets/machine_images | Select-String "{画像グループID}"
   git ls-tree -r --name-only origin/main masters
   git log --oneline -- assets/machine_images/{画像グループID}_panel.png
   git merge-base --is-ancestor <その commit> origin/main
   ```
   併せて `git status --porcelain --ignored -- masters assets` が空（未追跡・変更なし）かを見る。
2. **Cloud が最新 main を取り込んでいるか**を確認する。
3. **必要なら Cloud を Reboot する**（Manage app → Reboot）。
   push だけでは反映されないことがある（「⑪ Cloud 実機確認と403の原因」の節と同じ現象）。
4. 1〜3で解決する場合、**画像の再登録・再commit・再pushは不要**。

### ④ ローカルで出ないときは「古いプロセス」を疑う

**`load_machine_image_master()` は `@st.cache_data`（引数なし）**で、
**プロセス生存中はマスタファイルの更新を検知しない**。
そのため、マスタを更新した時刻より**前に起動していた Streamlit セッション**では
新しい紐づけが出ないことがある。
（`append_machine_image_master()` / 紐づけ追加の経路は `load_machine_image_master.clear()` を
呼ぶので、**同じプロセス内で登録した場合は反映される**。）

→ **ローカルで出ないときは、まず Streamlit を再起動して再確認する。**
再登録やマスタの直接編集を先に行わない。

### ⑤ 今回いっさい変更していないもの

`masters/machine_image_master.xlsx` ／ `assets/machine_images/` の画像 ／ `機種名変換.xlsx` ／
`streamlit_app.py` の機種画像関連コード。**戦国恋姫のための追加 commit / push も不要**である
（必要ファイルはすべて `45025c9` で main に入っている）。

なお `機種名変換.xlsx` には**戦国恋姫とは無関係の未コミット差分**（HEAD 1067行 → 現在 1074行・
`Lストファイ6` / `Lリゼロ2` / `L喰霊-零-Re` / `Lうしおととら 白面決戦` / `エウレカ4` 系の**+7行**）が
存在する。**恋姫の行はHEADと現在で同一（3件）**であり、今回の件と混同しないこと。

<!-- VERBATIM-END id=S04049 -->

<!-- VERBATIM-BEGIN id=S04126 src=CLAUDE.md@fde5030 lines=4126-4397 sha256=c7700e6a1a376407e0a0f0c82cff74adddd78aa344c3bba8e1970b4aa86f2db4 -->
## 機種名変換：保存時GitHub自動同期（2026-09-01 確定・`fae637e` / `bde3afb`）

**正式仕様。巻き戻し禁止。**対象は**機種名変換ページの保存経路と `機種名変換.xlsx` の1ファイルだけ**。

| 項目 | 値 |
|---|---|
| **正式基準 HEAD** | **`bde3afb`**（= origin/main） |
| `fae637e` | `update: 機種名変換マスタを更新` — **`機種名変換.xlsx` 1ファイルだけ**をcommit / push。未反映だった9行を main へ正式反映 |
| `bde3afb` | `feat: 機種名変換の保存時にGitHubへ自動同期` — **`streamlit_app.py` のみ** |

### ① 今回の発端（原因を誤認しないこと）

西武新宿の機種名変換で

```
Lバイオハザード ヴィレッジ        → バイオヴィレッジ
スマスロ バイオハザード ヴィレッジ → バイオヴィレッジ
```

をローカルで追加したのに、**Cloud では未登録**だった。
調査の結果、**ローカルの `機種名変換.xlsx` には存在するが `origin/main` には存在しない**状態だった。

未commit差分はバイオヴィレッジ2行だけではなく、**次の9行**だった。

| # | 変換前 | 変換後 |
|---|---|---|
| 1 | `Lストファイ6` | スト6 |
| 2 | `Lリゼロ2` | Re：ゼロ2 |
| 3 | `Lパチスロ 喰霊-零-Re` | 喰霊零Re |
| 4 | `L喰霊-零-Re` | 喰霊零Re |
| 5 | `Lうしおととら 白面決戦` | うしおととら |
| 6 | `スマスロ交響詩篇エウレカセブン4 HI-EVOLUTION` | エウレカ4 |
| 7 | `L交響詩篇エウレカセブン4` | エウレカ4 |
| 8 | `Lバイオハザード ヴィレッジ` | バイオヴィレッジ |
| 9 | `スマスロ バイオハザード ヴィレッジ` | バイオヴィレッジ |

この9行は **`fae637e` で `機種名変換.xlsx` 1ファイルだけをcommit / push**し、`origin/main` へ正式反映済み。

**この事象の原因を「Cloud Reboot不足」と誤認しないこと。**
今回の直接原因は
**「ローカルの `機種名変換.xlsx` だけが更新され、GitHub main へ同期されていなかった」**ことである。

### ② Reboot だけでは直らないケース（戦国恋姫と区別する）

**`origin/main` に変換行自体が存在しない場合、Cloud Reboot だけでは絶対に直らない。**
先に `機種名変換.xlsx` を GitHub main へ反映する必要がある。

| 事象 | 状態 | 対処 |
|---|---|---|
| 戦国恋姫の機種画像紐づけ | 必要ファイルは **push済み**、Cloud が古かった | **Cloud Reboot で解決** |
| **今回の機種名変換** | 必要な変換行が **`origin/main` に存在しなかった** | **Reboot だけでは解決しない**（先に main へ反映） |

### ③ `bde3afb` 以前の保存仕様

機種名変換画面の保存経路は3つあったが、いずれも

```
機種名変換.xlsx をローカル保存 → load_name_map.clear() → st.rerun()
```

**だけ**で、`git add` / `commit` / `push` は**一切行っていなかった**。
そのため「ローカルで保存したが手動pushを忘れる」と **Cloud では未登録のまま**になる構造だった。

### ④ 機種画像紐づけとの違い（誤認しないこと）

既存の **`_sync_machine_image_master()` は機種画像紐づけ専用**である。

- 対象：**`masters/machine_image_master.xlsx`** / **`assets/machine_images`**
- **`機種名変換.xlsx` は対象外**だった。

**「以前同期機能を作ったから機種名変換にも効いている」と誤認しないこと。**

### ⑤ `bde3afb` の正式仕様

機種名変換画面の**保存成功後**に **`_sync_name_map()`** を使い、
**`機種名変換.xlsx` だけ**を GitHub main へ自動同期する。

- **対象ファイルは必ず `機種名変換.xlsx` の1ファイルだけ。**
- **`_git_auto_push()` の targets へは追加していない。**
  **画像生成時に `機種名変換.xlsx` を巻き込む仕様ではない。**

### ⑥ 対象となる3保存経路（一部だけ同期する状態へ戻さない）

| # | タブ | ボタン |
|---|---|---|
| ① | 📋マスタ管理 | `💾 マスタを保存` |
| ② | 🔄変換実行 | `📝 N件をマスタに追加` |
| ③ | 🔍pisionチェック | `📝 N件をマスタに追加` |

**正式順序：保存 → `load_name_map.clear()` → `_sync_name_map_ui(...)` → `st.rerun()`**

### ⑦ ローカル同期の正式判定順（最重要）

```
git fetch origin main
  ↓
behind 判定
  ↓
ahead 判定
  ↓
機種名変換.xlsx の差分判定
  ↓
add（1ファイル）
  ↓
パス限定 commit
  ↓
push
```

**差分判定より先に ahead / behind を確認することが正式仕様。**

### ⑧ `behind > 0`（GitHub側が進んでいる）

自動同期を**停止**する。
**`pull` / `merge` / `rebase` / `reset` / `force push` / `autostash` を自動実行してはならない。**
UI には

```
GitHub側に新しいcommitがあります。自動でmerge/rebaseは行いません。手動で確認してください
```

と分かる形で通知する。

### ⑨ `ahead > 0`（未pushのローカルcommitがある）

ローカル HEAD に**未pushのcommitが1件でも存在する場合は自動同期を停止**する。
**そのcommitが機種名変換由来か別案件由来かは問わない。自動push禁止。**

理由：**`git push origin main` はブランチ単位**であり、**別件の未pushcommitまで一緒に反映する危険**があるため。
**「機種名変換のcommitだから自動pushしてよい」という判定は禁止。**
このとき**新しいcommitも作らない**（未pushcommitの積み上がりも防ぐ）。

### ⑩ 正常状態（`ahead == 0` かつ `behind == 0`）

このときだけ `機種名変換.xlsx` の差分を確認する。

| 差分 | 挙動 |
|---|---|
| なし | **`変更なし（同期不要）`**。**commitなし・pushなし** |
| あり | `機種名変換.xlsx` だけを stage → `機種名変換.xlsx` だけを commit → push |

### ⑪ stage / commit の安全条件

自動同期で使用してよいのは **`git add -- 機種名変換.xlsx`** だけ。

- **禁止：`git add .` / `git add -A` / `git commit -a`**
- **commit も pathspec 限定**（`git commit -m ... -- 機種名変換.xlsx`）
- **すでに別ファイルが stage されていても、機種名変換の commit へ含めない。**
- **既存 stage を勝手に解除することも禁止。**

### ⑫ push 拒否時

- **ローカル保存と commit は残す。**
- **rollback しない / reset しない / force push しない。**
- UI には
  **「ローカル保存とcommitは完了したが、GitHubへのpushは未完了」**と明確に表示する。

### ⑬ push拒否後の重要な欠陥と修正（順序を巻き戻さない）

`bde3afb` 実装途中に発見して修正した欠陥。

**旧案の問題**

```
push拒否 → ローカルcommitだけ残る → ワークツリーはclean
        → 次回同期で「変更なし（同期不要）」と誤判定
```

さらにその後保存すると、**未pushcommitが 1件 → 2件 と積み上がる**問題もあった。

**正式修正**：差分確認より**先**に

```
ahead = git rev-list --count origin/main..HEAD
```

を確認し、**`ahead > 0` なら即停止**する。
そのため push 拒否後の次回同期は

```
未pushcommitがあります。安全のため自動同期を停止します
```

となり、**`変更なし（同期不要）` とは絶対に表示しない。**
**この判定順を巻き戻してはならない。**

### ⑭ 分岐状態（`ahead > 0` かつ `behind > 0`）

**自動解決禁止。**分岐状態として停止する。**merge / rebase 等を勝手に行わない。**

### ⑮ Cloud 側

Cloud では **Git コマンドを使用せず、GitHub Contents API 経路**を使う。安全条件：

- **`GITHUB_TOKEN` 必須**
- **現在 SHA を取得**
- **読み込み時 SHA と現在 SHA が不一致なら PUT しない**
- **409 は再送しない**
- **競合は自動解決しない**

**既存の安全仕様（`f3ff59c` の思想）を弱めないこと。**

### ⑯ Cloud Reboot

**GitHub main への自動同期成功と、Streamlit Cloud のコンテナ反映は別問題である。**
**自動同期処理から Cloud Reboot は実行しない。**
同期成功後に Cloud で変換が見えない場合は Reboot を確認する。

### ⑰ 実機確認結果（2026-09-01・ローカル・正式HEAD `bde3afb`）

**西武新宿 / 2026/08/31 確定データ**

```
登録済み: 75 件 ／ 未登録: 0 件
Lバイオハザード ヴィレッジ → バイオヴィレッジ   ← 画面で確認
```

`load_name_map()` でも次の3表記すべてが **`バイオヴィレッジ`** へ変換されることを確認済み。

```
Lバイオハザード ヴィレッジ
スマスロ バイオハザード ヴィレッジ
バイオハザード ヴィレッジ
```

### ⑱ 差分なし同期の実測（本番リポジトリ）

差分なし状態で `_sync_name_map()` を実行した実測結果：

```
戻り値: (True, "変更なし（同期不要）")
HEAD 不変 / origin/main 不変 / git status 不変 / 機種名変換.xlsx 不変
stage 空 / 新commitなし / pushなし
```

**不要な commit を生成しない**ことを確認済み。

### ⑲ 安全性テスト結果（一時リポジトリ・全PASS）

| ケース | 結果 |
|---|---|
| ahead0 / behind0 / 差分なし | **変更なし**（commit・pushなし） |
| ahead0 / behind0 / 差分あり | **Excelだけcommit / push成功** |
| ahead1 | **自動pushしない** |
| behind1 | **自動同期停止** |
| ahead1 / behind1 | **自動解決しない** |
| push拒否 | **local commit残存**（rollbackしない） |
| push拒否後の再同期 | **ahead1で停止／「変更なし」と誤認しない** |
| 他ファイルの未commit差分 | **巻き込まない** |
| 他ファイルstage済み | **機種名変換commitへ含めない／stage状態は保持** |
| 正常push後の再同期 | **変更なし** |

### ⑳ 無変更の既存機能

**`_sync_machine_image_master()` / `_git_auto_push()` / `load_name_map()` / `_save_master_df()` /
`run_auto_pipeline` / `generate_report_text` / 画像生成系 / WordPress系 / 機種画像紐づけ /
ban_map系** はいっさい変更していない。

**特に `_git_auto_push()` の targets へ `機種名変換.xlsx` を追加してはならない。**

### ㉑ 非回帰で守ること（機種名変換周りを変更するとき）

- **3保存経路すべてで同期する**
- **差分判定より前に ahead / behind を判定する**
- **未pushcommitがあれば停止する**
- **GitHub側が進んでいれば停止する**
- **push拒否で rollback しない**
- **次回の ahead 判定で停止する（「変更なし」と誤認しない）**
- **他ファイルの差分・stage を巻き込まない**
- **差分なしなら commit を作らない**
- **Cloud の競合を自動解決しない**

<!-- VERBATIM-END id=S04126 -->

<!-- VERBATIM-BEGIN id=S13451 src=CLAUDE.md@fde5030 lines=13451-13539 sha256=b66566e3990b7fd1d526005e9fc20533279da1144267661d40b1616fa1973234 -->
## Streamlit Cloud 起動障害：`packages.txt` 削除で復旧（2026-09-09・`625d29b`）

**正式記録。巻き戻し禁止。**対象は**Streamlit Cloud の起動（APT依存処理）だけ**。
正式コード commit は **`625d29b`**（`fix: 不要なAPT依存を削除してCloud起動エラーを回避`・
**`packages.txt` の削除のみ**・15行削除／追加0）。
**`streamlit_app.py` / `requirements.txt` / `runtime.txt` / その他コードは今回いっさい変更していない。**

### ① 障害内容

2026-09-09、Streamlit Cloud でアプリが起動しなくなった。
**`streamlit_app.py` の実行前**、**APT依存関係のインストール段階**で停止していた。

```
Processing dependencies...
Apt dependencies were installed from /mount/src/guild-image-app/packages.txt using apt-get.
E: Release file for http://deb.debian.org/debian-security/dists/bullseye-security/InRelease
   is expired (invalid since 1d ...)
   Updates for this repository will not be applied.
installer returned a non-zero exit code
Error during processing dependencies!
```

`apt-get install` ではなく **`apt-get update` の段階**で失敗している。
`bullseye-security` は **Debian 11 のセキュリティリポジトリ**で、Debian 11 の EOL に伴い
**Release ファイルの有効期限（Valid-Until）が切れた**ことによる。
ログには `Debian trixie`（Debian 13）・`bullseye-security`（Debian 11）・
`packages.microsoft.com/debian/11/prod` が同時に見えるが、これらは
**Streamlit Cloud のベースイメージ側が持つリポジトリ定義**であり、**当リポジトリの
`packages.txt` の内容（パッケージ名）が原因ではない**。
ただし **`packages.txt` が存在すると Cloud が APT 処理（update → install）を実行する**ため、
**ファイルの存在自体がトリガー**になっていた。

### ② `packages.txt` は旧 Playwright/Chromium 用で現在不要

削除した15項目は**すべて Playwright/Chromium のシステム依存ライブラリ**だった。

```
libnss3 / libnspr4 / libatk1.0-0 / libatk-bridge2.0-0 / libcups2 / libdrm2 /
libxkbcommon0 / libxcomposite1 / libxdamage1 / libxfixes3 / libxrandr2 /
libgbm1 / libasound2 / libpango-1.0-0 / libcairo2
```

**現在の Cloud 実行経路では1つも必要ないことを削除前に確認した。**

| 確認項目 | 結果 |
|---|---|
| `requirements.txt` の playwright / selenium / chromium / imgkit / dataframe_image / weasyprint / cairosvg / pyppeteer / kaleido | **0件**（Cloud にインストールされない） |
| Cloud実行経路（`streamlit_app.py` / `convert_narabi_pil.py` / `shimazu_renderer.py` / `wp_client.py`）のトップレベル import | **0件** |
| 実 import が残るファイル | `convert_20260408.py` / `convert_narabi_稲毛_20260415.py` / `fix_title_spaces.py` ＝ **旧スクリプトで Cloud では起動されない** |
| 並び・列画像 | **全13店舗が `convert_narabi_pil.py`**（`_NARABI_GENERIC`）。import は pandas / os / io / collections / PIL のみ＝**ブラウザ不使用** |
| `streamlit_app.py` の imgkit パッチ | `try: import imgkit, dataframe_image / except: pass` の**文字列**。未インストールなので常に握り潰され無効 |
| `_draw_weekly_table_image` の「Playwright実装に委譲」コメント | **記述が古いだけ**。委譲先 `_weekly_table_html_image()` は docstring どおり **PIL 実装（Playwright不使用・Cloud/ローカル共通版）** |
| フォント | `fonts/MochiyPopOne-Regular.ttf` / `NotoSansJP-Regular.ttf` を**リポジトリ同梱**で使用（APTのフォントパッケージに依存しない） |

`packages.txt` の最終変更は **`e34562e`（2026-06-04）**で、直前の
`205ce21` / `1b43288` / `f0762e7` / `988ea7b` は**いずれも Cloud 起動関連ファイルを触っていない**。
＝**「今日から急に起動しなくなった」のは外部要因（Debian 11 security の期限切れ）のタイミング。**

### ③ 対処＝`packages.txt` を削除して APT 処理自体を発生させない

- **`packages.txt` を削除**すると Cloud は APT 段階を実行しないため、この経路の失敗を回避できる。
- **`streamlit_app.py` をこの起動障害のために変更しない**（実際に変更していない）。
- **APT の workaround（sources.list 書き換え・`--allow-releaseinfo-change` 等）は追加しない。**
- ローカル起動は `packages.txt` を参照しないため**影響なし**。

### ④ 確認できた事実（誤記しないこと）

- **`packages.txt` 削除後、ユーザーが Streamlit Cloud のアプリを実際に開き、
  正常起動・アプリ画面の表示を確認した。これが正式に確認できた事実である。**
- **★Cloud ログ上で「APT処理が消えたこと」自体は Claude 側では直接確認していない。**
  リポジトリに Cloud アプリの URL が記録されておらず、`share.streamlit.io` は
  アカウント設定フォームを表示したため（アカウント作成・フォーム送信は行わない方針）
  コンソール・ログへ到達できなかった。
  **「Cloudログで APT 処理の消滅を確認済み」とは書かない。**

### ⑤ 今後の禁止事項

1. **`packages.txt` を理由なく復活させない**（存在するだけで Cloud の APT 処理が走る）
2. **APT の workaround を勝手に追加しない**
3. **この起動障害を理由に `streamlit_app.py` / `requirements.txt` / `runtime.txt` を変更しない**
4. **並び・列画像を browser 方式（Playwright / selenium / imgkit / dataframe_image）へ戻さない**
   （現在は `convert_narabi_pil.py` の PIL 実装）
5. **将来 Playwright/Chromium 等のブラウザ系処理を Cloud へ再導入する場合は、
   `requirements.txt` への追加と APT システム依存（`packages.txt`）を改めてセットで設計する。**
   その際は Cloud ベースイメージの Debian バージョンに合うパッケージ名かを必ず確認する
   （過去に `chromium-browser` / `wkhtmltopdf` が Debian trixie に存在せず失敗した事例あり＝`e34562e`）
6. **ログに `bullseye-security` / `packages.microsoft.com/debian/11/prod` が出ても、
   当リポジトリのファイルが原因と即断しない**（Cloud ベースイメージ側の定義）

<!-- VERBATIM-END id=S13451 -->

<!-- VERBATIM-BEGIN id=S25957 src=CLAUDE.md@fde5030 lines=25957-26046 sha256=47a80c64684fbc67f7db56343153d50106de9e5ef29a0a421a66b5547fb363c0 -->
## 【正式仕様】不正・未知の `page=` によるCloud無限rerunの防止（2026-10-12・`5c429cc`）

**正式仕様。巻き戻し禁止。**対象は**`main()` 最後の、どのページにも当てはまらない状態を処理する `else` だけ**（全ページ・全店舗共通）。
**8502と Streamlit Cloud 実機で確認済み（2026-10-12）。**既存節は削除・圧縮・統合・書き換えしない。

### A. 正式commit

| 項目 | 内容 |
|---|---|
| 正式commit | **`5c429cc96fa9fdadc7478da39ee36af1037252aa`**（`fix: 不正pageでの無限rerunを防止`・`streamlit_app.py` のみ・+4 / −3） |
| 変更箇所 | `main()` 最後の `else` だけ。新規・削除関数0 |

`5c429cc` の後の Cloud 自動commit **`0117d9f` / `2276df4`**（`work_progress.json` のみ）は有効な履歴として保全し、`git merge --ff-only origin/main` で取り込み済み。
**`5c429cc` へ reset・revert しない**（正式仕様の根拠commitであって HEAD を戻す意味ではない）。

### B. 症状

- Streamlit Cloud で `[RSS] main() 起動直後` が**1秒に数回**の頻度で出続け、アプリが動かないように見える。
- **SyntaxError / ImportError / ModuleNotFoundError / OOM / Segmentation fault / Secrets / GitHub API / Pision・Streamlit の例外は1件もない。**
- Manage app のログ画面に約1万行が溜まって重くなり、「起動していない」ように見える。新しいタブで開くと正常に表示される。
- 2026-10-12 は、修正を push した直後の反映待ちの間にも Cloud 上で連続rerunが再発しており、
  **11:05:02〜11:08:02 UTC の約3分間に約888回**（1秒に約5回）出ていた。

### C. 再現できた原因経路

URLの `page=` に**現在存在しない値**が入ると：

1. `_sync_from_query_params()` が未知の page を `st.session_state.page` へ入れる
2. `main()` 最後の `else` が **session_state だけ**を `store` に戻して `st.rerun()`
3. **URL側の未知の `page=` は残っている**ため、次の実行で 1 に戻って再び読み込まれる
4. 「戻す → 未知値を読み直す」を**待ち時間なしで繰り返す**

修正前の再現（`?page=__unknown_page__`）：**40秒で2,635回以上実行され停止しない**（AppTest）。
正常なページ（`?page=store`）では `main()` は1回で完了する。

### D. 正式修正

```python
    else:
        # 不正な状態はトップに戻す。URL の page も store に直さないと、
        # 次の実行で _sync_from_query_params() が未知の page を再び読み込み、
        # 「戻す→読み直す」の無限再実行になる（Cloud で main() が連続再実行した件）。
        _navigate("store")
```

- 旧：`st.session_state.page = "store"` ＋ `st.rerun()`
- 新：**`_navigate("store")`**（既存関数をそのまま使う）
- **session_state と URL の `page` を同時に `store` へ直す**ので、次の実行で `_sync_from_query_params()` が未知値を読み直さず、**2回で収束**する。
- `_navigate()` / `_sync_from_query_params()` の中身、正常ページのルーティング、戻る・進む（popstate）の仕組みは変更していない。

### E. 確認結果

**8502（`.git` なしの複製）**
- 未知の page は **`main()` 2回で停止**、URLは **`page=store`** に直る。
- 40秒観察して**2回のまま増加なし**。
- 日本語・空白を含む値、存在しない page 名（`work_progress` / `auto_mode`）、大文字の `STORE`、空白だけ、
  店舗付き（`store=新宿歌舞伎町`）・種類付き（`store=稲毛&type=foo`）の未知 page も**すべて2回で収束**。
- 正常17ページ（store / image_type / auto / auto_slump / auto_slump2 / かぶぱ auto_slump / rote / auto_article ×2 /
  other / other_slump / osusume_top / weekly_result_text / work / name_conversion / slump_graph / machine_image）は
  **修正前と同じく `main()` 1回・例外なし・URL変更なし**。
- 戻る・進む（トップ → 高田馬場 → ローテ用）正常。「戻る」で履歴の中の未知URLに入っても2回で収束。

**Cloud**
- 新コードへの更新前（11:05〜11:08 UTC）は連続rerunが実際に再発していた。
- **`Updated app!`（11:08:02 UTC）の後に連続rerunが停止**（その後は2回・1回だけ）。
- `?page=__unknown_page__` → **トップへ戻り、URLも `page=store`**。
- その後 **40秒超の観察でログの増加なし**（41秒間0行）。
- 通常ページ遷移（トップ → 高田馬場 → ローテ用）正常・エラー表示なし。
- **health 200 `ok`・約0.2秒**。8501 もHTTP 200。

### F. 発生源についての扱い（断定しない）

- **今回発生したタブの元URLそのものはログに残っていないため、発生源までは断定しない。**
- ただし、**同じ症状を確実に起こす無限rerun経路を再現・修正し、修正版の反映時点で Cloud 上の連続rerunが止まった**ことは記録する。
- 2026-10-08 の未解決事象（約55分間 `[RSS]` 約3,600回）は症状が同じで、**この経路が強く関連した可能性はあるが、
  10/8 の事象まで遡って原因確定とはしない。**
- 再発した場合は、開いていた全タブのURL（特に `?page=…`）・直前の操作・連続が始まる直前のログを控えてから調べる。

### G. 禁止事項・保全

1. `main()` 最後の `else` を、session_state だけを書き換えて `st.rerun()` する形へ戻さない
2. URLの `page` を残したまま再実行する処理を、ページ判定の外側に新しく作らない
3. `_navigate()` / `_sync_from_query_params()` を本仕様を理由に変更しない
4. 正常ページのルーティング・戻る／進む・popstate の仕組みを本仕様を理由に変えない
5. 発生源を断定した記録へ書き換えない
6. `auto_page_inputs.json`・`store_settings/新宿歌舞伎町.json`・`wrt_machines.json` の既存差分、未追跡4件、stash 5件、
   `C:\Program Files\Git\tmp_chk.json`、アプリ自動commit履歴を保全する。
   `git add .` / `git add -A` / reset / restore / clean / stash操作 / rebase / 通常merge / revert / force push / 削除操作は禁止
7. `5c429cc` へ reset・revert しない

<!-- VERBATIM-END id=S25957 -->


---

## 【正式仕様・後発例外】機種名変換.xlsxのローカル同期：ahead=0／behind>0時のみ安全なff-onlyを許可（2026-11-03・`36d25db`）

「機種名変換：保存時GitHub自動同期（2026-09-01 確定・`fae637e` / `bde3afb`）」の **⑧（`behind > 0` は停止）への後発例外**。⑧〜⑭・㉑の本文は書き換えず、この節で例外だけを追加する。**通常 merge／rebase を許可する変更ではない。**

| commit | 内容 |
|---|---|
| `5168d55` | `update: 機種名変換マスタを更新` — 停止していた未同期5行（上野新館11/2の1件を含む）を手動で `機種名変換.xlsx` 1ファイルだけ commit / push（データのみ） |
| **`36d25db`** | **機種名変換の自動同期：ahead=0・behind>0のときだけff-onlyで最新を取り込んでから機種名変換.xlsxだけcommit/push**（`streamlit_app.py` のみ・+77 / −14） |

### A. 従来停止の原因

- 従来は fetch → ahead / behind 確認で `behind > 0` なら一律に「GitHub側に新しいcommitがN件あります。自動でmerge/rebaseは行いません。」で停止していた
- Cloud が `work_progress.json` 等を auto commit するだけで behind>0 になる。ローカルが最新に追いつくのはセッション開始時の pull と画像生成・保存時の自動 push のときだけのため、通常運用で頻発した
- 結果、`機種名変換.xlsx` はローカル保存だけで GitHub／Cloud へ反映されないことがあった（2026-11-03：behind=3 で停止・未同期5行 → `5168d55` で手動反映）

### B. 対象経路

- `_sync_name_map()` の**ローカル分岐だけ**
- 機種名変換の3保存経路（📋マスタ保存／🔄変換実行の追加／🔍Pisionチェックの追加）はすべて `_sync_name_map_ui()` → `_sync_name_map()` を通る
- Cloud の Contents API 経路は変更しない

### C. ff-only 許可条件（すべて満たすときだけ）

- `ahead = 0`
- `behind > 0`
- `機種名変換.xlsx` に HEAD との差分がある
- `git merge --ff-only <fetch で取得した origin/main>` が成功する
- D の安全確認がすべて成功する

このとき：fetch → ff-only → 安全確認 → `機種名変換.xlsx` だけ stage → `機種名変換.xlsx` だけ commit → push

- behind>0 でも `機種名変換.xlsx` に差分が無ければ **ff-only は実行せず**「変更なし（同期不要）」で終了（Cloud 側 commit を無意味に取り込まない）

### D. ff 後の安全確認（1つでも NG なら commit / push しない）

1. HEAD が取得した origin/main と一致
2. `機種名変換.xlsx` の内容が ff 前と同一（sha1）で、HEAD との差分が残っている
3. ff 前に dirty だった他ファイルの内容（sha1）が不変
4. ahead = 0 / behind = 0

### E. 他 dirty は許容

- `auto_page_inputs.json`・`weekly_items.json`・`work_progress.json`・`store_settings`・その他既存 dirty・既存 stage 済みファイル・未追跡ファイルがあっても自動同期を止めない
- それらを stage・commit・変更しない（ローカル dirty と重なる取り込みは git 自身が ff-only を拒否 → G で停止）

### F. `機種名変換.xlsx` だけ stage／commit

- stage は `git add -- 機種名変換.xlsx` のみ。commit も pathspec 限定（`-- 機種名変換.xlsx`）
- 既存 stage は解除せず、今回の commit へ巻き込まない
- push 前に `git diff-tree --no-commit-id --name-only -r -z HEAD` で commit 内容が `機種名変換.xlsx` の1ファイルだけ、かつ ahead=1 であることを確認（日本語ファイル名の quote を避けるため `-z`）

### G. 停止条件（従来どおり停止・自動解決しない）

- fetch 失敗（「fetch失敗」と表示）
- ahead > 0（従来文言）
- ahead > 0 かつ behind > 0 の分岐（「分岐しています」と表示）
- ff-only 不可（merge conflict のおそれ・GitHub 側で `機種名変換.xlsx` が更新済み・ローカル dirty と重なる等。git のエラー文を添える）
- ff 後の安全確認 NG
- commit 内容が `機種名変換.xlsx` 以外を含む／commit 後 ahead ≠ 1（push しない）
- push 拒否
- その他想定外状態

禁止（今回も）：`git pull` / `git pull --rebase` / `git rebase` / 通常 merge / 自動競合解消 / stash（pop・apply・drop 含む）/ reset / restore / clean / `git add .` / `git add -A`。許可する履歴操作は `git merge --ff-only` だけ。

### H. push 競合時は自動再送しない

- ff 後に commit した直後に Cloud が push すると、こちらの push は拒否され得る
- 自動 rebase・自動再 push・自動ループはしない。「GitHub側が更新されたためpushできませんでした。ローカル保存とcommitは完了していますが、GitHubへは未反映です…」と表示して停止
- ローカル保存と commit は残る。次回は ahead／分岐として停止するため手動解消が必要（安全側の正式仕様・⑫⑬の考え方を維持）

### 成功通知

- ff-only で取り込んだ場合：「GitHubの最新（新しいcommit N件）をff-onlyで取り込んでからGitHubへ同期しました」（成功通知に統合）
- behind=0 の通常同期：従来どおり「GitHubへ同期しました」

### I. 検証ケース（一時 repo：bare remote＋ローカル clone＋Cloud 役 clone・全 PASS）

- A：ahead0/behind3・xlsx dirty・他 dirty あり → ff-only 成功・xlsx だけ commit/push・他 dirty の内容／status 不変
- B：ahead0/behind0 → 従来どおり commit/push
- C：ahead1/behind0 → 停止（HEAD・remote 不変）
- D：ahead1/behind1 → 分岐として停止
- E：Cloud が `weekly_items.json` を更新・ローカルも同ファイル dirty → ff-only 不可で停止（HEAD・内容不変）
- E2：Cloud 側で `機種名変換.xlsx` 更新済み → ff-only 不可で停止・ローカル xlsx 不変
- F：ff 後・push 直前に Cloud commit → push 拒否・自動 rebase／再 push なしで停止（次回は分岐として停止）
- G：他ファイル stage 済み＋未 stage dirty＋未追跡あり → 成功・既存 stage 維持・commit は xlsx だけ
- H：behind2・xlsx 差分なし → ff せず「変更なし」
- 検証途中で diff-tree の日本語名 quote により B まで停止する不具合を発見 → `-z` に修正後に全ケース再検証。本体の反映コードは検証した複製とバイト一致

### J. 他同期機能は変更なし

- Cloud の Contents API 経路・`_sync_name_map_ui()`・`_git_auto_push()`・`_git_auto_pull()`・`_sync_machine_image_master()`・work_progress 同期・weekly_items 同期・その他 GitHub 同期は変更なし
- 例外は **`機種名変換.xlsx` のローカル同期だけ**。⑳の「`_git_auto_push()` の targets へ `機種名変換.xlsx` を追加しない」も維持
- 注意：ff-only で取り込んだ commit に `streamlit_app.py` の変更が含まれる場合、8501 は次の rerun から新しいコードで動く（`_git_auto_pull()` と同じ）

### K. 既存⑧との関係

- ⑧「behind>0 なら自動 merge/rebase せず停止」の安全思想は維持
- `36d25db` 以降、**`機種名変換.xlsx` のローカル同期だけ**、`ahead=0` ＋ `behind>0` ＋ ff-only 可能 ＋ 安全再確認成功 のときに fast-forward のみ許可する後発例外
- ⑨（ahead>0 停止）・⑬（差分判定より前に ahead 判定）・⑭（分岐は自動解決しない）・㉑の非回帰項目は維持。通常 merge／rebase は引き続き禁止

---

## 【正式仕様・後発】ローカル起動時の自動pull（`_git_auto_pull`）：pull が失敗しても退避した保存データを作業ツリーへ戻す（2026-12-02・`7093060`）

**正式仕様。巻き戻し禁止。**対象は**ローカル（8501）の `_git_auto_pull()` だけ**（`main()` からセッションごとに1回・`_IS_CLOUD` では呼ばれない）。`_git_auto_push()`・自動commit／push の仕様・Cloud の Contents API 経路・保存JSONの構造は変えていない。

### A. 事故と原因（2026-12-02 14:58:58）

- 旧実装は「`git stash` → `git pull --rebase origin main`（`check=True`）→ 成功時だけ `git stash pop`」。
- pull が失敗すると例外処理へ飛び、**pop されないまま未コミットの `article_page_inputs.json`（新宿歌舞伎町の記事用②の2行）が stash に取り残された**（作業ツリーは HEAD の版に戻った）。失敗の原因（通信か同時実行か）は特定できていない。
- 同じ実装には次の問題もあった（合成リポジトリで再現）：
  - `pop` は stash@{0} を戻すだけなので、同時に別の処理が stash を積むと他人の stash を戻してしまう
  - rebase の途中で止まると、その状態のまま残る
  - pull 成功時でも、Cloud 側と同じ行を変更していると pop が **JSON に競合記号を書き込み、JSON が壊れる**
- 取り残された分は stash `f547a66895340cc433cdf47a0e50281b2a8fca90` から `git stash apply`（commit ID 指定・pop なし）で手動復元済み。この stash はバックアップとして残している（削除はユーザー判断）。

### B. 正式な動作（`7093060`・`streamlit_app.py` +83/−9）

1. 未コミット変更を `git stash push -m "guild-auto-pull <乱数ID>"` で退避し、一覧からこの印で**今回の stash の commit ID を特定**（stash@{0} などの番号に頼らない）
2. `git pull --rebase origin main` を実行（check なし）
3. 失敗時、`rebase-merge` / `rebase-apply` が残っていれば `git rebase --abort` で pull 前へ戻す
4. **成功・失敗のどちらでも**、専用補助関数 `_git_auto_pull_restore(commit ID)` で今回の stash だけを戻す：
   - 退避ファイルの一覧は `git diff --name-only -z`（日本語パスも正しく扱う）
   - 作業ツリーの同じファイルに新しい変更がある → **戻さない**（上書きしない）
   - `git merge-tree --write-tree` で**競合を事前判定**（作業ツリー・index・ref は変えない）→ 競合するなら**戻さない**（JSON に競合記号を書かない）
   - `git stash apply <commit ID>` のあと、各ファイルの blob が merge 結果と一致することを確認
   - 確認できたときだけ、**その commit ID の stash だけ**を一覧から外す（番号は直前に引き直して照合）
   - 戻せない・確認できないときは stash を残し、commit ID を含む警告を返す（呼び出し元の既存 toast で表示）
5. 戻り値 `(ok, msg)` と呼び出し元は従来どおり。`git reset --hard`・`git clean`・無条件の `pop`・既存 stash の削除は使わない

### C. 検証

- **合成リポジトリ**（bare リモート＋clone・合成JSON：article／auto／work_progress／`store_settings/テスト店舗.json`）で新旧を比較：
  - ① 未コミットあり＋pull成功：旧○ 新○
  - ②⑥ pull失敗（接続できないリモート）：**旧×（stash に取り残し） 新○（作業ツリーへ復元・stash 残りなし）**
  - ③ 既存 stash 3件＋pull失敗：**旧× 新○**（既存3件はそのまま）
  - ④ Cloud が同じ行を変更：**旧×（JSON が競合記号で壊れる） 新○**（JSON 正常・退避分は stash に保持して警告）
  - ⑤ 変更なし＋pull失敗：旧○ 新○（stash 操作なし）
  - ⑦ pull成功＋同じファイルの別の行を変更：旧○ 新○（両方残る）
  - R rebase の途中で失敗：**旧×（rebase 途中のまま） 新○**（abort して HEAD 元通り・復元）
  - ⑧a 途中で別の処理が stash を積む：新○（自分の分だけ戻して外す・他は残る）
  - ⑧b 2プロセス同時実行：新○（片方の pull は失敗するがデータは作業ツリーに復元・JSON 正常）
  - ⑨ stash 後に同じファイルへ新しい書き込み：新○（新しい書き込みを残し、退避分は stash に保持）
  - 新実装は全10ケース合格、旧実装は②③④Rの4ケース不合格
- **本体8501（反映後）**：画面を開いて自動pullが2回動作（15:57:04・15:57:12）。未コミットの `article_page_inputs.json` は維持（SHA256 不変）、stash 一覧（8件・`f547a66` を含む）は作業前と同一、`guild-auto-pull` の stash 残りなし、例外・toast なし
- **実際の GitHub での pull 失敗・競合・通信障害は再現していない**（合成リポジトリの結果を根拠とする）

### D. 禁止事項

1. 今回の stash を番号（stash@{0}）で扱う実装に戻さない／無条件の `git stash pop` に戻さない
2. 競合の事前判定（`merge-tree`）を外して `apply` しない（JSON に競合記号を書き込まない）
3. 戻せたことを確認する前に stash を外さない／他の stash を操作しない
4. `git reset --hard`・`git clean` などで作業ツリーを強制的に戻さない
5. `_git_auto_push()` や Cloud の同期経路へ本対応を広げない（別承認）

## 【正式仕様・後発】Cloudデータのバックアップ／選択的な復元（管理者専用ページ `?page=cloud_backup`）と、Rebootなしでのスロバース47店舗反映（2026-12-04・`5a1b681`）

`S00864`（store_settings の正データ源と Cloud 運用ルール）の「Cloud 上の編集値はコンテナ内にしか無く、Reboot で消える」への対策。既存の GitHub 自動保存（`_GH_SYNC_FILES` の4ファイル・ローカルの `_git_auto_push`）、画像生成・Pision・slotterguild・X投稿用画像の仕様は変更しない。

### ① 構成
- 新規 `cloud_backup.py`（Streamlit に依存しない処理）・`cloud_backup_page.py`（画面）・`cloud_backup_admin.json`（管理者パスワードの PBKDF2 ハッシュと塩だけ）
- `streamlit_app.py` は `main()` の page 分岐に `cloud_backup` を1つ足しただけ。トップ・サイドバーにボタンは出さない（URL `?page=cloud_backup` を直接開く）
- `.gitignore` に `_cloud_backup/`（復元前の退避ZIP・認証失敗の記録。コンテナ内だけ）
- requirements.txt・packages.txt は変更しない（依存の変更は Cloud の完全な再デプロイを起こすため）

### ② 管理者認証
- Secrets の `CLOUD_BACKUP_PASSWORD` があればそれ、無ければ `cloud_backup_admin.json`（PBKDF2-SHA256・60万回・塩16バイト）。どちらも無ければ案内だけで何もできない
- リポジトリは公開のため、パスワードは `make_cloud_backup_admin.py` が作る32文字の乱数（約192ビット）。20文字未満は作れない。パスワードはユーザー本人が保管し、リポジトリ・ログ・チャットに出さない
- 未認証では「バックアップを作る／読み直す／復元」のボタン・ダウンロード・アップロード欄を出さない。照合は時間差の出ない比較、失敗ごとに1秒待ち
- 失敗回数：同じセッションで5回、アプリ全体（全セッション共通）で15分に10回失敗すると15分はだれも入力できない（記録は時刻だけ・`_cloud_backup/auth_fail.json` とメモリ）
- 既存のトークン・パスワードは使わない

### ③ バックアップ（読み取りだけ・どのファイルも変更しない）
- 復元対象（data/）：`store_settings/{店舗}.json`（`_` で始まる店舗一覧は除く）・`auto_page_inputs.json`・`auto_page_persistent_inputs.json`・`article_page_inputs.json`・`wrt_machines.json`・`_tmp_xpost/layouts.json`
- 参考（reference/・復元しない）：`store_settings/_*.json`（店舗一覧）と GitHub 同期済みの `weekly_items.json`・`rote_machines.json`・`article_shared_inputs.json`・`work_progress.json`
- 入れない：画像・素材・出力・`.env`・`.streamlit`・管理者ハッシュ・許可リスト外のファイル
- `manifest.json`（形式 `guild-cloud-backup`・版1・作成日時・各ファイルの役割・SHA256・サイズ）。画面に「このコンテナのスロバース用店舗一覧は N 店舗」と表示。壊れた（JSON として読めない）ファイルは入れたうえで警告し、そのファイルだけ復元対象外

### ④ 店舗一覧・設定を読み直す
- `st.cache_data.clear()` だけ（ファイルは変えない）。コードの push で Cloud のファイルは更新されるが、`_load_other_stores` などのキャッシュは残るため、Reboot せずに最新の店舗一覧を表示できる

### ⑤ 復元（Cloud でだけ・選んだものだけ）
- ZIP 検査：形式・版・許可リスト（パス移動 `..`・絶対パス・`\`・フォルダ・暗号化・重複を拒否）・件数400／1ファイル10MB／合計60MB／ZIP 30MB／圧縮率200倍までの上限・SHA256・manifest との過不足
- ファイル×一番上のキー（店舗設定は設定項目、入力値は Excel／店舗、X投稿は配置キー）ごとに「同じ／違う／バックアップにだけある／今だけにある（触らない）」を表示。何も選ばれていない状態から、必要なキーだけ選ぶ。今の店舗一覧に無い店舗は警告
- 確認チェックを入れて実行。今のファイルへ選んだキーだけ差し込み（丸ごと上書きしない・今だけのキーは残す）。今のファイルが壊れている・形式が違うファイルは復元しない
- 書く前に変わるファイルの今の中身を `_cloud_backup/restore_before_*.zip` に退避（ダウンロード可）。一時ファイル→置き換えで、途中で失敗したら置き換え済みを元へ戻す。実行後に `st.cache_data.clear()`
- ローカル（Windows）では復元しない（ローカルは git と自動同期するため）。git・GitHub API を一切使わない（既存の自動保存と干渉しない）。店舗一覧と GitHub 同期済み4ファイルは復元対象外なので、古いバックアップで GitHub の新しい内容（47店舗など）を戻さない

### ⑥ 検証
- 隔離複製（.gitなし・テスト用データ）で `test_cloud_backup.py` 43/43（バックアップ前後の SHA256 一致・選択的復元・44店舗の旧Cloud→47店舗への復元で店舗一覧が47のまま・不正ZIP 11種・途中失敗の巻き戻し・Secrets 非混入・管理者ハッシュ）、`test_cloud_backup_ui.py`（Streamlit AppTest）14/14（未認証で何も出ない・セッション5回／全体10回の制限・ロック中は正しいパスワードも不可・ローカルは復元欄なし・ログにパスワードが出ない）
- 本番：ユーザーが Cloud の利用者なし・重要データの控え・初回 push で消える可能性を了承したうえで push（`5a1b681`）。Reboot なしで Cloud に管理者ページが出た。ユーザーが Cloud で最初のバックアップを作成・ダウンロード（`cloud_backup_20261204_112105.zip`・復元対象53ファイル＝店舗設定48＋入力値など5・参考7・壊れたファイルなし・Secrets なし・参考の店舗一覧は47）。Git 管理外の `_tmp_xpost/layouts.json` も入っていたため、この push で Cloud のファイルは消えていなかった
- 「読み直す」で Cloud のスロバース用が 47店舗（マルハン10／楽園8／エスパス6／その他23）・追加3店舗（エスパス秋葉原・レイトギャップ平和島・コンサートホールエフ成増）のページ表示・トップの並びが変わらないことを確認（Reboot なし・復元なし）

### ⑦ 運用
- Reboot の前、Cloud で大事な入力をした後は、`?page=cloud_backup` でバックアップを作りダウンロードして保管する（ZIP を作っただけでは退避にならない）
- store_settings を GitHub で更新したら、まず「読み直す」を試し、反映されないときだけ Reboot を検討する
- Reboot 後に Cloud だけの入力が必要なら、同じページで ZIP を読み込み、差分を見て必要なキーだけ復元する

### ⑧ 残るリスク
- Streamlit 公式文書は、push・Secrets 保存・12時間無アクセスのスリープで Cloud のファイルが残るかを書いていない。今回の push では残ったが、今後も残る保証は無い（定期的なバックアップで補う）
- 全体ロックは、他人が入力を続けると管理者も15分入れない。Cloud が複数プロセスで動く場合、メモリ側の制限はプロセスごと（ファイル側は共通）
- 同時に2人が復元する場合の排他は無い（管理者1人の運用）。画像・素材は対象外（X投稿の確定配置は戻せるが、素材は⑥の作り直しが必要）


## 【正式仕様・後発】機種画像紐づけ：Lアサルトリリィの簡略名をアサルトリリィへ変更（2026-12-10・`4dac51b`）

**データのみの変更（コード変更なし）。**

- `masters/machine_image_master.xlsx`：簡略名 `Lアサルトリリィ` → `アサルトリリィ`（画像グループID `assaultlily`・`assets/machine_images/assaultlily_panel.png` は維持。液晶画像は従来どおり0枚）
- `機種名変換.xlsx`：変換後（C列）が `Lアサルトリリィ` の3行（変換前 `L アサルトリリィ` / `アサルトリリィ` / `LアサルトリリィNA`）だけ `アサルトリリィ` へ。変換前（B列）は変更なし
- Pision の元の機種名（`displayName`＝`Lアサルトリリィ`・新宿歌舞伎町 hall 501 で確認）は変えない。変換で簡略名 `アサルトリリィ` になり、`get_machine_images()` で `assaultlily` のパネルに紐づく
- 紐づけ（`machine_image_master`）と変換後（`機種名変換`）の簡略名は**必ず一致させる**。片方だけ変えると画像が付かなくなる（旧名 `Lアサルトリリィ` ではもう紐づかない）
- 変更前に `アサルトリリィ` の紐づけは無く、競合なし。他機種の変換1617件・紐づけ179件の差はこの1機種だけ（スクリプトで前後比較）
- 保存済み入力（`article_page_inputs.json` の `art_kojin_y_*_新宿歌舞伎町` などに残る `Lアサルトリリィ`）は一括置換していない
- 検証：.gitなしの隔離複製（8534）で、紐づけ一覧に `Lアサルトリリィ` が出ず `アサルトリリィ`→`assaultlily` のパネルが表示されること、`_insert_panel_into_machine_img()` の出力が変更前と画素一致することを確認

## 【正式仕様・後発】Cloud保存データの自動保存・自動復元 v2.1（非公開リポジトリ・対象5ファイル・store_settings 対象外・トークン更新は認証情報だけ差し替え）（2026-12-10・`2408c2d`）

12/04 の手動バックアップ／選択復元（`5a1b681`）は**緊急時の手段としてそのまま残す**。変更しないもの：
- 既存の GitHub 同期（`_GH_SYNC_FILES` の4ファイル）
- ローカルの `_git_auto_pull`／`_git_auto_push`
- 画像生成・Pision・slotterguild・X投稿の結合の仕様

### ① 構成
- 新規 `cloud_autosave.py`（Streamlit に依存しない）
- `streamlit_app.py` は `main()` の `init_session_state()` の直前に12行を足すだけ
  - `_IS_CLOUD` のときだけ `cloud_autosave.boot()` を呼ぶ
  - 例外は握りつぶして起動を続ける
  - 確認が必要なときだけ toast を1回出す
- `cloud_backup_page.py` に「④ 自動保存・自動復元の状態」を追加（認証後だけ・①②の後、③の前）。①〜③の内容・順序は変えない
- requirements.txt・packages.txt・.gitignore は変えない（退避先 `_cloud_backup/` は ignore 済み）
- ローカル（Windows）では何もしない（`boot()` を呼ばない・`_cloud_backup` も作らない）

### ② 保存先と Secrets
- 保存先は**非公開の別リポジトリ**の専用ブランチ（既定 `cloud-autosave`）。Git Data API で、強制なしの早送り更新（`force: false`）
- Secrets：
  - `CLOUD_AUTOSAVE_REPO`（本番は `tama0520/guild-image-app-data`）
  - `CLOUD_AUTOSAVE_TOKEN`（fine-grained・保存先リポジトリだけ・Contents: Read and write）
  - 任意で `CLOUD_AUTOSAVE_BRANCH`
- 未設定なら何もしない（④は「未設定」）。アプリ本体のリポジトリや公開リポジトリが指定されたら保存しない
- 既存の `GITHUB_TOKEN` は main の初期データ（base）を**読むだけ**（期限切れならトークンなしで読み直す）
- トークンは画面・ログ・エラー文・送信データに出さない
- トークンの期限切れ・取り消しは保存失敗として扱う
  - ④に「保存失敗（トークンを確認してください）」と出し、toast でも知らせる
  - ファイルと保存先は変えず、入力は残る

### ③ 対象（この5ファイルだけ）
- `auto_page_inputs.json`・`auto_page_persistent_inputs.json`・`article_page_inputs.json`・`wrt_machines.json`・`_tmp_xpost/layouts.json`
- **対象外**：
  - `store_settings/*.json`（S00864 のとおり GitHub が正。Cloud の編集を保存・復元しない）と `store_settings/_*.json`
  - GitHub 同期の4ファイル（`weekly_items.json`・`rote_machines.json`・`article_shared_inputs.json`・`work_progress.json`）
  - 画像・スランプ画像・`_tmp_xpost/materials`・その他の一時ファイル
- 保存先の目録に対象外のファイル（店舗設定など）があれば、何も書かずに停止する

### ④ 保存
- 5秒ごとにファイルの変化を見て、変化があったときだけ**一番上のキー単位**で保存する
  - 変化が止まってから3秒待ち、保存の間隔は最短10秒
  - 中身が同じ書き込み（毎描画の `_save_auto_inputs`）では保存しない
- 保存の成功は「ブランチの更新まで終わった」ときだけ。失敗したら30秒〜10分で再試行し、ファイルは変えない
- 削除の扱い（削除ガード）：
  - 一部のキーを消した場合は、削除として保存する
  - 次の場合は削除を送らずに保留して警告する（layouts.json の他の確定配置を守るため）
    - ファイルそのものが無い、または読めない
    - キーが main または保存済みの半分未満になった（5キー以上のとき）
- 初回（保存先が空）はファイルを書き換えない。main と違う Cloud だけの値を初回保存し、読み戻して SHA256 まで確認する

### ⑤ 起動時の復元
- キーごとに「今の値／保存値／保存時の基準（main）／起動時の値」を比べる
  - 今の値が基準のままのキーだけ、保存値で置き換える
  - 起動後に編集されたキーは上書きしない
- **競合**として扱うキー：main と Cloud の両方で変わったキー、別プロセスが同じキーを同時に変えたキー
  - 今の値を残し、保存側の値は保存先に保管する（管理者が④で選ぶまで消さない）
- 書き換える前に、変わるファイルの今の中身を `_cloud_backup/autorestore_before_*.zip` に退避する。途中で失敗したら元へ戻す
- 保存データが壊れている（SHA256 不一致・目録破損）ときは、何も書かずに停止する。④で原因を確認してから再開する（確認チェック必須）

### ⑥ S00864 との関係（後発の補足・S00864 の本文は変更しない）
- S00864 ①〜⑦はそのまま有効
  - 店舗設定（⑤オススメなど）は自動保存の対象外で、正データは GitHub
  - Cloud で編集した店舗設定は従来どおり Reboot で消え、自動では戻らない
- 自動保存は GitHub main（公開リポジトリ）へは書かない（非公開の別リポジトリだけ）。そのため、S00864 ⑥の「push だけの同期の禁止」には当たらない
- 12/04 ⑦運用の「Reboot 前に手動バックアップ」は、**Cloud 実機で自動保存と起動時の復元を確認できるまで続ける**
  - 確認後は「④で未送信 0 件を確認」に置き換える
  - 手動バックアップは、その後も次の場面で使う：初回導入時・トークン入れ替え前・停止中・店舗設定を Cloud で救済したいとき

### ⑦ トークンの更新（認証情報だけ差し替え・Cloud 実機は未確認）
- 画面を表示するたびに、`boot()` が Secrets の `CLOUD_AUTOSAVE_TOKEN` を読み直す
  - 今のトークンと違うときだけ、`Engine.update_token()` で**認証情報だけ**差し替える
  - 比較は `hmac.compare_digest` で行い、値は記録しない
- 差し替えで変えないもの：保存先・基準値・競合・保存履歴・復元済みかどうか・未保存の変更・監視スレッド（1本のまま）
- 復元はやり直さない。起動時から未復元だった場合だけ、差し替え後の定期処理で最初の復元を行う
- 保存の途中は差し替えない（次の画面表示で行う。画面は待たせない）
- `CLOUD_AUTOSAVE_REPO`・`CLOUD_AUTOSAVE_BRANCH` の変更は切り替えない（④に「Reboot の後に反映」と警告）
- トークンが Secrets から消えた場合は、今のトークンのまま動く
- Cloud で Secrets を保存したとき、動いているプロセスに新しい値が届くか（または再起動になるか）は**未確認**
- 更新の手順（再起動にも備える）：
  1. ④で未送信 0 件を確認し、手動バックアップ ZIP を取る
  2. GitHub でトークンを Regenerate する
  3. Secrets のトークンだけを書き換える
  4. 1〜2分後に④で「新しいトークンに切り替えました」と保存時刻の更新を確認する。出なければ、承認を得て Reboot し、起動時の復元を確認する

### ⑧ 検証
- 正式反映したコード（最新 main `60efe4d` ＋3ファイル）の .gitなし隔離複製・偽の GitHub で確認：
  - 単体 44/44
  - L1（layouts.json）14/14
  - トークン更新 T1〜T15 15/15
  - 管理者ページ④ 6項目＋11/11
  - AppTest 15ページ（ローカル模擬は元の版と同一・Cloud 模擬は例外0）
  - AST（`main()` 以外同一・画像生成72件同一）
- 実 API（検証用の非公開リポジトリ・合成データ）：82/82（実 API 78・模擬応答の併用 4）＋トークン切り替え 20/20
- 反映前に Cloud の手動バックアップ ZIP（`cloud_backup_20261210_082328.zip`・データ60件・対象5ファイルあり・layouts.json 4キー）を取得・点検済み
- Cloud 実機で未確認のもの（反映後に確認して追記する）：
  - コンテナ内の git
  - Secrets を保存したときの挙動
  - 5秒監視
  - 起動時の復元
  - Reboot 後の復元

## 【正式仕様・後発】store_settings の店舗ごとの設定も Cloud 自動保存（キー単位・A2 の保護込み）／S00864 の運用ルールの更新（2026-12-22・`b32948f`）

S00864（store_settings の正データ源と Cloud 運用ルール）と v2.1 ③の「store_settings 対象外」への後発の更新。**S00864 の本文（VERBATIM）は変更しない。**同じ日の A2（`14f9761`：main の更新で作業ツリーが HEAD に戻ったときに保存済みキーを保護）の上に載せる。

### ① 対象
- `store_settings/<店舗>.json`（store_settings 直下の店舗ごとの設定）を、v2.1 の5ファイルに加えて自動保存・起動時の復元の対象にする
- 対象外：`store_settings/_*.json`（店舗一覧）・下のフォルダ・`..`・隠しファイル・`.json` 以外・逆スラッシュを含むパス（`cloud_autosave.is_store_rel`）。保存先の目録にこれらがあれば、何も書かずに停止する（v2.1 と同じ）
- 新しい店舗（main に無いファイル）も保存・復元する（Reboot 後はファイルごと作り直す）

### ② 保存の単位と仕組み
- 店舗ごとの JSON の**一番上のキー単位**（`recommended_machines_N` の9枠は1単位）。v2.1 の保存・起動時の復元・競合・削除ガード、A2 の保護・書き戻しをそのまま使う
  - main と Cloud の両方が同じキーを変えた → 競合として保管（管理者が④で選ぶまで消さない）
  - 別のキーの変更は両立する
  - 1キーしかない店舗（`rec_enabled` だけ）でも、HEAD への巻き戻りは A2 の保護で守る（大量削除ガードは5キー未満なので働かない）
- git が使えないときの main の読み取り（GitHub main 経路）でも store_settings 直下を読む（取得は1回増えるだけ）

### ③ アプリの保存（streamlit_app.py）
- 店舗設定の保存6経路（`_save_rec_titles`・`_save_rec_machines`・`_save_rec_enabled`・`_save_art_variety`・`_save_art_osusume`・⑧実行時の⑤保存）は `_update_store_settings` を通す
  - 鍵の中で今のファイルを読む → 必要なキーだけ更新 → 一時ファイルへ書いてから置き換える
  - 読めないときは保存しない（`{}` から書き直さない）・書き込みに失敗したら元のファイルを残す
  - どのキーを更新するかの判定（⑤の未描画の欄は既存の値のまま・店舗スコープ）と JSON の形式は変えない
- 鍵（`cloud_backup.is_locked_rel`）は、アプリの保存・手動復元・起動時の復元・書き戻しで共通

### ④ S00864 の運用ルールの更新
- 正データの考え方：**main（GitHub）の値を基準に、Cloud で変えた項目だけを非公開の保存先に保存し、起動時に重ねる**
- S00864 ③④の「Cloud 上では⑤・記事用バラエティを編集しない」は廃止する。Cloud で編集した店舗設定は Reboot や main の更新でも失われない
- S00864 ⑥の「push だけの同期の禁止」には当たらない（GitHub main へは書かない）
- **Cloud からローカル・GitHub main への自動の逆同期はしない。**Cloud の変更はローカルに届かないので、同じ項目は競合として管理者が判断する
- 店舗の追加・店舗一覧の編集は、従来どおりローカルで行って push する

### ⑤ 導入時の記録（2026-12-22）
- push（16:37）の取り込みで、Cloud にだけあった渋谷新館の6キー（`recommended_title_1〜3`・`recommended_machines_1〜3`）が main の値に戻った
  - 店舗設定は描画のたびに保存し直さないため戻らなかった（auto などは各画面が保存し直すので戻る）。新しい仕組みが動く前の値なので、保存先にも無かった
- 承認を得て、反映前の ZIP（`cloud_backup_20261222_073059.zip`）から6キーだけを管理者ページの選択復元で戻し、自動保存の目録に同じ値で入ったことを照合した（6/6・`306e39b`・128キー・競合0）
- 今後、新しい対象を自動保存に加えるときは、**push の前に**その対象が保存先へ入っていることを確かめるか、反映前の ZIP から戻す手順を用意しておく

### ⑥ 検証
- 隔離環境（一時 git リポジトリ・偽の保存先）：店舗設定 28/28（基本・別キー両立・同一キー競合・HEAD への巻き戻り・新規店舗・日本語/空白の店舗名・対象外のパス・1キーの店舗8項目・アプリの保存6経路・読み込み/書き込み失敗・同時保存・アプリの保存と書き戻しの同時実行・保存バイト列の一致・GitHub main 経路）＋ A2 の回帰 46/46

## 【正式仕様・後発】X投稿の配置（layouts.json）の同時保存対策／大量削除ガード中の「main への丸ごと巻き戻り」の自動書き戻し（2026-12-25・`82e65b4`）

v2.1 の自動保存・A2（`14f9761`）・store_settings の自動保存（`b32948f`）への後発の追加。**既存の正式仕様の本文は変更しない。**

### ① 経緯（2026-12-23〜25）
- 12/23 12:52〜13:00：Cloud の `_tmp_xpost/layouts.json` が空から作り直され、93件→16件になった（2店舗のX投稿の配置を同時に編集していた時間帯）。原因は `xpost_layout.save_record` の同時保存が最有力（鍵なし・一時ファイル名が固定・読めないと `{}` から書き直す）。大量削除ガードが保存を保留したので、保存側の93件は残った
- 12/25：パラッツォ三郷中央・マルハン大山の店舗設定が、Cloud 上で main の内容（19→1キー）に戻った。大量削除ガードがファイル単位で先に保留するため、A2 の書き戻しの対象にならなかった
- 12/25 14:05：管理者ページ③の選択復元（129キー）で復旧した（自動保存 `a71c59d`・253キー）

### ② 対策①：X投稿の配置の保存（xpost_layout.py・cloud_backup.py・streamlit_app.py）
- `save_record` は、`cloud_backup.file_lock` の共通の鍵の中で「今のファイルを読む→1キーだけ更新→書く」を行う。`LOCKED_RELS` に `_tmp_xpost/layouts.json` を加え、自動保存の書き戻し（`_write_plan`）・手動復元（`apply_restore`）と排他にする
- 書き込みは、毎回違う一時ファイル（`mkstemp`）へ書き切り、`fsync` の後に `os.replace` で置き換える
- ファイルがあるのに読めない・辞書でないときは、`LayoutsUnreadable` を出して**保存しない**（`{}` から書き直さない）。ファイルが無いときだけ新しく作る。状態は `layouts_status()`（`ok`／`missing`／`broken`）
- `load_record` は、読めないときは従来どおり `None`（⑧は「配置なし」として素材画像を出す）
- X投稿エディターは、`broken` のときに自動配置・保存の前で止め、エラーを表示する
- 保存形式（`indent=1`・`ensure_ascii=False`）・キーの形・配置の仕様・操作は変えない

### ③ 対策②：大量削除ガード中の main への丸ごと巻き戻り（cloud_autosave.py）
- 大量削除ガード（5キー以上・半分未満）は従来どおり保存を保留する（削除を送らない）
- ガードの中で `_guard_revert` を呼び、次の条件をすべて満たすときだけ、保存済みの値を A2 の書き戻し候補（`kind="revert"`・`guard=True`）にする
  - `_tmp_xpost/` ではない（X投稿の配置は対象外・従来どおり手動復元）
  - main（git の HEAD）にあるファイルで、HEAD を判定できる
  - 今のファイルの全キーが HEAD とまったく同じ（＝丸ごと戻った形）。1キーでも違えば対象外。破損・不存在はこの前の既存経路で止まる
- 書き戻しは既存の `_heal`（30秒以上・2回の確認・保存先の HEAD と git の HEAD の照合・キーごとの直前照合・読んだ後にファイルが変われば書かない）
- 待機中に新しい入力があったとき
  - 別キー：候補のキーが main の値のままなら確認を続け、書き戻しは保存値のキーだけを今のファイルへ合わせる（新しい入力は残る）。キー数が戻るとガードが外れ、次の保存で新しい入力も保存される
  - 同じキー：書き戻さない。ガードが外れた後に新しい値を保存し、以前の保存値は競合として保管する（`_guard_lost` の既存処理）
- 記録の文は通常の書き戻しと区別する（「main の内容に丸ごと戻ったため、保存を保留したまま…（大量削除ガード中…）」「…丸ごと戻っていたため（大量削除ガード中）、保存値を書き戻しました」）
- 制約：意図して main と同じ中身へ丸ごと戻した場合も保存値へ戻す（アプリの店舗設定の保存経路にはキーを消す処理が無いため、通常の操作ではこの形にならない）。戻したいときは管理者ページ③で目的の値を復元する

### ④ 検証と反映
- 隔離環境：対策① 20/20、対策② 21/21、既存（A2 30・A2追加 16・store_settings 28・書き戻し 32）すべて合格
- 反映前：最新 ZIP（12/25 15:47）と自動保存の違いが0件であることを照合した
- 反映後：Cloud は main の更新で自動で再起動した（Reboot なし・instance `8b5186c2a964`）。自動保存 `310125b` は253キーで値の違い0件（キーの並び順だけ変化）・競合2件はそのまま
- 対策②の実際の自動書き戻しは、自然に起きたときに管理者ページの記録で確認する

## 【正式仕様・後発】Cloud自動保存：競合に同じ値が保管済みでも、有効な保存値の保護を省略しない（2026-12-28・`ada33f9`）

A2（`14f9761`）と大量削除ガード中の自動書き戻し（`82e65b4`）への後発の修正。**既存の正式仕様の本文は変更しない。**

### ① 経緯と発生条件
- 12/28 17:25 の仕様書の push（`02fae7f`）の後、`auto_page_inputs.json` の「20261225_ウエスタン環七南葛西_20S.xlsx」が保存対象から外れた（306→305件）。最後の値は競合の保管に残っている
- 次の3つが重なると起きる
  1. 保存中の値と、競合に保管済みの値が同じ
  2. push の取り込みで、作業ツリーが main の HEAD に戻る
  3. main 側はそのキーを変えていない
- 旧処理は「競合に同じ値があるか」だけを見て保護を省いていた。main に無いキーは保存対象から消え、main にあるキーは main の値に戻る

### ② 修正（cloud_autosave.py のみ）
- `_moved_to_conflict()` を追加し、`_guard_lost`（A2 の保護）と `_guard_revert`（大量削除ガード中の書き戻し候補）の両方で使う
- 保護を省くのは「main 側がそのキーを変えていて（HEAD の値が保存時の base と違う）、保存値が競合に保管済み」のときだけ。`_heal` が競合へ移すときと同じ判定
- HEAD を判定できないときは省かない（保存値を残して、次にもう一度判断する）

### ③ 競合の保管と、有効な保存値の保護は別のもの
- 競合に同じ値があることは、今の保存値を守らない理由にならない
- **過去の競合値は自動で復元しない。**保存対象に無いキーは、競合に値があっても戻さない（管理者が選ぶ）

### ④ 変えないもの
- main 側が同じキーを変えたときは main の値を使い、以前の Cloud の値は競合に保管する
- 新しい入力の優先・別キーの両立・1キーだけの意図した削除・大量削除ガード・管理者による競合の解消・同じキーの競合を重ねて登録しないこと

### ⑤ 検証
- 隔離環境：新しい検証 28/28（連続 push・起動し直し・新しい入力・main 側の変更・競合の解消・大量削除ガード中・HEAD を読めないとき）、既存の回帰 147/147（A2 30・A2追加 16・書き戻し 32・store_settings 28・大量削除ガード 21・配置 20）
- 発生直前の本番の保存データの写しで仕様書の push を再生：修正前は 306→305件、修正後は 306件のまま（値・配置118件・競合17件も不変）

### ⑥ 運用
- `.py` の変更は、取り込みの後に画面が開かれて読み込み直されてから効く。反映の push の瞬間は旧処理が動いていることがある。自動保存の起動IDは保存があったときにだけ記録されるので、切り替わりは起動ログで確かめる（今回は承認を得て 12/28 18:02 に Reboot し、main を取得し直したことを確認）
- 競合の解消・過去の値の復元は、管理者が管理者ページで行う
