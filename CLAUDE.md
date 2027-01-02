# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 開発ルール

**このセクションは他のすべてのセクションに優先する。作業を始める前に必ず読むこと。**

### 正式な情報源

**リポジトリ内のドキュメントを唯一の正式な情報源とする。**
過去の会話や記憶よりも、以下を常に優先する：

- `CLAUDE.md` および `docs/specs/` 配下の対象仕様書
- `docs/pision_cloud_notes.md`
- Git履歴
- 現在のコード

会話の記憶は資料の代替にならない。正式仕様・既知問題・禁止事項はすべて上記に記録されている。

### 作業開始時の確認順序

作業を始めるときは、必ずこの順番で確認してから回答・実装する：

1. `CLAUDE.md` および `docs/specs/` 配下の対象仕様書（対象機能に対応するもの）
2. `docs/pision_cloud_notes.md`
3. Git履歴（必要に応じて `git log` / `git blame` / `git diff`）
4. 現在のコード

### 基本ルール

- **推測で実装しない。**
- **過去仕様へ勝手に戻さない。**
- **Git履歴と資料を優先する。**
- 不明点は**まず資料とGit履歴を確認**し、それでも分からない場合だけユーザーへ確認する。

### 未コミット状態でアプリを動かしたまま検証しない（2026-08-10 確定・`55e7752`）

**このリポジトリはアプリ自身が `git stash` / `--autostash` を実行する。**

- `_git_auto_pull()`（streamlit_app.py 2650行・`main()` からセッション1回）＝
  `git stash` → `git pull --rebase` → `git stash pop`
- `_git_auto_push()`（2672行・保存/画像生成のたび）＝ `git pull --rebase --autostash`

この数秒の窓では**作業ツリーが HEAD へ戻る**。**Streamlit は rerun のたびにスクリプトを
読み直す**ため、窓に入った rerun は**HEAD版（＝修正前）のコードで実行される**。
その結果、未コミットの修正は「ファイルには存在するのに効かない」状態になり、
旧コードが設定JSONを壊し続ける（2026-08-10 に⑤の機種名が3回全消しされた事故の真因）。

**運用ルール：**
1. 保存系バグの修正を実機確認するときは、**未コミットのままアプリを動かし続けない**
2. 手順は必ず **アプリ停止 → コードのみ先にコミット → 設定データ復元 → 再起動 → 実機確認**
3. **「データ復元 → その後コミット」の順にしない**（復元した値が stash 窓の旧コードで再び壊れる）
4. `_git_auto_push()` の対象には **`store_settings` が含まれる**。壊れた設定JSONが
   そのまま commit / push され Cloud へ伝播し得るので、破壊を検知したら**まずアプリを停止**する
5. reflog の `reset: moving to HEAD` は stash/autostash の痕跡。設定JSONが壊れた時刻と
   突き合わせると、この経路かどうかを判別できる

### 大きな変更の手順（必須）

以下の順序を必須とする。**ユーザー承認より前に実装しない。**

1. 調査
2. 原因報告
3. 最小修正案
4. ユーザー承認
5. 実装
6. ローカル確認
7. コミット
8. push
9. 結果報告

### コミット前

- **ローカル確認必須。**
- **不要な変更を含めない**（対象ファイルのみをコミットする）。

### コミット後

必ず以下を報告する：

- コミットID
- 変更ファイル
- 変更内容
- push結果
- GitHub main HEAD
- Cloudへの影響
- 確認結果

## アプリの起動

```
cd C:\Users\23-3\Desktop\画像作成
py -3.14 -m streamlit run streamlit_app.py
```

構文チェック：
```
py -3.14 -c "import ast; ast.parse(open('streamlit_app.py', encoding='utf-8').read()); print('OK')"
```

依存ライブラリのインストール：
```
py -3.14 -m pip install -r requirements_streamlit.txt
```

ファイル編集後は必ず構文チェックを実行すること。Edit ツールで日本語を含むファイルを編集する際、Unicode 文字列の完全一致が取れない場合は `py -3.14 - << 'PYEOF'` 形式の Python スクリプトで直接書き換える。

## Streamlit 再起動手順（Windows）

1. 起動中のターミナルで `Ctrl + C` を押して停止する
2. 止まらない場合は別のコマンドプロンプトで以下を実行する：
   ```
   netstat -ano | findstr :8501
   ```
3. 表示された一番右の PID 番号を使って強制終了する：
   ```
   taskkill /PID PID番号 /F
   ```
4. 再起動する：
   ```
   cd C:\Users\23-3\Desktop\画像作成
   py -3.14 -m streamlit run streamlit_app.py
   ```

**注意：** Streamlit 再起動後は必ずブラウザを F5 でリロードすること。`!` コマンドは Windows の通常のコマンドプロンプトでは使用できない。

## 画像が更新されない場合の対応

既存の PNG/JPG は自動上書きされないことがある。出力フォルダの古い画像を削除してから再生成すること。

```
del C:\Users\23-3\Desktop\画像作成\機種別\*.jpg
del C:\Users\23-3\Desktop\画像作成\機種別\*.png
```

またはエクスプローラーで該当フォルダを開いて `Ctrl+A` → `Delete` で削除してから、アプリ上で再生成を実行する。

## アーキテクチャ概要

### メインアプリ（streamlit_app.py）

全機能を1ファイルに集約した Streamlit アプリ。PIL で画像を直接生成する（旧スクリプトは Playwright + dataframe_image を使用）。

**ファイル内のセクション構成（コメントの■番号に対応）：**

| セクション | 内容 |
|-----------|------|
| ①設定データ | `STORES`、`IMAGE_CONDITIONS`、`COLUMN_ALIASES`、`DEFAULT_STORE_CONFIG`、`MIN_COL_WIDTHS` |
| ②デザイン定数 | 色定数（`C_*`）、`ROW_H`、`HEADER_H`、`TITLE_H`、`IMG_FONT_SZ` など |
| ③フォント | `load_font()` — MochiyPopOne → Meiryo → MSゴシック の優先順 |
| ④データユーティリティ | `normalize_df()`、`load_name_map()`、`fmt_diff()` など |
| ⑤テーブル描画 | `draw_table_image()` — 全画像種に共通の PIL 描画エンジン |
| ⑥画像ハンドラー | `generate_全台データ画像()` など4種の手動生成関数 |
| ⑦ハンドラーマップ | `IMAGE_HANDLERS` dict |
| ⑧Streamlit ページ | `show_store_page()` / `show_image_type_page()` / `show_work_page()` / `show_auto_page()` / `main()` |

### 自動処理パイプライン（run_auto_pipeline）

Excel 1ファイルから3ステップで全画像を生成する：

- **Step 1** (`run_step1_main`) — 全台系 PNG（全台データ）＋ 全台プラス機種別 JPG
- **Step 2** (`run_step2_juggler`) — ジャグラーシリーズ優秀台 JPG（台数が少ない機種は Step3 へ overflow）
- **Step 3** (`run_step3_other`) — 非ジャグラーの高配分・その他の優秀台ピックアップ JPG

各 step 関数はデータを収集して戻り値に含め、`run_auto_pipeline` が集約して `generate_report_text()` に渡す。

### 機種別画像の生成フロー（_build_machine_img）

1. `draw_table_image()` でテーブル部分（タイトル・ピンクバーなし）を描画
2. PIL で青タイトルバー（BAR_H=62px）＋赤ライン（LINE_H=6px）を結合
3. ピンクサマリーバーを追加（`summary_stat` が None なら省略）
4. `_save_jpeg()` で 250KB に近い品質の JPEG に保存

### 画像サイズの設計方針

`draw_table_image()` は `scale=150/96≈1.5625` を掛けて旧 Playwright（DPI=150）と同寸法にする。

- `MIN_COL_WIDTHS` の値は CSS の `content幅 + padding(8px×2=16px)` の合計。`scale` 倍した値が最小列幅（ピクセル）。`0` にすると自動（テキスト幅で決定）。
- `ROW_H` / `HEADER_H` は CSS 相当値（`× scale` で実ピクセルになる）。
- `BAR_H` / `LINE_H` は `_build_machine_img` 内でのみ使われ、スケールなし（絶対ピクセル）。

## 主要な設定場所

新機種・新店舗の追加や判定条件の変更はすべてファイル先頭の設定セクションで行う：

- **店舗追加** — `STORES` と `STORE_CONFIG` の両方に追記
- **ジャグラー機種追加** — `DEFAULT_STORE_CONFIG["juggler_jobs"]`（機種名, 合算確率閾値, 差枚ボーナス）
- **個別画像を作らない機種** — `DEFAULT_STORE_CONFIG["manual_exclude"]`（1000枚以上のみ「その他」へ）
- **店舗別並びスクリプト** — `STORE_NARABI_SCRIPT`

<!-- CLAUDE-SPLIT-KEEP-END -->
## 仕様書の参照ルールと仕様目次

### 仕様書の参照ルール

- 2026-10-21 に正式仕様の本文を `docs/specs/` 配下へテーマ別に移した。各節は旧 CLAUDE.md から1文字も変えずに機械的に切り出している。
- **作業前に、対象の機能・ページ・店舗に対応する `docs/specs/` の仕様書を必ず読む。**複数にまたがる場合は該当するものをすべて読む。どれに当たるか分からないときは `docs/specs/README.md`（全節索引）で探す。
- 仕様書の `VERBATIM-BEGIN` 〜 `VERBATIM-END` の間は正式記録の原文。**書き換え・要約・統合・削除をしない。**
- 新しい正式仕様は、対象の `docs/specs/` ファイルの末尾（マーカーの外）へ追記し、下の目次と `docs/specs/README.md` も更新する。
- 分割が原文と完全一致していることは `py -3.14 tools/verify_claude_split.py` で確認できる。

### 仕様目次

| ファイル | 対象 |
|---|---|
| [`docs/specs/cloud_infra.md`](docs/specs/cloud_infra.md) | Cloud↔GitHub同期・store_settings運用・機種画像/機種名変換の同期・packages.txt・未知pageの無限rerun・Cloudデータのバックアップ／選択的な復元（管理者専用）・Cloud保存データの自動保存／自動復元 v2.1（対象5ファイル・トークン更新は認証情報だけ差し替え）・A2（HEAD 戻りの保存済みキー保護）・store_settings の店舗ごとの設定もキー単位で自動保存（12/22・`b32948f`・S00864 の後発更新）・X投稿の配置の同時保存対策と大量削除ガード中の main への丸ごと巻き戻りの自動書き戻し（12/25・`82e65b4`）・競合に同じ値が保管済みでも有効な保存値は保護する（12/28・`ada33f9`・過去の競合値は自動復元しない） |
| [`docs/specs/top_ui_tools.md`](docs/specs/top_ui_tools.md) | ページ遷移・トップ／スマホメニュー・おすすめ・本日の仕事（GITHUB_TOKEN期限切れの401と復旧手順を含む・2026-12-18 からトップでは非表示＝専用 work_today へ移行・_WP_SECTION_HIDDEN）・機能選択ボタン（上野本館／上野新館／新小岩は「📊 結果ポスト用」・新小岩の従来の⚡はボタンだけ非表示・赤坂見附／稲毛の page=auto も「📊 結果ポスト用」・12/26・モグ玄・新宿歌舞伎町の auto_slump2 は「📈 結果ポスト用」・12/26）・サイドバー・機種名変換（pisionチェックの店舗選択は固定12→五十音順→A〜Z・読み仮名は masters/name_conv_store_yomi.json） |
| [`docs/specs/input_persistence.md`](docs/specs/input_persistence.md) | auto_page_inputs.json・②個別画像の日付単位保存・⑤オススメの永続化・初期値の受け渡し・同日再取得 |
| [`docs/specs/result_extraction.md`](docs/specs/result_extraction.md) | 判定条件・旧スクリプト・②全台除外・📝記入部分のみ・🎯掲載台を選ぶ・その他／ジャグラーの再振り分け・_dedup_previews |
| [`docs/specs/narabi_retsu.md`](docs/specs/narabi_retsu.md) | 列画像・列仕掛けの表記と除外・並び記入枠・⑧列画像の補正後差枚 |
| [`docs/specs/result_images.md`](docs/specs/result_images.md) | 表画像デザイン・スランプグラフ・液晶はめ込み／停止・#FFFFCB背景・side画像・青タイトルバー・パネル対象・手入力画像のスランプ・スロバース用スランプ・スロバースX投稿用画像結合（スロバース用11店舗）・4店舗スランプ付きのX投稿用画像（追加方式・00_X投稿_001.jpg〜・その他の優秀台は1つ配置で未配置警告なし）・パラッツォ三郷中央スランプ付きの⑦その他から並び／末尾の台を除外（X投稿の寸法不一致解消）・⑦のOFF画像→その他で🔄と同じく並び／末尾の台を除外（全店舗・D1〜D4）・稲毛の結果ポスト用は⑦並び画像も⑥と同じ描画（X投稿の寸法一致）・⑦でOFFにしたジャグラー画像の台を🔄と同じ条件で戻す（D5）・⑦でOFFにした⑤オススメ登録機種の高配分は⑤画像へ戻す（D6）・新小岩スランプ付き⑤ジャグラー枠ありでは🔄でもジャグラー統合画像を作り直さない・「その他」店舗／結果ポスト用（page=auto）のX投稿用画像（確定配置から00_X投稿_001.jpg〜を⑦／⑧で出力・ZIPにも・YG用の全11店舗も対象・12/28）・X投稿の配置 layouts.json の Cloud 自動保存（素材は対象外）・モグ玄・新大久保の台番一覧は BIG／REG／AT列（12/26）・📝のタイトルは「高稼働機種」（12/29）・モグ玄・新宿歌舞伎町の台番一覧は⑥の対象台を全台掲載（横3列・1枚・高さ上限なし・12/28）・同ページの高配分のバーは「高配分」（「(優秀台)」を付けない・12/29・`01dd3f3`） |
| [`docs/specs/result_text.md`](docs/specs/result_text.md) | **全ページの並びは「機種名」＋次の行に「2021-2024番台(4台)」・成績数値なし（12/28・見出しや行頭記号は店舗ごとに維持・飛び台は「+」・WP見出しと記事コメントは対象外）**・結果テキストの記号・表記・新小岩⑤（auto_slump は12/26から simple_shinkoiwa）・上野本館／上野新館の auto_slump（12/26から simple_ueno_honkan／simple_ueno_shinkan）・赤坂見附／稲毛の page=auto（12/26から simple_akasaka／simple_inage）・モグ玄・新宿歌舞伎町の auto_slump2（12/26から🔶優秀機種・🔴高配分機種とも機種名だけ・下段の総差枚／平均差枚／勝率なし・12/29から末尾も番号だけ）・モグ玄・新大久保の page=auto（12/26から simple_mogu_shinokubo＝「・機種名」だけ・下段の集計2つなし・12/29から「🟨その他の高稼働機種」＋👆の下に🧐）・新大久保はにぃポスト・渋谷新館オススメポスター・スロバース用結果テキスト・スロバース用AI文章生成（Claude API） |
| [`docs/specs/result_post_stores.md`](docs/specs/result_post_stores.md) | 新宿歌舞伎町3系統・新小岩⑤ジャグラー・稲毛/新小岩/3店舗のslotterguild取得・slotterguild取得の診断ログ・slotterguild Cloud手動取込・gap猫撤去・マイジャグVI・ジャグラー閾値記憶・3対象の差枚をPision元値で表示（判定は従来・f973b94で安全装置廃止＝どんな差枚でも元値表示・80199a2で各台の表示だけ+19,000枚上限）・秋葉原の結果ポストは「パネル＋表・差枚列なし・ピンクバーなし・結果テキスト簡略版」（12/25・STORE_CONFIG の slump_page）・渋谷新館の結果ポスト用は「パネル＋表・差枚列なし・ピンクバーなし・固有の簡略版 simple_shibuya」（12/26・STORE_CONFIG の auto_page）・上野本館／上野新館／新小岩の auto_slump は「結果ポスト用（パネル＋表・差枚列なし・ピンクバーなし）」で結果テキストは店舗ごとに固有の簡略版（新小岩 simple_shinkoiwa・上野本館 simple_ueno_honkan・上野新館 simple_ueno_shinkan＝⑤は従来書式）・6店舗の対応完了一覧（12/26・STORE_CONFIG の slump_page）・赤坂見附／稲毛の結果ポスト用（page=auto）は「パネル＋表・差枚列なし・ピンクバーなし・固有の簡略版 simple_akasaka／simple_inage」・正式採用8店舗の対応表と既存の未解決事象3件（12/26・STORE_CONFIG の auto_page）・モグ玄・新宿歌舞伎町の auto_slump2 は「一覧表だけ・BIG／REG／AT列・スランプ画像なし」（8店舗のパネル＋表とは別仕様・12/26・STORE_CONFIG の slump2_page）・モグ玄・新大久保の page=auto は台番一覧画像が BIG／REG／AT列（12/26・STORE_CONFIG の auto_page）・⑥の「🔍 自動でプレビュー作成」ボタンは非表示（処理は残す・12/29・auto_page の auto_preview_btn）・モグ玄・新宿歌舞伎町の auto_slump2 は5,000G基準（③並びは制限なし・**②全台系と②高配分は記入した機種の全台を掲載＝平均の条件なし**（12/29・全台系 `0659203`・高配分 `6ac0f4e`）・④⑤⑥／4F／バラエティは1台ごと・④⑤は欄ごとに2モード・⑥は「台番テキスト」最優先＝空欄のときだけ「なし／5,000G以上の台」・対象台は1枚に全台掲載・12/28・slump2_page の games_min）・**同ページの⑥の自動抽出は5,000G以上＋機種別の基準（記事用と同じ基準・差枚条件なし・基準がない機種は5,000G以上をすべて掲載）**（12/29・`d9661f9`・slump2_page の machine_rule）・同ページの⑦プレビューの「🔍 自動でプレビュー作成」ボタンは非表示（処理は残す・12/29・`ac9f219`・slump2_page の auto_preview_btn） |
| [`docs/specs/rote.md`](docs/specs/rote.md) | ローテ画像・ランキング・週間／月間オススメ表・ローテ結果テキスト・渋谷新館／新宿歌舞伎町ローテ |
| [`docs/specs/article_common.md`](docs/specs/article_common.md) | 記事用の共通処理・HQ化・⑧再実行・日付切替保存（B2）・2F/3F・高配分と末尾の重複・記事コメント同期 |
| [`docs/specs/article_takadanobaba.md`](docs/specs/article_takadanobaba.md) | 高田馬場の記事用ページとWordPress下書き連携 |
| [`docs/specs/article_shibuya_page.md`](docs/specs/article_shibuya_page.md) | 渋谷新館の記事用ページ・⑤オススメ・⑥ランキング／全台データ・パネル・液晶 |
| [`docs/specs/article_shibuya_wp_comment.md`](docs/specs/article_shibuya_wp_comment.md) | 渋谷新館のWordPress下書き・本文構成・ななこ/ギルドX・投稿者・記事コメント |
| [`docs/specs/article_kabukicho.md`](docs/specs/article_kabukicho.md) | 新宿歌舞伎町の記事用ページ・画像・WordPress・記事コメント・ポスター・画像は「機種パネル＋表」（差枚数列／ピンクバー／スランプなし・全台データ.jpg は維持・12/26・STORE_CONFIG の article_page）・平均5,000G基準の画像生成／抽出と新モード・旧画像のZIP／WordPress混入防止（12/28・article_page の games_min）・**②全台系と②高配分は記入した機種の全台を掲載＝平均の条件なし、③並びは制限なし・⑤⑥は「5,000G以上の台」・⑥は「台番テキスト」最優先**（12/29・`07c9b49`・全台系は `b747030`）・**⑥の自動抽出は5,000G以上＋機種別の基準（合算確率／REG15回以上・基準がない機種は5,000G以上をすべて掲載・差枚条件なし）**（12/29・`5868f48`・article_page の machine_rule）・**記事コメント候補①②・ジャグラー画像下の文章・WordPressのH3は差枚／平均／勝率なし**（12/29・`21f939e`・article_page の no_diff_text）・「🔍 自動でプレビュー作成」ボタンは非表示（処理は残す・12/28・article_page の auto_preview_btn） |
| [`docs/specs/other_yg.md`](docs/specs/other_yg.md) | その他配下（プレサス飯田橋・BEAM新井薬師・ラ・カータ鶴ヶ島）・YG用店舗・YG一覧・YG画像デザイン・**「その他」の全店舗は「機種パネル＋表」＋簡略版の結果テキスト**（15店舗・今後の新規店舗にも自動適用・差枚数列／ピンクバー／スランプなし・プレサス飯田橋もパネル付き・過去の _side.jpg と旧仕様の画像は消さず出力に含めない・12/28・コードの _OTHER_PAGE_OPT）・YG用の画像は「機種パネル＋表」（全11店舗・パネルの条件は「その他」と同じ・全台系の王冠付き集計／差枚数列／ピンクバー／スランプなし・12/28・コードの _YG_PAGE_OPT）・**YG用の結果テキストは簡略版**（全11店舗・「その他」と同じ simple・大山オーシャンの貼り付け欄の専用文も機種名だけ・12/28・同じく _YG_PAGE_OPT）・**YG用も「🧩 X投稿用の画像（最大8枚）」の対象**（全11店舗・保存キー yg_panel／yg_panel_manual で「その他」と独立・別の入口のプレビューは混ぜない・12/28・`49dff7d`）・**YG用に「エスパス溝の口本館」を追加**（全12店舗・Pision 535・既存のYG用店舗と同じ仕様・設定の追記だけ・1/2）・「その他」の結果ポストを店舗別に「パネル＋表」で作る設定 result_format（12/25・店舗別の値は共通設定より優先）・画像から差枚列／ピンクバーを外す設定 diff_column／summary_bar（12/25・同じく店舗別の値を優先）・結果テキストを簡略版で出す設定 result_text_format と店舗別設定の反映手順（12/25・同上）・店舗選択の並び（その他／YG用／スロバース用「その他」は日本語＝五十音順→英字＝A〜Zで自動整列・読みは masters/store_list_yomi.json） |
