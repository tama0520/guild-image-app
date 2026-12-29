# 結果ポスト系：店舗別

対象：新宿歌舞伎町3系統・新小岩⑤ジャグラー・稲毛/新小岩/3店舗のslotterguild取得・gap猫撤去・マイジャグVI・ジャグラー閾値記憶

> このファイルは旧 `CLAUDE.md`（blob `fde5030`・commit `bfb9ad5`）から機械的に切り出した正式仕様の原文です。
> `VERBATIM-BEGIN` 〜 `VERBATIM-END` の間は1文字も変更しないこと（要約・統合・削除も禁止）。
> 新しい正式仕様は、このファイルの末尾（マーカーの外）へ追記してください。
> 完全一致の確認：`py -3.14 tools/verify_claude_split.py`

<!-- VERBATIM-BEGIN id=S05737 src=CLAUDE.md@fde5030 lines=5737-6025 sha256=7a0fad1b346429320ba24d3754e30eb1c8b19078aa9f0fc2be9de02e6c37eb55 -->
## 新小岩スランプ付き：⑤ジャグラー枠を正本とし通常統合画像を抑止（2026-09-02 確定・`1301431`）

**正式仕様。巻き戻し禁止。**対象は**【新小岩】スランプ付き結果ポスト用だけ**。
正式コード commit は **`1301431ef67b1982622dcfcc331c0c9b039a3a5e50`**
（`fix: 新小岩スランプ付きで⑤ジャグラー枠を正本とし統合画像を作らない`・
**`streamlit_app.py` の1ファイルのみ**・**+15 / −2**・**変更関数は `run_step2_juggler()` のみ**・
**新規関数なし**）。push済み。**HEAD = origin/main = `1301431` を正式基準とする。**

### ① 今回の問題

【新小岩】【スランプ付き結果ポスト用】では、通常 pipeline の

```
ジャグラーシリーズ優秀台.jpg
```

と、⑤オススメ機種ピックアップの

```
オススメ_その他のジャグラーシリーズの優秀台_1000枚以上.jpg
```

が**両方生成され、ジャグラー優秀台の掲載内容が重複していた。**

⑤B3の正式設定（`store_settings/新小岩.json`）:

| 項目 | 値 |
|---|---|
| タイトル | **その他のジャグラーシリーズの優秀台** |
| 対象機種 | マイジャグV ／ ネオアイム ／ ファンキー2 ／ ゴージャグ3 ／ ジャグラーガールズ ／ ミスジャグ ／ ハピジャグV ／ ウルトラミラジャグ |
| 閾値 | **+1,000枚以上** |
| ファイル名 | `オススメ_その他のジャグラーシリーズの優秀台_1000枚以上.jpg` |

**この⑤側を、新小岩スランプ付きのジャグラー優秀台画像の正本とする。**

### ② 直接原因

`run_step2_juggler()` には従来、**`sonota_exclude` と `juggler_jobs` が重なる場合に
通常ジャグラー統合画像を作らず overflow としてその他へ回す**既存分岐がある。

しかし新小岩スランプ付きでは **`rec_ban_level = True`** の既存正式仕様により、
**そのスキップ分岐から意図的に除外**されていた。その結果、

- 通常の `ジャグラーシリーズ優秀台.jpg`
- ⑤オススメのジャグラー画像

が**同時に生成**されていた。

これは **`a85d5b2` / `e3d6d9c`** で確定していた
**「新小岩⑤は補完枠／`jug_pool` との重複掲載可」**という過去仕様の結果である。
**今回 `1301431` で、この部分だけを正式に上書きした。**

### ③ 今回の正式仕様

新小岩スランプ付きで、**⑤のジャグラー枠が有効で、実際にジャグラー対象機種が存在する場合**は
**⑤オススメ側を正本**とする。

| | ファイル |
|---|---|
| **○ 生成する** | `オススメ_その他のジャグラーシリーズの優秀台_1000枚以上.jpg` |
| **× 生成しない** | `ジャグラーシリーズ優秀台.jpg` |

### ④ 条件付き停止（無条件停止へ変えない）

**重要：「新小岩スランプ付きだから常に通常ジャグラー画像を止める」という仕様ではない。**

既存の

```
sonota_exclude & _juggler_names
```

**が成立する場合だけ止める。**

したがって

- **⑤自体がOFF**
- **⑤ジャグラー対象が存在しない**

場合は、**`ジャグラーシリーズ優秀台.jpg` を従来どおり生成する。**
**⑤画像も通常画像も両方消える完全消失状態を防ぐ。**
**この条件付き停止を無条件停止へ変えないこと。**

### ⑤ `rec_ban_level` の正式な役割

今回の分岐では既存 **`rec_ban_level`** を利用する。

```
rec_ban_level=True（＝新小岩スランプ付き）
  かつ
sonota_exclude & _juggler_names が成立
  → 通常ジャグラー統合画像を抑止
```

**新しい `store == "新小岩"` 等の別ハードコードを追加していない。**
**今後も同じ意味を重複ハードコードしないこと。**

### ⑥ その他への overflow は禁止

今回の新小岩スランプ付きは**秋葉原例外とは意味が違う**。
新小岩では**⑤オススメ側に正式な掲載先がある**ため、通常ジャグラー統合画像を作らない場合でも
**ジャグラー台を「その他の優秀台」へ overflow しない。**

| 項目 | 正式な扱い |
|---|---|
| 通常ジャグラー統合画像 | **作らない** |
| `overflow_df` | **None** |
| `overflow_diff` | **None** |
| ⑤オススメ画像 | **正式な掲載先** |

### ⑦ `run_step2_juggler()` の正式分岐

`1301431` で追加した正式な考え方：

```python
_juggler_names = {m for m, _, _ in juggler_jobs}

if rec_ban_level and (sonota_exclude & _juggler_names):
    通常ジャグラー統合画像を生成しない
    overflow もしない
    jug_bans_all は維持
    jug_excellent_list 等の既存戻り値は維持
```

戻り値の意味と順序：

```
generated / overflow_df / overflow_diff / high_ratio_list /
jug_excellent_list / jug_pool_df / jug_bans_all
```

**今回のために戻り値の順序や意味を変えてはいけない。**

### ⑧ `jug_bans_all` は維持

通常ジャグラー統合画像を作らなくても **`jug_bans_all` は従来どおり保持する。**
⑦UIや既存の除外・チェック処理がこの値を参照するため。
**画像を作らないことを理由に `jug_bans_all` まで空にしないこと。**

### ⑨ ★+1,000枚未満のジャグラー優秀台は掲載先がなくなって構わない

従来の `ジャグラーシリーズ優秀台.jpg` では、**+1,000枚未満でも既存のジャグラー優秀台判定を
満たす台が掲載される場合があった**。一方 ⑤B3は **+1,000枚以上**が正式な抽出条件である。

今回、新小岩スランプ付きでは⑤B3を正本にしたため、

> **「+1,000枚未満だが従来のジャグラー統合画像では掲載対象だった台」は掲載先がなくなって構わない。**

**これは正式仕様。**以下の救済は**すべて禁止**：

- その他の優秀台へ回す
- 別ジャグラー画像を作る
- ⑤B3の閾値を下げる
- 通常ジャグラー統合画像を部分的に残す
- 結果テキストだけへ強制追加する

### ⑩ ⑤B3の仕様は変更しない

今回の修正は**通常ジャグラー画像を止めるだけ**。⑤B3については

**対象機種 ／ タイトル ／ +1,000枚以上 ／ 掲載台番 ／ 画像デザイン ／ ファイル名 ／ 生成条件**

を変更していない。**`generate_recommended_block_image()` および⑤オススメ関連処理は無変更。**
**今後もこの修正を理由に⑤B3側を変更しないこと。**

### ⑪ その他の優秀台への逆流禁止

`run_step3_other()` は**ジャグラー機種を通常候補から除外する既存仕様**である。
今回、**唯一の流入経路だった Step2 の overflow を発生させない**ことで、
新小岩スランプ付きのジャグラー台が「その他の優秀台」へ**逆流しない**。

```
⑤へ掲載 → その他へは戻さない
```

**「通常ジャグラー画像が無いからその他へ戻す」という変更は禁止。**

### ⑫ 秋葉原 `jug_no_merge_image` とは別仕様（一本化禁止）

既存 **`jug_no_merge_image`** および **`_jug_sonota_exc_series()`** は今回**無変更**。

| 店舗 | 意味 |
|---|---|
| **秋葉原スランプ付き** | 通常ジャグラー統合画像を作らない → **台を消失させないためその他へ overflow** |
| **新小岩スランプ付き** | ⑤に正式なジャグラー掲載先がある → 通常ジャグラー統合画像を作らない → **その他へ overflow しない** |

**意味が正反対である。この2仕様を一本化しないこと。秋葉原例外 `b600ad3` を維持する。**

### ⑬ 結果テキスト

今回 **`generate_report_text()` は変更していない。**

新小岩⑤B3対象機種は既存処理で **`jug_excellent_list` から除外**されており、
⑤側の **`generate_recommended_result_text()`** が結果テキストを担当する。
したがって**通常ジャグラー画像を止めても結果テキストの追加修正は不要**。
**この修正を理由に `generate_report_text()` の構造を変更しないこと。**

### ⑭ 📝記入部分のみモード

📝記入部分のみモードは pipeline を通らず **`_manual_juggler_auto_extract()`** 等の別経路を使う。
今回の `1301431` は **`run_step2_juggler()` だけの変更**なので、
**`0f0697f` / `b600ad3` の📝3カテゴリ分離仕様には影響しない。**
**今回の仕様を📝へ推測コピーしないこと。**

### ⑮ 記事用

記事用についても今回の目的で専用コードは変更していない。
記事用へ同じ仕様を適用したい場合は

1. 現在経路の調査
2. 影響範囲報告
3. 最小修正案
4. ユーザー承認
5. 実装

の順にする。**今回対応済みと誤認しないこと。**

### ⑯ 他店舗・新小岩通常ページ

**`rec_ban_level=False` の経路は修正前と同じ挙動を維持**している。したがって

- 他店舗
- 新小岩 `with_slump=False`
- 既存の通常結果ポスト用

は**今回の変更対象外**。既存の
**「⑤にジャグラーあり → 通常統合画像を作らず overflow」**という従来挙動を変更しない。

### ⑰ 実データ確認（新小岩 2026/9/1・464台・pipeline直呼び）

| | 修正前 | 修正後 |
|---|---|---|
| `ジャグラーシリーズ優秀台.jpg` | **あり** | **なし** |
| `jug_pool_df` | **13台** | **None / 0台** |
| `excellent_list`（その他） | **30件** | **30件・完全一致** |
| ジャグラー逆流 | — | **なし** |
| `jug_bans_all` / `high_ratio_list` / `zen_dai_list` | — | **一致** |

**差分ファイルは `ジャグラーシリーズ優秀台.jpg` の1件だけ。**

なお実測手法について：HEAD版のコピーを別ディレクトリへ置くと
**`BASE_DIR = os.path.dirname(os.path.abspath(__file__))`** がずれて
`機種名変換.xlsx` / `store_settings` を読めず、機種名変換の結果まで変わってしまう。
**HEAD版との実データ比較は必ず同一ディレクトリに置いて行うこと。**

### ⑱ ⑤OFF時の非回帰（必須）

**⑤OFF、または⑤にジャグラー対象が無いケースでは、修正前後の `run_step2_juggler()` の
戻り値が完全一致する。**＝通常の `ジャグラーシリーズ優秀台.jpg` が従来どおり生成される。
**この非回帰は必須。将来の修正でも必ず確認すること。**

### ⑲ 保護対象（今回バイト一致／無変更）

`jug_no_merge_image` 関連 ／ `_jug_sonota_exc_series()` ／ `run_step3_other()` ／
`generate_report_text()` ／ `generate_recommended_block_image()` ／
`generate_recommended_result_text()` ／ `_manual_juggler_auto_extract()` ／
⑤オススメ生成処理 ／ `wp_client.py`。**新規関数なし。**

### ⑳ 正式commit

```
1301431ef67b1982622dcfcc331c0c9b039a3a5e50
fix: 新小岩スランプ付きで⑤ジャグラー枠を正本とし統合画像を作らない

変更ファイル: streamlit_app.py のみ
変更量:       +15 / −2
変更関数:     run_step2_juggler() のみ
新規関数:     なし
```

### ㉑ 今後の禁止事項

1. **新小岩スランプ付きで⑤ジャグラー枠が有効なのに通常ジャグラー統合画像を復活させない**
2. **新小岩スランプ付きで通常ジャグラー画像停止時にその他へ overflow させない**
3. **+1,000枚未満台を救済しない**
4. **⑤B3の +1,000枚以上を今回の理由で変更しない**
5. **⑤B3の対象機種・タイトル・ファイル名を変更しない**
6. **⑤OFFでも通常ジャグラー画像を止める無条件仕様へ変えない**
7. **`rec_ban_level` と同義の新店舗ハードコードを増やさない**
8. **`jug_bans_all` を空にしない**
9. **秋葉原 `jug_no_merge_image` と一本化しない**
10. **`_jug_sonota_exc_series()` を今回の理由で変更しない**
11. **`run_step3_other()` を今回の理由で変更しない**
12. **`generate_report_text()` を今回の理由で変更しない**
13. **📝へ推測コピーしない**
14. **記事用へ推測コピーしない**
15. **他店舗の既存 overflow 仕様を変更しない**
16. **今回無関係なリファクタ・未使用コード整理をしない**

<!-- VERBATIM-END id=S05737 -->

<!-- VERBATIM-BEGIN id=S14387 src=CLAUDE.md@fde5030 lines=14387-14681 sha256=338db5a4e3211f9b1ece3e79d8ccebcfe2dc6eb96d238bde93fd3a9d5f4ccd76 -->
## 【正式仕様】新宿歌舞伎町・3系統分離（2026-09-10・`0e79a80` / `394f309`）

**正式仕様。巻き戻し禁止。**対象は**【新宿歌舞伎町】のトップ画面と結果系ページだけ**。
2026-09-10 に **Cloud 実機でユーザーが確認し「問題なかったです」と最終承認**した。

**本節が新宿歌舞伎町の結果系に関する最新の正式仕様であり、該当する旧記述を上書きする。**
既存の記録（表画像新デザイン・スランプグラフ新デザイン・かぶぱ関連・ローテ関連）は
**削除・圧縮・書き換えしない**。矛盾する箇所は本節を優先する。

### ① トップ画面は3系統

新宿歌舞伎町の結果系機能は**3つの別系統**として扱う。

| # | ボタン | page | 中身 |
|---|---|---|---|
| **①** | **📊 かぶぱポストの結果** | **`auto_slump`** | 従来の新宿歌舞伎町専用システム |
| **②** | **📈 スランプ付き結果** | **`auto_slump2`** | 上野新館型をベースにした新設システム |
| **③** | **📋 ローテ用** | **`rote`** | 従来のローテシステム（完全不変） |

**★「かぶぱポストの結果」と「スランプ付き結果」は同じ機能ではない。**
配置は上段2カラム（①②）＋下段全幅（③）。
button key は **`auto_slump_btn` / `auto_slump2_btn` / `rote_mode_btn`**（①③は既存キー据え置き）。
**「⚡ 結果ポスト用」(auto) は従来どおり非表示。**

### ② page 設計

- **`page` を正式な識別子として使う。sticky flag 方式は禁止。**
- `_navigate()` の **store 保持ページのタプルへ `"auto_slump2"` を追加済み**
  （URL に `store` が乗り、F5・ブラウザ戻る/進むで復元される）。
- **`_sync_from_query_params()` は無変更**（既存の仕組みをそのまま利用）。
- `main()` のルーティングとパンくずへ `auto_slump2` を追加。
- **`show_auto_page(with_slump=True)` を①②で共用する。ページ関数を複製しない。**

### ③ ①かぶぱポストの結果（`auto_slump`）

**7c700fe 以前の新宿歌舞伎町専用仕様。**

| 項目 | 値 |
|---|---|
| ②全台枠数 | **3枠** |
| ②優秀台枠数 | **6枠** |
| ②の左右配置 | **優秀台＝左 / 全台＝右** |
| `kojin_y_*` | **毎回空欄**（保存値・永続値を無視） |
| 個別機種の優秀台ピックアップ | **非表示** |
| その他の優秀台ピックアップ | **非表示** |
| 通常末尾モード | **3択**（全台／優秀台(ピンクバー付き)／優秀台(ピンクバーなし)） |
| ジャグラー末尾モード | **3択** |
| ⑤オススメ機種ピックアップ | **非表示** |
| ⑥結果テキスト素材メモ | **非表示** |
| バラエティ | **あり** |
| 🎯掲載台を選ぶ | **あり** |
| 🔍プレビュー生成 | **なし** |
| 📝記入部分のみプレビュー | **あり** |
| 🔄その他を更新 | **なし** |
| パネル / `_bar_crop_h()` / 液晶 / 階別バリアント | **あり** |
| 結果テキスト | **`_build_kabupa_result_text()`** |
| スマホUI制御 | **維持** |
| ⑧実行 / ZIP | あり |
| スランプカード | **正式新デザイン（白＋淡紫＋猫・388×472）** |

### ④ ②スランプ付き結果（`auto_slump2`・新設）

**上野新館型をベースにした新宿歌舞伎町版。**

| 項目 | 値 |
|---|---|
| ②全台枠数 | **12枠** |
| ②優秀台枠数 | **12枠 →「▼ ページを広げる」で最大48枠** |
| ②個別入力の保存 | **日付（Excel）単位**（未保存日は空欄／同日は復元／別日混入なし） |
| 個別機種の優秀台ピックアップ | **あり** |
| その他の優秀台ピックアップ | **あり（上野新館同様の①②分割）** |
| ⑤オススメ機種ピックアップ | **あり** |
| ⑥結果テキスト素材メモ | **あり** |
| 通常末尾モード | **5択** |
| ジャグラー末尾モード | **5択** |
| 🔍プレビュー生成 | **あり** |
| 📝記入部分のみプレビュー | **あり** |
| 🔄その他を更新 | **あり** |
| バラエティ | **なし** |
| かぶぱ専用「🎯掲載台を選ぶ」 | **なし** |
| パネル / `_bar_crop_h()` / 液晶 / 階別バリアント | **あり** |
| 結果テキスト | **`generate_report_text()`** |
| 縦版 / 16台以上の横版 `_side.jpg` / ZIP | **あり** |
| スランプカード | **正式新デザイン（白＋淡紫＋猫・388×472）** |

### ⑤ ③ローテ用（`rote`）は完全不変

**★10日区切り（1〜10 / 11〜20 / 21〜月末）と「○日目結果」は
`_generate_rote_result_text()` / `show_rote_page()` の *ローテ専用仕様* である。**

**`auto_slump` / `auto_slump2` の仕様ではない。**
過去のスランプデザイン正式記録などに、新宿歌舞伎町の「10日区切り」「○日目結果」を
**auto_slump 側の店舗固有仕様のように読める記述があるが、本節で訂正する**
（過去の文章自体は削除しない）。今回 rote は1文字も変更していない。

### ⑥ かぶぱ判定 `_is_kabupa_page()`

```python
def _is_kabupa_page() -> bool:
    return (st.session_state.get("selected_store") == _KABUPA_STORE
            and st.session_state.get("page") == "auto_slump")
```

**`store == "新宿歌舞伎町"` だけで①固有UIを判定してはならない。**
①と②は store が同じなので、**必ず page を含めた AND で判定する**。
保存フラグを持たず毎回導出するので、URL・F5・戻る/進むと常に一致する
（`_slump_theme_new()` と同じ流儀）。②`auto_slump2` では False になり、
上野新館型の共通経路へ落ちる。他店舗では常に False。

### ⑦ 保存名前空間 `_kojin_ns()`

①と②の②個別入力を**物理的に分離**する。

```python
_KABUPA_STORE     = "新宿歌舞伎町"
_KABUPA_SLUMP2_NS = "新宿歌舞伎町(スランプ)"

def _kojin_ns(store: str) -> str:
    if store == _KABUPA_STORE and st.session_state.get("page") == "auto_slump2":
        return _KABUPA_SLUMP2_NS
    return store
```

| | 保存キー例 |
|---|---|
| ① | `kojin_y_0_新宿歌舞伎町` |
| ② | `kojin_y_0_新宿歌舞伎町(スランプ)` |

適用は **`_auto_input_keys` / `_persistent_keys` / `_kojin_keys` / `_kojin_scope_key` の
先頭1行**と、`_merge_auto_entry` / `_restore_auto_inputs` の集合判定だけ。

**★論理名前空間は入力値の保存のためだけに使う。**
**Pision取得・`store_config`・画像生成・店舗表示・出力ファイル名・パネル・液晶へは渡さない。**
**実店舗名は常に「新宿歌舞伎町」。**

### ⑧ ①の後方互換

①かぶぱの `auto_page_inputs.json` の保存キーは**従来の `_新宿歌舞伎町` suffix のまま**。
既存①データはそのまま①で読める。②は新しい名前空間を使うため、
**①の既存保存データを②へ流用しない**（②は空から始まる）。

なお `_restore_auto_inputs()` は保存エントリの**全キー**を session_state へ入れる既存仕様のため、
①でも②の名前空間キーが session_state に載る。ただし①のUIは `_新宿歌舞伎町` キーしか読まず、
`_merge_auto_entry()` も `_auto_input_keys(store)` のキーしか書かないので、
**表示にも保存にも混ざらない。**

### ⑨ ②の日付単位保存

**②`auto_slump2` だけ**が②の日付（Excel）単位保存の対象
（`_KOJIN_DATE_SCOPED_STORES` へ `_KABUPA_SLUMP2_NS` を入れる。**`"新宿歌舞伎町"` は入れない**）。
既存の scope guard（`_kojin_scope_excel_{ns}`）と②60キー完全性チェックをそのまま利用する。

- 未保存日 → **②空欄**
- 同日 → **復元**（hidden枠＝13枠目以降を含む）
- 別日 → **値混入なし**
- 日付切替直後の rerun（scope 不一致）→ **旧日付値を新日付へ保存しない**
- ②60キーが不完全（widget GC）→ **部分保存しない**

**①`auto_slump` は日付単位保存の対象ではなく、従来どおり `kojin_y_*` を毎回空欄にする。**

### ⑩ 共有キーは変更しない

`kojin_enabled` / `suebangai_enabled` / `suebangai_mode` / `jug_sue_*` /
`variety_enabled` / `variety_mode` / `narabi_*` / `retsu_*` などの
**店舗suffixを持たない既存共有キーの構造は変更していない**（①②で共有されたまま）。
**①②の分離のために全店舗の保存キー体系を変更してはならない。**
今回物理分離したのは②個別入力の名前空間だけである。

### ⑪〜⑬ パネル・液晶・階別バリアント

①②とも store は「新宿歌舞伎町」なので、**既存の store 判定をそのまま使う**。

- パネル：**`_PANEL_STORES`**（①②ともあり）／**`_bar_crop_h()` も既存仕様を維持**
- 液晶：**`_GAP_FILL_STORES`**（①②ともあり）／**`_gap_sel_key(store, bans, machine)`**
  の掲載台番集合単位の選択保持・縦横共有・空き2コマ以上判定も既存どおり
- 階別バリアント：**`_FLOOR_SPLIT_MACHINES`**（①②とも使用可）

**今回の3系統分離のために、これらの関数本体は1つも変更していない。**

### ⑭ スランプカード

①`auto_slump`・②`auto_slump2` とも、2026-09-10 正式採用済みの
**白＋淡紫＋猫の新スランプカード（388×472）** を使う。

```python
_SLUMP_THEME_PAGES = frozenset({"auto_slump", "auto_slump2"})
```

**`_SLUMP_THEME_STORES` の既存6店舗集合は変更しない。**
**★①かぶぱは今回の分離より前から正式新デザインの対象である。旧黒背景へ戻さない。**

### ⑮ 表画像テーマ

```python
_TABLE_THEME_PAGES = frozenset({"auto", "auto_slump", "auto_slump2", "work"})
```

②でも正式採用済みの新しい表デザインを使う。
**記事用(`auto_article`)などの既存除外仕様は維持する。**

### ⑯ 結果テキストは3系統で別物

| 系統 | 関数 |
|---|---|
| ① かぶぱポストの結果 | **`_build_kabupa_result_text()`** |
| ② スランプ付き結果 | **`generate_report_text()`** |
| ③ ローテ用 | **`_generate_rote_result_text()`** |

**3つの用途を混同しない。特に「10日区切り」「○日目結果」は③ローテだけ。**

### ⑰ ①かぶぱ専用（②へ適用しない）

バラエティ ／ 🎯掲載台を選ぶ ／ かぶぱ専用結果テキスト ／ ②全台3枠・優秀台6枠 ／
末尾3択 ／ 🔍プレビュー生成なし ／ ⑤⑥非表示

### ⑱ ②上野新館型（①へ適用しない）

②全台12枠・優秀台48枠 ／ 日付単位保存 ／ 個別機種の優秀台ピックアップ ／
その他の優秀台ピックアップ（①②分割）／ ⑤ ／ ⑥ ／ 末尾5択 ／
🔍 ／ 📝 ／ 🔄 ／ `generate_report_text()`

### ⑲ ボタン色（Cloud確認後に追加した正式UI仕様）

| ボタン | 通常背景 | 通常ボーダー | 文字 | hover背景 | hoverボーダー |
|---|---|---|---|---|---|
| **① 📊 かぶぱポストの結果** | **`#7000E0`** | **`#5A00B8`** | **白** | **`#5A00B8`** | **`#5A00B8`** |
| ② 📈 スランプ付き結果 | `#00ACC1`（既存） | `#00838F` | 白 | `#00838F` | `#00838F` |
| ③ 📋 ローテ用 | `#1976D2`（既存） | `#1565C0` | 白 | `#1565C0` | `#1565C0` |

**この色分けは新宿歌舞伎町トップ専用**（CSSは `elif store == "新宿歌舞伎町":` の内側で
のみ描画される）。**他店舗へ波及させない。共通CSS全体の紫化も禁止。**

### ⑳ 実装 commit 履歴

| commit | 内容 |
|---|---|
| `7c700fee6e522d82563577ceacc60e12e0d0c794` | 上野新館型機能の横展開。**ただし既存かぶぱ `auto_slump` 自体へ適用してしまい、ユーザー意図と異なる状態だった。最終仕様ではない（途中経過）** |
| **`0e79a80354286cbf921bf7b7df7cac95304e4c72`** | **正式な3系統分離。**①`auto_slump`／②`auto_slump2`／③`rote` を分離し、①の従来かぶぱ仕様を復元、②を上野新館型として新設、保存名前空間を分離 |
| **`394f309570b3e39fae8972d11cb65e5a4181e234`** | **①「📊 かぶぱポストの結果」ボタンのみ紫へ変更** |

**ユーザー Cloud 実機確認：2026-09-10「問題なかったです」。**
したがって **`0e79a80` + `394f309` の状態を正式採用**する。
**`7c700fe` へ戻してはならない。**

### ㉑ テスト・回帰記録

**3系統分離（`0e79a80`）：PASS 247 / FAIL 0**

途中で**実装不具合を1件検出**した。
`_restore_auto_inputs()` の scope 記録が名前空間を通っておらず（`store` のまま判定していた）、
**②の日付単位保存が効かなかった**。`_kojin_ns(store)` を通すよう修正して PASS。
その他の途中 FAIL はテスト期待値側の問題で、実コードの不具合ではないことを確認済み。

**ボタン紫化（`394f309`）：PASS 11 / FAIL 0**

**回帰（すべて確認済み）**

- `rote` 不変 ／ `auto_article` 不変（AST バイト一致）
- `_build_kabupa_result_text()` 本体不変
- パネル関数本体不変（`_apply_panel_to_table_img` / `_build_panel_row` /
  `_insert_panel_into_machine_img` / `_bar_crop_h`）
- 液晶関数本体不変（`_gap_sel_key` / `_gap_fillable` / `_resolve_gap_screen` /
  `_on_gap_screen_change`）
- 階別バリアント（`_FLOOR_SPLIT_MACHINES`）不変
- 既存スランプ関連関数不変（`draw_slump_graph` / `find_slump_template` /
  `_slump_theme_new` / `_slump_template_image` / `_slump_neko_alpha`）
- **上野新館・上野本館・新小岩・稲毛・秋葉原の既存 `auto_slump` は非回帰**
  （ゲート値・カードとも変更前と一致）
- **①のスランプカードは分離前と pixel-identical**

### ㉒ 今後の禁止事項

1. **①`auto_slump` と②`auto_slump2` を同じものとして扱わない**
2. **`store == "新宿歌舞伎町"` だけで①固有UIを判定しない**（`_is_kabupa_page()` を使う）
3. **sticky flag 方式へ戻さない**（page を正式な識別子として使う）
4. **`_navigate` の store 保持タプルから `auto_slump2` を外さない**
5. **`show_auto_page` を①②で複製しない**
6. **①へ②の機能（12/48枠・日付保存・⑤⑥・末尾5択・🔍・🔄・その他優秀台）を適用しない**
7. **②へ①の機能（3/6枠・毎回空欄・末尾3択・バラエティ・🎯・かぶぱ結果テキスト）を適用しない**
8. **論理名前空間を Pision・store_config・画像生成・ファイル名・パネル・液晶へ渡さない**
9. **①の既存 `_新宿歌舞伎町` 保存キーを変更しない**（後方互換）
10. **`_KOJIN_DATE_SCOPED_STORES` へ `"新宿歌舞伎町"` を入れない**（②の名前空間だけ）
11. **scope guard・②60キー完全性チェックを外さない／部分保存を許さない**
12. **共有キー（`kojin_enabled` / `suebangai_mode` 等）を①②分離のために作り替えない**
13. **パネル・液晶・階別バリアントの関数本体を変更しない**
14. **`_SLUMP_THEME_PAGES` / `_TABLE_THEME_PAGES` から `auto_slump2` を外さない／
    `_SLUMP_THEME_STORES` の6店舗集合を変更しない**
15. **①のスランプカードを旧黒背景へ戻さない**
16. **「10日区切り」「○日目結果」を `auto_slump` / `auto_slump2` の仕様として扱わない**（③rote 専用）
17. **結果テキスト3系統（`_build_kabupa_result_text` / `generate_report_text` /
    `_generate_rote_result_text`）を混同しない**
18. **①のボタン色 `#7000E0` / hover `#5A00B8` を他店舗・他ボタンへ波及させない**
19. **`7c700fe` の状態へ戻さない**
20. **無関係なリファクタ・未使用コード整理をしない**

<!-- VERBATIM-END id=S14387 -->

<!-- VERBATIM-BEGIN id=S18625 src=CLAUDE.md@fde5030 lines=18625-18903 sha256=934e7dcf0e9b337563396b9276dbd2b82bf6e60273bfafea44d3cf689ccd15da -->
## 【正式仕様】稲毛 スランプ付き結果ポスト：Pision / slotterguild 2系統データ取得（2026-09-15・`a51e362`）

**正式仕様。巻き戻し禁止。**対象は**【稲毛】スランプ付き結果ポスト用ページの
「📈 日付からデータを自動取得」の確定データモードだけ**。
正式実装 commit は **`a51e3628f147ccfccfba9f0ce387cfe7c2b9363f`**
（`feat: 稲毛にslotterguildデータ取得を追加`・**`streamlit_app.py` の1ファイルのみ**・**+180 / −1**・8ハンク）。
**ローカル実機確認 → push → ユーザーによる Cloud 実機確認まで完了し「問題なし」と承認済み。**

既存の CLAUDE.md 各節は**削除・圧縮・統合・並べ替え・書き換えしない**。
本節は**2026-09-15 の正式仕様として追加**するものである。

### ① 対象と目的

| 項目 | 値 |
|---|---|
| 店舗 | **稲毛のみ** |
| ページ | **スランプ付き結果ポスト用**（`show_auto_page(with_slump=True)`） |
| 対象モード | **確定データのみ** |
| 目的 | **「取得元を選べるようにする」こと** |

**★「Pision 完全非依存化」ではない。**下記⑫のとおりスランプ合成側には Pision 前提の既存ゲートが
残っており、それは今回**意図的に変更していない**。Pision 完全非依存化は**別案件**である。

### ② UI 正式仕様

```
### 📈 日付からデータを自動取得（稲毛）
データ種別: (●) 確定データ  ( ) 速報データ（当日・営業中）   ← 既存のまま
日付を選択: [2026/09/14]                                    ← 既存widget 1つを共用
┌──────────────────────┬──────────────────────┐
│ 🔄 Pisionから取得    │ 🌐 サイトから取得    │   ← 確定データ時のみ横2列
└──────────────────────┴──────────────────────┘
✅ 2026-09-14 の確定データ（196台）を取得し、①にセットしました。／ 取得元: slotterguild.com
```

- **日付widgetは既存の1つだけ。左右それぞれに日付widgetを作らない。**
- 左の Pision ボタンは **既存 key `auto_tb_refetch_{store}` を維持**する（新keyへ変えない）。
- 右は新 key **`auto_tb_sg_{store}`**。
- 分岐は **`elif store in _SG_FETCH_STORES and _sg_hall_id(store) is not None:`** の1箇所のみ。

### ③ 速報モードは変更しない

**slotterguild.com は確定データのみ。速報モードへは一切手を入れない。**

- 速報時は従来どおり **`⚡ 速報を取得` / `📂 既存のデータを取得`**（`elif _tb_is_rt and _tb_rt_ok:` 経路）
- 収集中は従来どおり **`⏳ 収集中...` / `🔍 今すぐ確認`**
- 手動確認・自動ポーリング（30秒）・既存データ取得の3処理ブロックも不変

正式確認時に、**速報ボタンブロックと収集中ボタンブロックが修正前と
バイト完全一致（586B一致）**であることを機械確認済み。

### ④ 稲毛限定ゲート（他店舗へ横展開しない）

```python
_SG_BASE_URL = "https://slotterguild.com/hall_data_db/halldata"
_SG_FETCH_STORES: "frozenset[str]" = frozenset({"稲毛"})
_SG_HALL_IDS: "dict[str, int]" = {"稲毛": 566}
_SG_TIMEOUT = 20
```

**非対象12店舗には「🌐 サイトから取得」を出さない。**従来どおり
`_tb_refetch = st.button("🔄 取得", key=f"auto_tb_refetch_{store}")` の単一ボタンのまま。

### ⑤ ★hall_id は Pision と別体系（混同禁止）

| 系統 | 稲毛の hall_id |
|---|---|
| **slotterguild** | **566** |
| **Pision** | **4031** |

**この2つを混同しない。**slotterguild 側は `_SG_HALL_IDS` の固定値、
Pision 側は従来どおり `fetch_pision_halls()` の結果から
「store名 と エスパス を両方含むホール」を検索して解決する（ハードコードしない）。

### ⑥ 取得元エンドポイント（GET のみ・認証不要）

| 用途 | エンドポイント |
|---|---|
| **表データ** | `halldata_api.php?download_dedama_s_excel&hall_id=566&date_at=YYYY-MM-DD&name_col=name_1` |
| **スランプpoints** | `hall_all.php?hall_id=566&date_at=YYYY-MM-DD` |

**`new.php` からは台データを取らない**（新着一覧ページであり台別データを含まない）。
**書き込み系API（`set_schedule_onetime` 等）は使わない。GET のみ。**

### ⑦ 表データは既存共通パイプラインへ無加工で流す

slotterguild の xlsx 列は

```
台番 / 機種名（データサイト表記） / 機種名（name_1） / 差枚 / BB / RB / ART / G数
```

で、**既存 `COLUMN_ALIASES` がすべて解決できる**（`機種名（データサイト表記）` / `ART` / `G数`
はいずれも既存 alias に含まれる）。実測で **`normalize_df()` の missing は `[]`**。

- **専用 normalize 層を新設しない。**
- **`COLUMN_ALIASES` / `normalize_df()` / `apply_name_conversion()` / `_read_uploaded_df()` を変更しない。**
- **★CSV経路は使わない。** slotterguild の CSV は **UTF-8 BOM** だが既存
  `_read_csv_raw()` は **`encoding="cp932"` 固定**のため `UnicodeDecodeError` になる。
  **xlsx を使えば既存コード変更が不要**なので xlsx を正式とする。

### ⑧ 既存 session_state へ流す（新しい保存システムを作らない）

取得成功時は **Pision 確定取得と同じ既存キー**へ入れる。

```python
st.session_state[_tb_bytes_key]         # = _auto_tb_file_bytes_fix_{store}
st.session_state[_tb_name_key]          # = "{YYYYMMDD}_{store}_20S.xlsx" 例: 20260914_稲毛_20S.xlsx
st.session_state[_tb_count_key]
st.session_state[_tb_fetched_key]
st.session_state[_tb_rt_items_key]      # = _auto_tb_rt_items_{store}
st.session_state[_tb_rt_items_date_key] # = _auto_tb_rt_items_date_{store}
st.session_state[_tb_src_key]           # = _auto_tb_src_{store}（取得元表示・JSON保存しない）
```

その後 `st.rerun()` し、**既存の `_tb_uploaded` → 手動アップロードと同じ入口**へ乗る。
以降の **全台系 / 高配分 / 並び / ジャグラー優秀台 / その他優秀台 / 結果テキスト / 画像生成**は
すべて既存経路を共通利用する。

### ⑨ スランプ points は既存キャッシュへ注入（専用実装を作らない）

`hall_all.php` の各行に埋まっている

```html
<tr data-dai="355" data-coin="6500" data-machine="...">
  ... <script>drawMiniGraph('mg-355',[{"x":0,"y":0},...,{"x":3543,"y":6500}],3556);</script>
```

を解析し、**Pision の details と同形**の items を作る。

```
{unitId, displayName, modelName, points, diff, games, bb, rb, art}
points = [{"x": int, "y": int}, ...]
```

- **`_slump_apply_names(items)` を再利用**する（機種名変換の適用）。
- `displayName` には **xlsx の「機種名（データサイト表記）」を台番で突き合わせて上書き**する。
  `hall_all` の `data-machine` は name_1 表記で未登録が出るため。これにより
  **`_convertedName` が Pision と完全一致**する。
- **⑦プレビュー・⑧本番は既存の cache-first 経路をそのまま使う**
  （`_auto_tb_rt_items_{store}` を見る3箇所）。
  **slotterguild 専用のスランプ生成処理を別実装しない。**

### ⑩ 取得元表示

| session_state | 値 |
|---|---|
| **`_auto_tb_src_{store}`** | **`"Pision"` または `"slotterguild.com"`** |

**JSON へは保存しない**（session_state のみ）。成功メッセージ末尾に `／ 取得元: {値}` を表示する。
Pision 側は確定取得と速報取得（`_save_rt_items_to_session`）の**2箇所**で `"Pision"` を設定する。

### ⑪ エラー処理正式仕様（例外を握り潰さない）

`_sg_get()` が次をすべて **`_SGError`（ユーザー向け文面）** にして送出する。

| 事象 | 表示 |
|---|---|
| **HTTP 403** | `❌ slotterguild.com へのアクセスが拒否されました（HTTP 403）。` |
| HTTP 404 | `❌ slotterguild.com にページが見つかりません（HTTP 404）。` |
| HTTP 5xx | `❌ slotterguild.com がエラーを返しました（HTTP {code}）。` |
| その他非200 | `❌ slotterguild.com が予期しない応答を返しました（HTTP {code}）。` |
| **timeout** | `❌ サイトへの接続がタイムアウトしました（20秒）。時間をおいて再試行するか、Pisionから取得してください。` |
| 接続失敗 | `❌ サイトへの接続に失敗しました: {e}` |
| Content-Type不正 | `❌ サイトが想定外の形式を返しました（Content-Type: {ct}）。` |
| 非xlsx（PKシグネチャ無し） | `❌ サイトから正しい Excel ファイルを取得できませんでした。` |
| HTML構造変化 | `❌ サイトのページ構造が変わった可能性があります（台データが見つかりません）。` |
| **0台** | `❌ サイトに {日付} のデータがありません（未収集 / 店休日の可能性があります）。` |

**`requests.get` には必ず有限 timeout（`_SG_TIMEOUT = 20`）を指定する。**
**失敗時に既存の Pision データ・手動アップロードデータ・既存 session_state を上書きしない。**

### ⑫ ★半端更新禁止（最重要）

slotterguild 取得は **2リクエスト（xlsx と hall_all）**になるため、
**次の全検証を通過したときだけ** session_state を更新する。

```
1. xlsx 取得
2. xlsx 行数 > 0
3. items 取得
4. items 件数 > 0
5. xlsx の台番集合 == items の unitId 集合
   ↓ すべて成功
   _sg_ok = True → ここで初めて7キーを更新 → st.rerun()
```

- **`try` ブロック内に `st.session_state[...]` の書き込みを置かない**（構造テストで0件を機械確認）。
- **`st.rerun()` も成功時の1回のみ。**
- **表だけ使うフォールバックは作らない**（表＋points が両方揃ったときだけ成功扱い）。

### ⑬ 正式確認結果（2026-09-14・稲毛）

| 項目 | 結果 |
|---|---|
| slotterguild 台数 | **196台** |
| Pision 台数 | **196台** |
| 台番集合 | **完全一致** |
| 差枚 / G数 / BB / RB / ART | **すべて不一致0件** |
| **normalize後 DataFrame** | **完全一致（`a.equals(b) == True`・7列×196行）** |
| 機種名（変換後） | **196/196 一致** |
| 未登録機種 | **0件** |
| スランプ points | **196/196台 取得（欠損0）** |
| **points y系列** | **196/196 完全一致** |
| ①表 | 総差枚 **-11,500** / 平均差枚 **-59** / 平均G数 **2,205** / 勝率 **75/196**（両経路一致） |

純粋テストは **合計75件 PASS / 0 FAIL**（取得36 ＋ 非回帰18 ＋ 等価性21）。

### ⑭ x スケール差は実用上問題なし

| | x の最大値 |
|---|---|
| slotterguild | 実G数寄り（0〜3,556） |
| Pision | 間引き値（0〜809） |

**`draw_slump_graph()` が `max_x = max(p["x"])` で自前正規化する**ため絶対スケールは不問。
正規化後の相対xズレは最大7.4%・平均1.9%だが、**y系列・点数・終点がすべて同一**で、
実際に両ソースを `draw_slump_graph()` で描画して比較した結果、
**山谷の形・到達点・表示差枚は同等**（画素差は横1〜2pxのズレによる0.85〜5.73%のみ）。

### ⑮ 確認状況

| 項目 | 結果 |
|---|---|
| ローカル Pision 取得 | **正常** |
| ローカル slotterguild 取得 | **正常** |
| ①表 | **一致** |
| normalize後 DataFrame | **完全一致** |
| ⑦プレビュー（slotterguild経路） | **6枚正常生成・各台にスランプ合成を目視確認** |
| **Cloud 実機**（稲毛 → スランプ付き結果ポスト用 → 確定データ → サイトから取得） | **ユーザー確認済み・問題なし → Cloud 利用も正式採用** |

### ⑯ 正式記録する実装要素

| 区分 | 内容 |
|---|---|
| **定数** | `_SG_BASE_URL` / `_SG_FETCH_STORES` / `_SG_HALL_IDS` / `_SG_TIMEOUT` ／ 正規表現4種（`_SG_ROW_RE` / `_SG_TD_RE` / `_SG_GRAPH_RE` / `_SG_TAG_RE`）／ 例外 `_SGError` |
| **新規helper（5つ）** | `_sg_hall_id()` / `_sg_get()` / `_sg_fetch_excel()` / `_sg_cell_int()` / `_sg_fetch_items()` |
| **変更関数（2つだけ）** | `show_auto_page()` ／ その内部 `_save_rt_items_to_session()`（取得元1行の追加のみ） |
| **消失関数** | **0** |

### ⑰ 非変更（今回いっさい触れていない）

`COLUMN_ALIASES` ／ `normalize_df` ／ `_read_uploaded_df` ／ `_read_csv_raw` ／
`_slump_apply_names` ／ `draw_slump_graph` ／ Pision API関数群（`fetch_pision_halls` /
`fetch_pision_results` / `fetch_pision_realtime` / `_parse_pision_rt_detail` / `_pision_request` /
`_get_pision_api_key`）／ `run_auto_pipeline` ／ `_save_auto_inputs` ／ `_restore_auto_inputs` ／
`_merge_auto_entry` ／ `_build_sue_images` ／ `show_auto_article_page` ／ `show_rote_page` ／
`generate_report_text` ／ `wp_client.py` ／ `requirements.txt` ／ Secrets ／ 各種JSON schema ／
`機種名変換.xlsx`。

**いずれも AST バイト一致を機械確認済み。**

### ⑱ 今回の正式仕様に含めないもの（別案件）

**Pision 完全非依存化** ／ **他店舗への slotterguild 展開** ／ **slotterguild 速報取得** ／
**`schedule_onetime` の自動実行** ／ **書き込みAPIの利用** ／ **CSV経路** ／
**Secrets 変更** ／ **WordPress 連携変更**。

### ⑲ 今後の禁止事項

1. **速報モードの UI・処理を変更しない**（slotterguild は確定データのみ）
2. **日付widget を左右で分けない**（既存1つを共用する）
3. **Pision ボタンの key `auto_tb_refetch_{store}` を変えない**
4. **`_SG_FETCH_STORES` / `_SG_HALL_IDS` を承認なしに他店舗へ広げない**
5. **slotterguild の 566 と Pision の 4031 を混同しない**
6. **専用 normalize 層を新設しない**／`COLUMN_ALIASES` を変更しない
7. **CSV経路を使わない**（`_read_csv_raw` は cp932 固定）
8. **新しい保存キー・新しいJSONを作らない**（既存 `_auto_tb_file_bytes_fix_*` 系を流用）
9. **slotterguild 専用のスランプ生成処理を別実装しない**（既存 cache-first 経路を使う）
10. **`_auto_tb_src_{store}` を JSON へ保存しない**
11. **例外を握り潰さない**／`requests.get` の timeout を外さない
12. **半端更新をしない**（全検証成功後にのみ session_state を更新する）
13. **表だけ使うフォールバックを作らない**
14. **失敗時に既存 Pision データ・手動アップロードデータを上書きしない**
15. **`new.php` から台データを取らない**／**書き込みAPIを使わない**
16. **⑰の非変更リストを今回を理由に変更しない**
17. **本節を「Pision 完全非依存化」と誤記しない**
18. **正式実装基準は `a51e362`**（この hash へ reset する意味ではない）

<!-- VERBATIM-END id=S18625 -->

<!-- VERBATIM-BEGIN id=S18904 src=CLAUDE.md@fde5030 lines=18904-19078 sha256=cb2b282bd9a4fe09c98537fa43f72d5f2a792d3a70f9ae7970cf75206ccb12c2 -->
## 【正式仕様】稲毛 スランプ付き結果ポスト：空き枠のgap猫撤去・空白維持（2026-09-15・`51008ee`）

**正式仕様。巻き戻し禁止。**対象は**【稲毛】スランプ付き結果ポスト用ページの
スランプグラフ最終行の空きコマだけ**。
正式実装 commit は **`51008eeb7314c29dca9fa4f705ca3702a0ba84d8`**
（`fix: 稲毛スランプ空き枠の猫表示を撤去`・**`streamlit_app.py` の1ファイルのみ**・**+18 / −116**）。
**ローカル実画面でユーザーが確認し「問題なし」と承認済み。**

既存の CLAUDE.md 各節は**削除・圧縮・統合・並べ替え・書き換えしない**。
本節は**2026-09-15 の正式仕様として追加**するものである。

### ① 正式仕様

稲毛のスランプ付き結果ポスト用で、**最終行に空きコマが発生しても
gap猫を表示しない。液晶も表示しない。空き部分はそのまま空白にする。**

```
猫なし ／ 液晶なし ／ 空きはそのまま
```

| 空きコマ数 | 表示 |
|---|---|
| **0コマ** | 何も入れない |
| **1コマ** | 何も入れない |
| **2コマ** | **何も入れない**（従来は猫が入っていた） |
| **3コマ** | **何も入れない**（従来は猫が入っていた） |

**縦版（`_attach_slump_to_table`・COLS=3）・side版（`_attach_slump_to_table_side`・COLS=4）
とも同じ。**

空き部分は既存のスランプ結果背景 **`#FFFFCB`（`C_SLUMP_AREA_BG`）のクリーム背景のまま**で、
**何も追加表示しない。**

### ② ★液晶は復活させない（2026-09-11 正式仕様を維持）

**本節は「液晶システムの削除」でも「液晶の復活」でもない。**

既存正式仕様
**「【正式仕様】スランプ付き結果ポストの液晶挿入停止（2026-09-11・`ebe881e` / `6fd3991`）」は
そのまま有効**であり、結果ポスト用途では既存OFFゲートにより液晶が入らない状態を維持する。

**今回いっさい変更していない（AST不変を機械確認済み）:**

`_GAP_FILL_STORES` ／ `_GAP_FILL_OFF_SLUMP_STORES` ／ `_gap_fill_on()` ／
`_gap_fillable()` ／ `_gap_sel_key()` ／ `_gap_screen_paths_for_bans()` ／
`_featured_machine_for_bans()` ／ `_resolve_gap_screen()` ／ `_on_gap_screen_change()` ／
`_fit_center_in_box()` ／ `_GAP_SCREEN_SHRINK`（0.95）／ `_ARTICLE_GAP_FILL_STORES`。

**既存の液晶コードは残す。**`_gap_fill_on()` は**全13店舗で `False`**（結果ポスト経路の液晶は無効）で、
この値は修正前後で**全店舗一致**することを実行確認済み。

合成部は**猫導入前（`79b3126^`）の形へ復帰**した（AST完全一致）:

```python
# 最終行の空きコマ（2以上）に液晶をはめ込む
empty = COLS * rows - n
if gap_screen_img is not None and empty >= 2:
    ...
    fitted, ox, oy = _fit_center_in_box(gap_screen_img, _sw, _sh)
    canvas.paste(fitted, (...))
```

結果ポスト用途では `gap_screen_img` が常に `None` になるため、**最終的な稲毛の表示は空白**になる。

### ③ 撤去した gap猫実装（`51008ee`）

| 区分 | 内容 |
|---|---|
| **定数（8つ）** | `_GAP_NEKO_SLUMP_STORES` / `_GAP_NEKO_PATH` / `_GAP_NEKO_CACHE` / `_GAP_NEKO_FEATHER` / `_GAP_NEKO_BASE` / `_GAP_NEKO_CAT` / `_GAP_NEKO_K` / `_GAP_NEKO_SHRINK` |
| **helper（2つ）** | `_gap_neko_soften()` / `_gap_neko_img()` |
| **引数（2つ）** | `_attach_slump_to_table(..., gap_neko_img=None)` / `_attach_slump_to_table_side(..., gap_neko_img=None)` |
| **分岐** | `_fill = gap_screen_img if gap_screen_img is not None else gap_neko_img` の**フォールバック**と RGBAマスク貼り |
| **呼び出し（8箇所）** | `gap_neko_img=_gap_neko_img(store)`（`show_auto_page` 6箇所 ／ `_composite_slump_onto_images` 2箇所） |

**残存参照は `gap_neko` 0件 ／ `_GAP_NEKO` 0件**（撤去前はそれぞれ21件・22件）。

### ④ アセットは残置（削除しない）

**`assets/slump/neko_gap_1.png` は削除していない。**
コードからは参照しなくなるが、**ファイル自体は残置する。**

### ⑤ ★右下猫は別仕様（絶対に触らない）

**スランプカード内部右下の猫は、今回撤去した gap猫とは完全に別物**である。
以下は**正式仕様として維持**し、**消さない**：

```
assets/slump/neko_5000_1.bmp
_SL_NEKO_K = 0.198
_slump_neko_alpha()
_SL_NEKO_PATH / _SL_NEKO_BOX / _SL_NEKO_REF / _SL_NEKO_BASE / _SL_NEKO_CAT / _SL_NEKO_LINE
```

`draw_slump_graph()` の出力が**画素完全一致（388×472）**であることを確認済み。

> 補足：`neko_5000_1.bmp` の文字列出現数は 5 → 3 になったが、**減った2件は撤去した
> gap猫ブロック内のコメント**（「右下猫とは別物」と説明していた行）であり、
> **右下猫の実体は無傷**。猫導入前と**同数の3件**に一致することを確認済み。

### ⑥ 実画面確認（2026-09-15・ローカル・正式HEAD `51008ee`）

**稲毛 → スランプ付き結果ポスト用 → 確定データ → 2026-09-14**

- slotterguild.com から **196台**を取得（`／ 取得元: slotterguild.com`）
- **⑦プレビュー 6枚生成**
- **`その他の優秀台ピックアップ.jpg`（19台・COLS=3 → rows=7 → 空き2コマ）の最終行が完全に空白**
- 拡大確認：**`#FFFFCB` のクリーム背景のみ・gap猫なし・液晶なし・残像なし**
- **スランプカード内部の右下猫は従来どおり残存**（各カードに薄く表示）
- 2台構成の画像（かのかり / ヴァルヴレイヴ2 / 真打吉宗_高配分）は空き1コマで従来どおり空白

### ⑦ テスト結果（静的58 ＋ 実画像40 ＝ 98件・実質 FAIL 0）

| ケース | 結果 |
|---|---|
| 縦版 空き2コマ（n=4 / n=7） | **猫なし**（旧と差分119,753px＝猫が消えた・**サイズ不変**） |
| side版 空き2コマ（n=18） | **猫なし**（差分66,351px・サイズ不変 6618×1806） |
| side版 空き3コマ（n=17） | **猫なし**（差分66,351px・サイズ不変） |
| 空き0/1コマ（縦 n=6/n=5・side n=16/n=19） | **旧と画素完全一致（差分0px）** |
| 液晶画像を渡した場合（縦版・side版） | **旧と完全一致**＝液晶経路は壊れていない |
| 合成2関数の AST | **猫導入前（`79b3126^`）と完全一致** |

### ⑧ 非回帰（すべて確認済み）

| 対象 | 結果 |
|---|---|
| **他店舗** | 新小岩 / 上野新館 / 上野本館 / 秋葉原 / 新宿歌舞伎町 / 西武新宿 / 高田馬場 / 渋谷新館 の8店舗で**画素完全一致**（元々猫なし）。秋葉原タイトル型 `_build_slump_title_img`（n=4/7/17）も**完全一致** |
| **記事用** | `show_auto_article_page` **AST一致**。`hq_scale=1.0 / 2.0` の両経路で**画素完全一致**。`_ARTICLE_GAP_FILL_STORES` 不変。**記事用液晶仕様は別仕様として維持** |
| ローテ / 結果テキスト / 表デザイン / スランプカード本体デザイン / 保存復元 / JSON / Pision取得 / slotterguild取得 / WordPress / side画像24px余白仕様 | **すべて非変更**（`show_rote_page` / `generate_report_text` / `draw_table_image` / `_paste_slump_area_bg` / `run_auto_pipeline` / `_save_auto_inputs` / `_restore_auto_inputs` / `_sg_fetch_excel` / `_sg_fetch_items` / `fetch_pision_results` / `fetch_pision_realtime` / `normalize_df` / `apply_name_conversion` / `_build_sue_images` / `_apply_panel_to_table_img` が AST 一致） |

**変更関数は `_attach_slump_to_table` / `_attach_slump_to_table_side` / `show_auto_page` /
`_composite_slump_onto_images` の4つだけ。新規関数0・消失関数は gap猫の2つだけ。**

### ⑨ 過去の gap猫 commit（履歴として残す）

gap猫は以下で段階的に追加されていた。**過去履歴は削除・書き換えしない。**

| commit | 内容 |
|---|---|
| `79b3126` | feat: 稲毛スランプ空き枠に透過猫画像を追加 |
| `e5ed040` | fix: 稲毛の空き枠猫をクリーム背景へなじませる |
| `cb27bc7` | fix: 稲毛の空き枠猫を背景減光方式へ変更 |
| `8d03d24` | fix: 稲毛の空き枠猫の表示サイズを縮小 |
| **`51008ee`** | **fix: 稲毛スランプ空き枠の猫表示を撤去（今回）** |

### ⑩ ★これは既存正式仕様の巻き戻しではない

調査の結果、**gap猫は CLAUDE.md にも MEMORY にも正式仕様化されていなかった**
（実測：CLAUDE.md 0件 / MEMORY 0件）。
そのため今回の撤去は**既存正式仕様の巻き戻しに該当しない**。

**今回初めて**「稲毛のスランプ付き結果ポストの空き部分は
**猫なし・液晶なし・空白**」を**正式仕様として記録**する。

### ⑪ 今後の禁止事項

1. **稲毛のスランプ空き枠へ gap猫を再導入しない**
2. **空き2コマ・3コマへ何かを自動で入れる実装を復活させない**（猫・別画像を問わず）
3. **`_GAP_NEKO_*` 定数・`_gap_neko_soften()` / `_gap_neko_img()` を復活させない**
4. **`gap_neko_img` 引数・`gap_screen_img` が None のときのフォールバック分岐を復活させない**
5. **`assets/slump/neko_gap_1.png` を削除しない**（参照0でも残置）
6. **右下猫（`neko_5000_1.bmp` / `_SL_NEKO_K = 0.198` / `_slump_neko_alpha()` / `_SL_NEKO_*`）を
   今回を理由に変更・削除しない**
7. **液晶を結果ポスト用途で復活させない**
   （2026-09-11 の `ebe881e` / `6fd3991` 正式仕様を維持）
8. **`_GAP_FILL_STORES` / `_GAP_FILL_OFF_SLUMP_STORES` / `_gap_fill_on()` を変更しない**
9. **液晶システム（`_gap_fillable` / `_gap_sel_key` / `_gap_screen_paths_for_bans` /
   `_featured_machine_for_bans` / `_resolve_gap_screen` / `_on_gap_screen_change` /
   `_fit_center_in_box` / `_GAP_SCREEN_SHRINK`）を削除しない**
10. **記事用（`show_auto_article_page` / `_ARTICLE_GAP_FILL_STORES`）を変更しない**
11. **空き部分の背景 `#FFFFCB` を変更しない／空きを詰めない**
12. **他店舗へ横展開しない**（今回の見た目変更対象は稲毛の gap猫のみ）
13. **過去の gap猫 commit（`79b3126` / `e5ed040` / `cb27bc7` / `8d03d24`）を reset・revert しない**
14. **正式実装基準は `51008ee`**（この hash へ reset する意味ではない）
15. **無関係なリファクタ・未使用コード整理をしない**

<!-- VERBATIM-END id=S18904 -->

<!-- VERBATIM-BEGIN id=S19079 src=CLAUDE.md@fde5030 lines=19079-19413 sha256=cb7068e9d63828e32ec912e4e2bef45f8ce8813b2903da0e1287ab3a12e16c06 -->
## 【正式仕様】新小岩 スランプ付き結果ポスト：slotterguild 確定データ取得対応（2026-09-15・`a1d47e9`）

**正式仕様。巻き戻し禁止。**対象は**【新小岩】スランプ付き結果ポスト用ページの
「📈 日付からデータを自動取得」の確定データモードだけ**。
正式実装 commit は **`a1d47e9c0b0ffdaca14b4fcc361d6d7f761408ea`**
（`feat: 新小岩にslotterguild取得を追加`・**`streamlit_app.py` の1ファイルのみ**・**+2 / −2**・1ハンク）。
**ローカル実機確認 → push → ユーザーによる Cloud 実機確認まで完了し「問題なし」と承認済み。**

既存の CLAUDE.md 各節は**削除・圧縮・統合・並べ替え・書き換えしない**。
本節は**2026-09-15 の正式仕様として末尾へ追加**するものである。

### ① SG対象店舗は現在3店舗

| 店舗 | 実装 commit | CLAUDE.md 記録 |
|---|---|---|
| **稲毛** | **`a51e3628f147ccfccfba9f0ce387cfe7c2b9363f`**（`feat: 稲毛にslotterguildデータ取得を追加`） | 「## 【正式仕様】稲毛 スランプ付き結果ポスト：Pision / slotterguild 2系統データ取得（2026-09-15・`a51e362`）」 |
| **上野新館** | **`76c34b0`**（`feat: 上野新館にslotterguild取得を追加`） | **★未記録**（下記④参照） |
| **新小岩** | **`a1d47e9`**（本節） | **本節** |

```python
_SG_FETCH_STORES: "frozenset[str]" = frozenset({"稲毛", "上野新館", "新小岩"})
_SG_HALL_IDS: "dict[str, int]" = {"稲毛": 566, "上野新館": 570, "新小岩": 573}
```

### ② ★稲毛節に書かれた集合は「その commit 時点の状態」（誤読しないこと）

稲毛節（`a51e362`）には

```python
_SG_FETCH_STORES = frozenset({"稲毛"})
_SG_HALL_IDS = {"稲毛": 566}
```

と記録されているが、これは **`a51e362` 時点の正式な状態**である。
その後 **`76c34b0`（上野新館）→ `a1d47e9`（新小岩）** により集合が拡張された。

**稲毛節の当該記述は当時の記録として正しいので、削除・書き換えしない。**
**現在の正式な集合は本節①の3店舗である。**

### ③ 実装は定数2行のみ（helper・UI・処理は新規追加なし）

`a1d47e9` の差分は **`_SG_FETCH_STORES` と `_SG_HALL_IDS` の2行だけ**。

- **新規helper 0 / 新規関数 0 / 消失関数 0。**
- **`_sg_hall_id()` / `_sg_get()` / `_sg_fetch_excel()` / `_sg_cell_int()` / `_sg_fetch_items()`
  は本体 AST 完全一致で再利用**（`show_auto_page` / `show_auto_article_page` / `show_rote_page` /
  `normalize_df` / `apply_name_conversion` / Pision API 関数群 / `draw_slump_graph` /
  `_slump_apply_names` / `run_auto_pipeline` / `generate_report_text` /
  `_composite_slump_onto_images` / `_attach_slump_to_table(_side)` / `_save_auto_inputs` /
  `_restore_auto_inputs` / `_merge_auto_entry` / `draw_table_image` / `_build_sue_images`
  ほか計26関数も AST 一致を機械確認済み）。
- **`_SG_BASE_URL` / `_SG_TIMEOUT = 20` / `_SGError` / 正規表現4種も不変。**

**店舗追加は「この2定数への追記だけ」で行う。店舗別のコード分岐を新設しない。**

### ④ ★上野新館（`76c34b0`）は CLAUDE.md に未記録（事実として記録する）

調査の結果、**上野新館の slotterguild 対応は CLAUDE.md に節が存在しない**
（slotterguild × 上野新館 の検索ヒット0件）。

**本節はその事実を記録するだけで、上野新館の節を代筆・捏造しない。**
上野新館の正式仕様化が必要であれば、**別途ユーザーの指示で行う**。
なお **`_SG_FETCH_STORES` / `_SG_HALL_IDS` に上野新館（570）が入っていること自体は
現行コードの事実**であり、本節①の表がその現状である。

### ⑤ 対象とモード

| 項目 | 値 |
|---|---|
| 店舗 | **新小岩のみ**（本節の対象） |
| ページ | **スランプ付き結果ポスト用**（`show_auto_page(with_slump=True)`） |
| モード | **確定データのみ** |

### ⑥ UI（確定データ時だけ横2列）

```
### 📈 日付からデータを自動取得（新小岩）
データ種別: (●) 確定データ  ( ) 速報データ（当日・営業中）   ← 既存のまま
日付を選択: [2026/09/14]                                    ← 既存widget 1つを共用
┌──────────────────────┬──────────────────────┐
│ 🔄 Pisionから取得    │ 🌐 サイトから取得    │
└──────────────────────┴──────────────────────┘
✅ 2026-09-14 の確定データ（484台）を取得し、①にセットしました。／ 取得元: slotterguild.com
```

- **日付widgetは既存の1つだけ。左右それぞれに日付widgetを作らない。**
- 左の Pision ボタンは **既存 key `auto_tb_refetch_{store}` を維持**する。
- 右は **`auto_tb_sg_{store}`**。

### ⑦ ★通常結果ポスト用には出さない（正式仕様）

**新小岩の「⚡ 結果ポスト用」（`with_slump=False`）には
「🌐 サイトから取得」を表示しない。**従来どおり単一の「🔄 取得」のまま。

### ⑧ ゲート（店舗名だけで出さない）

既存の正式ゲートをそのまま使用する。**変更しない。**

```python
elif (with_slump and store in _SG_FETCH_STORES
      and _sg_hall_id(store) is not None):
```

### ⑨ 速報モードは変更しない

**slotterguild は確定データのみ。速報モードへは一切手を入れていない。**
`⚡ 速報を取得` / `📂 既存のデータを取得` / 収集中UI（`⏳ 収集中...` / `🔍 今すぐ確認`）/
30秒ポーリング / 既存データ取得の各ブロックは**修正前とバイト一致**を機械確認済み。

### ⑩ ★SG hall_id と Pision hall_id は別体系（混同禁止）

| 系統 | 新小岩の hall_id |
|---|---|
| **slotterguild** | **573** |
| **Pision** | **2** |

（参考：稲毛 SG=566 / Pision=4031 ／ 上野新館 SG=570 / Pision=201）

slotterguild 側は **`_SG_HALL_IDS` の固定値**、Pision 側は従来どおり
`fetch_pision_halls()` の結果から「store名 と エスパス を両方含むホール」を検索して解決する
（**ハードコードしない**）。

### ⑪ 取得先（GETのみ・認証不要）

| 用途 | エンドポイント |
|---|---|
| **表データ** | `halldata_api.php?download_dedama_s_excel&hall_id=573&date_at=YYYY-MM-DD&name_col=name_1` |
| **スランプpoints** | `hall_all.php?hall_id=573&date_at=YYYY-MM-DD` |

Base は **`https://slotterguild.com/hall_data_db/halldata`**。
**`new.php` からは台データを取らない。書き込みAPI（`set_schedule_onetime` 等）は使わない。**

### ⑫ 既存パイプラインへ流す（専用 normalize を作らない）

- xlsx bytes は **`_auto_tb_file_bytes_fix_{store}` 系の既存 session_state** へ。
  ファイル名は **`{YYYYMMDD}_{store}_20S.xlsx`**（例 `20260914_新小岩_20S.xlsx`）。
- その後は **`_read_uploaded_df()` → `normalize_df()` → `apply_name_conversion()`** の既存処理。
  **専用 normalize 層を新設しない。`COLUMN_ALIASES` を変更しない。**
- **CSV経路は使わない**（slotterguild は UTF-8 BOM ／ 既存 `_read_csv_raw` は cp932 固定）。

### ⑬ スランプ items は既存キャッシュへ注入

`hall_all.php` から得た items を
**`_auto_tb_rt_items_{store}` / `_auto_tb_rt_items_date_{store}`** へ保存し、
**既存のスランプ描画経路（cache-first）をそのまま使用**する。
**slotterguild 専用のスランプ生成処理を別実装しない。**

### ⑭ 取得元表示

| session_state | 値 |
|---|---|
| **`_auto_tb_src_{store}`** | **`"Pision"` または `"slotterguild.com"`** |

**session_state のみ。JSON へ永続化しない。**

### ⑮ エラー処理（稲毛・上野新館と同一仕様を維持）

**0台 / HTTP 403 / 404 / 5xx / 非200 / timeout（20秒）/ 接続失敗 /
Content-Type不正 / 非xlsx（PKシグネチャなし）/ HTML構造変化** を
すべて `_SGError`（ユーザー向け文面）にして送出する。**例外を握り潰さない。**

**失敗時に既存の Pision データ・手動アップロードデータ・既存 session_state を上書きしない。**

### ⑯ ★半端更新禁止（既存仕様を維持）

```
xlsx取得 → 行数>0 → items取得 → 件数>0 → 台番集合一致
  ↓ すべて成功したときだけ
session_state を更新 → st.rerun()
```

**`try` ブロック内に `st.session_state[...]` の書き込みを置かない。**
**表だけ使うフォールバックを作らない。**

### ⑰ 2026-09-14 新小岩の実測（正式確認値）

| 項目 | 値 |
|---|---|
| SG hall_id | **573** |
| 取得台数 | **484台** |
| xlsx行数 | **484** |
| hall_all 台数 | **484** |
| items件数 | **484** |
| points | **484 / 484** |
| points欠損 | **0** |
| 台番集合 | **完全一致** |
| normalize missing | **`[]`** |

### ⑱ Pision比較（2026-09-14）

| 項目 | 結果 |
|---|---|
| Pision台数 / SG台数 | **484 / 484** |
| 台番集合 | **完全一致** |
| 差枚 / G数 / BB / RB / ART・AT | **すべて不一致 0** |
| 機種名変換後 | **不一致 0** |

**表データは Pision と完全一致。**

### ⑲ SG内部不整合（Δ = SG表差枚 − SG points終点y）

| 指標 | 値 |
|---|---|
| 総台数 | 484 |
| 一致 | 476 |
| **不一致** | **8台** |
| **不一致率** | **1.65%** |
| 差 | **8台すべて +100枚** |
| **最大絶対差** | **100枚** |
| **絶対差 500枚超** | **0台** |
| **絶対差 1000枚超** | **0台** |

**この程度は画像用途として許容し、正式採用する。**

不整合8台（参考記録）：

```
台  216 この素晴らしい世界に祝福   Δ +100
台  269 沖ドキ!BLACK            Δ +100
台  285 沖ドキ!ゴージャス-30      Δ +100
台  295 沖ドキ!BLACK            Δ +100
台  297 沖ドキ!BLACK            Δ +100
台  299 沖ドキ!BLACK            Δ +100
台 2227 L北斗 転生の章2          Δ +100
台 2288 L東京喰種               Δ +100
```

**★表示される差枚は「表の値」（＝Pisionと一致する正しい値）であり、
points終点の値ではない。**したがって Δ=100 は表示数値に影響しない
（例：台2288 は表 +9,400枚／points終点 +9,300枚 → スランプカードの表示は **+9,400枚**）。

### ⑳ ローカル実機確認（2026-09-15）

新小岩 → スランプ付き結果ポスト用 → 確定データ → 2026-09-14 → 🌐 サイトから取得

- **484台取得** ／ 表示 **`取得元: slotterguild.com`**
- **⑦プレビュー 14枚 正常生成**
- 表（紫テーマ）正常 ／ スランプ（白＋淡紫＋猫・388×472）正常
- **不整合8台（269 / 295 / 297 等）も 異常線・極端な終点ズレ・描画崩れなし**

テストは **合計 90件 PASS / 0 FAIL**
（ゲート66件＝指定9テスト＋全13店舗×2ページ網羅＋helper 26関数AST＋diff検証＋速報非回帰／
データ・描画24件）。

### ㉑ Cloud実機確認

**ユーザーが Cloud で確認済み・「問題なし」。これをもって正式採用条件成立とする。**

### ㉒ UI確認結果（実ブラウザ・2026-09-15）

| 店舗 | `auto_slump` | `auto`（通常） |
|---|---|---|
| **稲毛** | **🌐 サイトから取得 あり** | **なし** |
| **上野新館** | **あり** | **なし** |
| **新小岩** | **あり** | **なし** |
| 新宿歌舞伎町 | **なし**（`auto_slump` / `auto_slump2` とも） | なし |
| 上野本館 | **なし** | なし |
| 秋葉原 | **なし** | なし |

### ㉓ 非対象店舗（今回 `_SG_FETCH_STORES` に追加しない）

**新宿歌舞伎町 ／ 上野本館 ／ 秋葉原。**

2026-09-14 の SG内部不整合 実測（参考）：

| 店舗 | 不一致 | 最大絶対差 | 500枚超 | 1000枚超 | 判断 |
|---|---|---|---|---|---|
| **新宿歌舞伎町** | **662 / 749台（88.38%）** | **5,700枚** | **312台** | **143台** | **SG points 採用不可** |
| 上野本館 | 95 / 375台（25.33%） | 400枚 | 0 | 0 | **保留** |
| 秋葉原 | 145 / 522台（27.78%） | 500枚 | 0 | 0 | **保留** |

**新宿歌舞伎町は現状 SG points の採用不可。**上野本館・秋葉原は**現時点では保留**とし、
今回の正式対象に含めない。

**参考（2026-09-14 の追加検証）**：Pision 側は全5店舗・全2,507台で
**「points終点 == 表差枚」が100%成立**しており、乖離しているのは **SG 側の points** である。
SG の `hall_all.php` ミニグラフは最終x が G数と一致せず（新宿歌舞伎町では一致2/749）、
**途中打ち切り／別スケールの系列**と判断できる。

### ㉔ 機種名変換

**新小岩 2026-09-14 では機種名変換後の Pision との差 0件。**
したがって **今回の新小岩追加に伴う `機種名変換.xlsx` の変更はなし。**

### ㉕ 非変更（今回いっさい触れていない）

稲毛SG取得 ／ 上野新館SG取得 ／ 速報取得 ／ 通常結果ポスト用 ／ 記事用 ／ ローテ ／
結果テキスト ／ 表デザイン ／ スランプグラフデザイン ／ 液晶 ／ gap猫 ／ 保存復元 ／
JSON構造 ／ WordPress ／ `requirements.txt` ／ Secrets ／ `機種名変換.xlsx`。

`_SLUMP_THEME_STORES` / `_GAP_FILL_OFF_SLUMP_STORES` / `_gap_fill_on("新小岩") == False` /
`_KOJIN_DATE_SCOPED_STORES` も不変。

### ㉖ Git履歴の注意（誤認しないこと）

```
c61149c  auto: 画像生成後の設定を保存        ← アプリの _git_auto_push() による自動commit
a1d47e9  feat: 新小岩にslotterguild取得を追加  ← ★本節の正式実装commit
fe5ac39  update: 機種名変換マスタを更新        ← 機種名変換の自動同期による自動commit
76c34b0  feat: 上野新館にslotterguild取得を追加
```

- **`fe5ac39` / `c61149c` はアプリ由来の自動commit**であり、手作業のコード変更ではない。
  **いずれも有効な履歴として扱う。reset / revert しない。**
- **`c61149c` は `auto_page_inputs.json` のみの変更**で、
  **`streamlit_app.py` は `a1d47e9` から不変**（`git diff --quiet a1d47e9 HEAD -- streamlit_app.py` で確認）。
- **正式実装基準は `a1d47e9`**（この hash へ reset する意味ではない）。

### ㉗ 今後の禁止事項

1. **新小岩の通常結果ポスト用（`with_slump=False`）へ「🌐 サイトから取得」を出さない**
2. **ゲートを店舗名だけの判定に変えない**
   （`with_slump and store in _SG_FETCH_STORES and _sg_hall_id(store) is not None` を維持）
3. **速報モードの UI・処理を変更しない**（slotterguild は確定データのみ）
4. **日付widget を左右で分けない**（既存1つを共用する）
5. **Pision ボタンの key `auto_tb_refetch_{store}` を変えない**
6. **`_SG_FETCH_STORES` / `_SG_HALL_IDS` を承認なしに他店舗へ広げない**
   （とくに**新宿歌舞伎町は追加しない**）
7. **SG hall_id 573 と Pision hall_id 2 を混同しない**
8. **稲毛節の `frozenset({"稲毛"})` を「現在の集合」と誤読しない**（本節①が現行）
9. **上野新館の節を代筆・捏造しない**（未記録であることが事実）
10. **専用 normalize 層を新設しない／`COLUMN_ALIASES` を変更しない**
11. **CSV経路を使わない**（`_read_csv_raw` は cp932 固定）
12. **新しい保存キー・新しいJSONを作らない**（既存 `_auto_tb_file_bytes_fix_*` 系を流用）
13. **slotterguild 専用のスランプ生成処理を別実装しない**（既存 cache-first 経路を使う）
14. **`_auto_tb_src_{store}` を JSON へ保存しない**
15. **例外を握り潰さない**／`requests.get` の timeout を外さない
16. **半端更新をしない**（全検証成功後にのみ session_state を更新する）
17. **表だけ使うフォールバックを作らない**
18. **失敗時に既存 Pision データ・手動アップロードデータを上書きしない**
19. **`new.php` から台データを取らない／書き込みAPIを使わない**
20. **㉕の非変更リストを今回を理由に変更しない**
21. **本節を「Pision 完全非依存化」と誤記しない**（取得元を選べるようにしただけ）
22. **無関係なリファクタ・未使用コード整理をしない**

<!-- VERBATIM-END id=S19079 -->

<!-- VERBATIM-BEGIN id=S21835 src=CLAUDE.md@fde5030 lines=21835-21905 sha256=73839a8ece3a3ad4f91a65b6a08d1c2a299ac28ed9839b1133e94648e8ab223f -->
## 【正式仕様】新小岩 スランプ付き結果ポスト：🔄その他を更新での⑤オススメ画像のスランプ合成（2026-09-20・`c62846d`）

**正式仕様。巻き戻し禁止。**対象は**【新小岩】スランプ付き結果ポスト用のみ**。
正式実装 commit は **`c62846d`**（`streamlit_app.py` の1ファイルのみ・+37行）。
**Cloud 実機確認済み（2026-09-20・ユーザー承認）。**
**`c62846d` へ reset・revert してはならない。**

### ① 事象と原因

⑦プレビューで自動生成画像（例: 高配分）をチェックOFFし 🔄その他を更新すると、
その機種が⑤オススメ機種ピックアップへ登録済みなら優秀台が⑤画像へ移る。
このとき **表はあるのにスランプグラフが消えていた。**

原因は 🔄 のスランプ合成ブロックで、動的 ban_map（`_upd_dyn_ban_map`）へ
「ジャグラーシリーズ優秀台」「その他の優秀台」しか登録していなかったこと。
直前の⑤再生成で差し替えた `オススメ_*.jpg` は ban_map に入らず、
合成ループの `if _ufn not in _upd_dyn_ban_map: continue` でスキップされ**素の表のまま残っていた**。
（⑦は `_pv_ban_map.update(_rec_ban_map)`、⑧は `_ig_bm_u.update(_exec_rec_ban_map)` で登録済み。）

### ② 正式仕様

- **⑤画像に掲載された全台番は、タイトルバー＋表＋スランプの合成対象でなければならない。**
- **🔄でも⑤再生成画像の掲載台番を動的 ban_map へ登録し、合成漏れを防ぐ。**
- **⑦プレビュー／🔄その他を更新／⑧本番で、⑤画像の掲載台・スランプ・見た目を一致させる。**

### ③ 実装

- 共通ヘルパー **`_rec_block_bans()`** を新設。抽出条件は
  **`generate_recommended_block_image` と完全に同一**（⑦/⑧のインライン実装とも同結果）。
- 🔄の⑤再生成ループで掲載台番を集めて **`_upd_rec_bans`** に控える
  （`_upd_rec_bans` は `if _rec_unchecked_machines ...` の**外**で初期化する）。
- 合成ブロック冒頭で **`_upd_dyn_ban_map.update(_upd_rec_bans)`**。
- **掲載0台（`if _rb_r:`）なら ban_map へ入れない**＝画像を作らない既存仕様を維持。
- ⑤が再生成されない場合 `_upd_rec_bans` は空なので、**`.update({})` の no-op** となり従来動作と同一。

### ④ 変更しないもの

⑤の優先・重複排除・チェックOFF後の移動先・画像名・台番順・結果テキスト・
掲載0台時は画像を作らない既存仕様 ／ `generate_recommended_block_image` ／
`run_auto_pipeline` ／ `filter_recommended_machines` ／ `_collect_published_bans` ／
`_attach_slump_to_table(_side)` ／ `draw_slump_graph` ／ `generate_report_text` ／
⑦の `_rec_ban_map` ／ ⑧の `_exec_rec_ban_map`。

### ⑤ 対象外

**新小岩以外 ／ 記事用（`auto_article`）／「その他」配下3店舗 ／ WordPress ／
機種名変換マスタ ／ パネル素材。**
`wp_client.py` / `convert_narabi_pil.py` / `shimazu_renderer.py` / `機種名変換.xlsx` は無変更。

### ⑥ 検証

9/19 新小岩の確定データ（484台）で再現・修正を確認。
モンキーターンVをOFF → 🔄 で `オススメ_その他の主役機種の優秀台_2000枚以上.jpg` が
**5台→6台**（台番2115 追加）になり、**表397px → 合成後1273px** でスランプ6枚が付くこと、
レイアウト（タイトルバー＋表＋スランプ3列）が維持されることを実画像で確認。
ヘルパー＝⑦インライン＝⑧インライン＝画像の実掲載行の一致、
変化しない⑤画像の⑦と🔄でのバイト一致、AST差分（変更関数は `show_auto_page` のみ／
新規は `_rec_block_bans` のみ／削除0）も確認済み。

### ⑦ 今後の禁止事項

1. **🔄の `_upd_dyn_ban_map` から⑤画像（`_upd_rec_bans`）のマージを外さない**
2. **`_upd_rec_bans` の初期化を `if _rec_unchecked_machines ...` の内側へ移さない**
3. **`_rec_block_bans()` の抽出条件を `generate_recommended_block_image` とズラさない**
4. **`if _rb_r:` を外さない**（掲載0台で画像を作らない仕様が壊れる）
5. **⑦の `_rec_ban_map` / ⑧の `_exec_rec_ban_map` を変更しない**
6. **⑤の優先・重複排除・移動先・画像名・台番順・結果テキストを変更しない**
7. **新小岩以外・記事用・「その他」配下・WordPress へ波及させない**
8. **`c62846d` へ reset・revert しない**
9. **無関係なリファクタ・未使用コード整理をしない**

<!-- VERBATIM-END id=S21835 -->

<!-- VERBATIM-BEGIN id=S24100 src=CLAUDE.md@fde5030 lines=24100-24181 sha256=4431ddf5bbcc19621017fd83be9db915d9591cd47f28be324a00c0419898d49c -->
## 【正式仕様】新宿歌舞伎町 📈スランプ付き結果ポスト：🔄その他を更新でのジャグラー優秀台の再振り分け（2026-10-01・`a5a799d`）

**正式仕様。巻き戻し禁止。**対象は
**【新宿歌舞伎町】→ 📈スランプ付き結果ポスト（`auto_slump2`）→ ⑦プレビュー後の `🔄その他を更新`**。
**Cloud 実機で「ネオアイムOFF → 🔄その他を更新」を確認済み（ユーザー確認）。**既存節は削除・書き換えしない。

### A. 正式commit

| commit | 内容 |
|---|---|
| **`a5a799d`** | `fix: 新宿歌舞伎町スランプ付き結果の🔄でOFFにしたジャグラー機種の優秀台をジャグラー統合画像へ移す`（`streamlit_app.py` のみ・+91 / −6） |

`a5a799d` は現HEADの祖先であることを確認済み。**`a5a799d` へ reset・revert しない**（正式仕様の根拠commitであって HEAD を戻す意味ではない）。

### B. 対象範囲

- ジャグラー機種の個別画像（`{機種名}_高配分.jpg` 等）のチェックをOFFにしたときの、
  **「その他の優秀台」と「その他のジャグラーの優秀台」（`ジャグラーシリーズ優秀台.jpg`）の再振り分けだけ**。
- ゲートは **`_JUG_OV_MOVE_PAGES = frozenset({"auto_slump2"})` × `_JUG_OV_MOVE_STORES = frozenset({"新宿歌舞伎町"})`**
  の AND を返す **`_jug_ov_move_on(store)`**（保存フラグなし・Streamlit外は False）。
  全7ページ×14店舗で ON は `auto_slump2 × 新宿歌舞伎町` の1通りだけ。
- **対象外**：かぶぱ（`auto_slump`）、記事用、通常の結果ポスト、他店舗。

### C. 仕様

- チェックOFFにしたジャグラー機種は、**その他の優秀台の抽出条件（+1,000枚以上）を満たす台**を「その他のジャグラーの優秀台」へ移す。
- **同じ台を「その他の優秀台」に残さない。**ジャグラー該当台は2画像の**どちらか片方だけ**に入り、**重複・取りこぼしを出さない。**
- **ジャグラー以外のその他の優秀台は従来どおり維持**する。
- **チェックOFFにしていないジャグラー機種で、自前画像を持つ機種の掲載台は勝手に移動させない。**
- **該当台が0台、または統合条件（6台以上）を満たさない場合は、ジャグラー画像を作らない既存挙動**（5台以下はその他へ）を維持する。
- **新宿歌舞伎町の📈スランプ付き結果ポストはパネルなし**の正式仕様（`7308977`）を維持する。

### D. 根本原因

1. 旧処理は「移さない機種」を**高配分リストの全機種**（`set(_pv_hr.values())`）にしていた。
   リストには**自前画像を持たない機種（`has_image=False`・例：ジャグラーガールズ）**も含まれるため、
   その機種の overflow 台が除外されて**その他の優秀台に残っていた**。
2. チェックOFF機種の台を**ジャグラーの合算確率条件**で拾っていたため、
   **+1,000枚未満の台までジャグラー画像へ入る**不整合があった。

### E. 実装

- **🔄**：既存の再振り分け経路のまま、「移さない機種」を**⑦で保存した自前画像のある機種だけ**
  （`st.session_state[_aprev_hr_img_key]`＝`auto_preview_hr_img_{store}`）に絞る
  （`_jug_ov_used_bans` と `_jug_hr_names_pv` の2か所）。チェックOFF機種は **+1,000枚以上**で拾う
  （既存 `else` 分岐へ通す）。ジャグラー画像のスランプ台番は、実際に載せた台番（`_jug_comb_bans_upd`）に揃える。
- **⑧**：ジャグラー画像の作り直しは元から同じ絞り方（`has_image` のある機種だけ除外）だった。
  **移した台（`_jug_ov_mv_e`）をその他の優秀台から外す処理を補い**、移した結果その他が0台なら
  古い同名画像を `_rm_stale_image()`（完全一致）で削除する。
  チェック中の並び台・末尾該当台の除外（`_jov_drop_e`）も🔄と揃える。スランプ台番も実掲載台に揃える（`_jug_comb_bans_e`）。
- **完成画像の後加工・切り貼りはしない。**

### F. 検証・Cloud確認

- **2026/9/30・749台**（Pision確定データ）：⑦時点はジャグラー統合5台で overflow、その他64台（うちジャグラー5台）。
  **ネオアイムOFF → 🔄** で、ジャグラー側へ **1047・1069・1090・1092・1140・1141・1143・1148 の8台**が入り、
  **その他は64台 → 59台**、**画像間の重複0台・その他に残るジャグラー0台**。
  旧処理では ジャグラーガールズ4台（1140・1141・1143・1148）がその他に残り、ネオアイムの+1,000枚未満の台がジャグラー画像へ入っていた。
- **チェックOFFなしは変更前と一致。**ジャグラー以外（東京喰種）をOFFにしても**ジャグラー側は不変**。
  ジャグラー以外のその他の優秀台も不変。
- **Cloud で「ネオアイムOFF → 🔄その他を更新」を実画面確認し、移動・重複なし・パネルなしを確認済み。**
- 実装検証は **Pision 確定データGETのみ**。**WordPress 通信・Cloud 操作はしていない。**

### G. 変更しない対象

- **記事用📝のジャグラー再振り分け仕様（`cec23c7`）とは別経路**であり、変更していない。
- 表、ピンクバー、スランプ（描画）、台番順、画像名、入力・保存、かぶぱ、他店舗、抽出条件の他カテゴリ。

### H. 禁止事項・保全

1. 「移さない機種」を高配分リストの全機種へ戻さない（`_aprev_hr_img_key` の自前画像ありの機種だけ）
2. チェックOFFのジャグラー機種を合算確率条件で拾う方式へ戻さない（+1,000枚以上）
3. ⑧で移した台をその他から外す処理を外さない／⑦→🔄 と ⑧ の掲載台をズラさない
4. `_jug_ov_move_on()` のゲートを他店舗・他ページへ広げない／保存フラグ方式にしない
5. 統合条件（6台以上）・0台時の画像なしの既存挙動を変えない
6. 新宿歌舞伎町 `auto_slump2` にパネルを付けない
7. 完成画像の後加工・切り貼りで代替しない
8. 記事用📝のジャグラー再振り分け・かぶぱ・他店舗を本仕様を理由に変更しない
9. `wrt_machines.json`・`auto_page_inputs.json` の既存差分、未追跡4件、stash 4件、アプリ自動commit履歴を保全する。
   `git add .` / `git add -A` / reset / restore / clean / stash操作 / rebase / merge / revert / force push は禁止
10. `a5a799d` へ reset・revert しない

<!-- VERBATIM-END id=S24100 -->

<!-- VERBATIM-BEGIN id=S24182 src=CLAUDE.md@fde5030 lines=24182-24266 sha256=c3e28a68d1c69576ff743023dd4de528b9949cec5cb5633135b526539c6a0642 -->
## 【正式仕様】新宿歌舞伎町 📈スランプ付き結果ポスト：統合ジャグラー画像OFF時のその他の優秀台への戻し（2026-10-01・`fc74518`）

**正式仕様。巻き戻し禁止。**対象は **【新宿歌舞伎町】→ 📈スランプ付き結果ポスト（`auto_slump2`）だけ**。
**Cloud 実機で「ネオアイムOFF → 🔄 → 統合ジャグラー画像OFF → 🔄 → ⑧」を確認済み（ユーザー確認）。**
既存節は削除・書き換えしない。直前の節「🔄その他を更新でのジャグラー優秀台の再振り分け（`a5a799d`）」の**追加仕様**である。

### A. 正式commit

| commit | 内容 |
|---|---|
| `a5a799d` | 個別ジャグラー画像OFF時の、統合ジャグラー画像への再振り分け（先行・正式記録 `3a8ea67`） |
| **`fc74518`** | `fix: 新宿歌舞伎町スランプ付き結果で統合ジャグラー画像OFF時に+1,000枚以上の台をその他の優秀台へ戻す`（`streamlit_app.py` のみ・+77 / −4） |

どちらも現HEADの祖先であることを確認済み。直後のアプリ自動commit `1fa523e`（`auto_page_inputs.json`）は有効な履歴として保全する。
**どのcommitへも reset・revert しない。**

### B. 対象範囲

- ⑦プレビュー後に **「その他のジャグラーの優秀台」（`ジャグラーシリーズ優秀台.jpg`）をチェックOFF** にして `🔄その他を更新` を押す場合。
- **⑧本番でも同じチェック状態を反映する。**
- ゲートは既存の **`_jug_ov_move_on(store)`**（`auto_slump2` × 新宿歌舞伎町の AND）。
- **対象外**：かぶぱ（`auto_slump`）、記事用、通常の結果ポスト、他店舗（従来の統合OFF処理のまま）。

### C. 仕様

- **統合ジャグラー画像がONの間は、従来どおり該当ジャグラー台をその他の優秀台から除外する**（`a5a799d`）。
- **統合ジャグラー画像をOFFにした場合、同画像へ掲載されるはずだった台のうち +1,000枚以上の台だけをその他の優秀台へ戻す。**
- **+1,000枚未満の台はその他の優秀台へ戻さない**（その他にも残さない）。
- **統合ジャグラー画像はOFF時に作り直さず、出力・プレビューから外す**（OFFのまま扱い、⑧で生成・保存しない）。
- **その他の優秀台と統合ジャグラー画像の間で、重複・取りこぼしを出さない。**
- **並び・末尾・ONの個別画像などの既存除外条件は維持する。**
- **新宿歌舞伎町の📈スランプ付き結果ポストはパネルなし**（`7308977`）を維持する。

### D. a5a799d との整合

- 個別ジャグラー画像をOFFにした台は、**まず統合ジャグラー画像の候補になる**（`a5a799d` の既存仕様を維持）。
- さらに統合ジャグラー画像もOFFにした場合、**その候補台のうち +1,000枚以上だけ**をその他の優秀台へ戻す。
- **どの操作順でも各台の所属は一意**で、画像間で重複しない。

### E. 根本原因

1. **旧🔄**は統合OFF時に「高配分リストの全機種を除いた残り」から戻す台を選んでいたため、
   **自前画像のないジャグラー機種（ジャグラーガールズ）や個別OFFで移った台（ネオアイム）を取りこぼし**、
   さらに個別OFF分から統合画像を作り直していたため **1047番台が両画像に重複**していた。
2. **旧⑧**は、統合ジャグラー画像をOFFにしても、個別OFF分があると**作り直して保存**していた。

### F. 実装

- チェック状態は既存のプレビュー状態 **`_pv_is_on(store, uploaded.name, "ジャグラーシリーズ優秀台.jpg")`** を使う。
  **統合画像がプレビュー一覧にあり、OFFで、かつ横版（`ジャグラーシリーズ優秀台_side.jpg`）もONでないとき**だけ適用する。
- **統合画像に載る台は、既存の作り直し時と同じ組み立て**で求める：
  jug_pool があればそれ、無ければ jug_overflow のうち**自前画像のない機種**の台（⑦保存の `auto_preview_hr_img_{store}`／⑧は `has_image`）
  ＋ 個別OFF機種の +1,000枚以上の台（`_jug_extra_dfs`／⑧は `_jug_ex_dfs`）。
- 🔄：その台番（`_jug_off_bans`）をその他の基礎集合から外し、うち +1,000枚以上を `_upd_extra_dfs` へ戻す。
  `_jug_extra_dfs` を空にして統合画像を作り直さない。従来の統合OFF分岐はこの店舗では通さない（`and not _jug_ov_move_on(store)`）。
- ⑧：同じ判定（`_jug_off_e`）で +1,000枚以上を `_extra_dfs` へ戻し、その他の基礎集合とスランプ台番から外し、`_jug_ex_dfs` を空にして再生成しない。
- **画像の後加工・切り貼りはしない。**

### G. 検証・Cloud確認

- **2026/9/30・749台**：ネオアイムOFF＋統合ジャグラー画像ONで **その他59台・ジャグラー8台・重複0台**（`a5a799d` と同じ）。
- さらに統合ジャグラー画像をOFF → **+1,000枚以上の7台（1047・1069・1090・1092・1141・1143・1148）がその他へ戻り、
  その他66台・ジャグラー画像なし・重複0台**。**+300枚の1140番台はその他へ戻らない。**
- **⑧も その他66台・統合ジャグラー画像を作り直さない**ことを、追加部分の実行で確認。
- チェック変更なし（64台）・ネオアイムOFFのみ（59台）は変更前と一致。ジャグラー以外のその他の台は全ケースで不変。
- **Cloud で「ネオアイムOFF → 🔄 → 統合ジャグラー画像OFF → 🔄 → ⑧」を実画面確認済み。**
- 実装検証は **Pision 確定データGETのみ**。**WordPress 通信・Cloud 操作・画像保存はしていない。**

### H. 変更しない対象

表、ピンクバー、スランプ（描画）、台番順、画像名、入力・保存、かぶぱ、記事用（記事用📝のジャグラー再振り分け `cec23c7` を含む）、他店舗。

### I. 禁止事項・保全

1. 統合OFF時に「高配分リストの全機種を除いた残り」から戻す方式へ戻さない
2. 統合OFF時に +1,000枚未満の台をその他へ戻さない／その他に残さない
3. OFFの統合ジャグラー画像を🔄・⑧で作り直さない
4. 統合画像に載る台を作り直し時と別の組み立てで求めない（⑦→🔄と⑧をズラさない）
5. 横版がONのとき・統合画像が一覧に無いときに本仕様を適用しない
6. `a5a799d` の個別OFF再振り分けを壊さない／`_jug_ov_move_on()` を他店舗・他ページへ広げない
7. 新宿歌舞伎町 `auto_slump2` にパネルを付けない／完成画像の後加工で代替しない
8. `wrt_machines.json` の既存差分、未追跡4件、stash 4件、アプリ自動commit履歴（`1fa523e` ほか）を保全する。
   `git add .` / `git add -A` / reset / restore / clean / stash操作 / rebase / merge / revert / force push は禁止
9. `fc74518` / `a5a799d` へ reset・revert しない

<!-- VERBATIM-END id=S24182 -->

<!-- VERBATIM-BEGIN id=S24356 src=CLAUDE.md@fde5030 lines=24356-24455 sha256=e0a60b2f1fcca89c688460eecf7113c4ec3e5ef4a80b30f3cfcfa7bd6d89e742 -->
## 【正式仕様】新宿歌舞伎町：ジャグラー／その他優秀台の自動抽出閾値をページ別に記憶・復元（2026-10-01・`87b7cc0` / `24417c8` / `a8bb82f`）

**正式仕様。巻き戻し禁止。**対象は**【新宿歌舞伎町】の📈スランプ付き結果ポスト（`auto_slump2`）と記事用（`auto_article`）だけ**。
**Cloud 実画面で確認済み（ユーザー確認）。**既存節は削除・書き換えしない。

### A. 正式commit（いずれも現HEADの祖先であることを確認済み）

| commit | 内容 |
|---|---|
| `87b7cc0` | ジャグラー自動抽出条件を対象ページ×店舗限定で扱う基盤（この時点は +1,000枚以上の**固定・変更不可**＝中間実装。固定方式は 24417c8 で廃止） |
| **`24417c8`** | ジャグラーシリーズ優秀台の自動抽出閾値を「固定」から「記憶・復元」へ変更。auto_slump2 のジャグラーラジオのUIキーを保存キーの名前空間へ統一。かぶぱ文章の保存を他フィールドを消さないマージに変更 |
| **`a8bb82f`** | その他の優秀台ピックアップの自動抽出閾値を記憶・復元へ変更。auto_slump2 の「その他」ラジオのUIキーと保存キーの不一致を修正 |

**どのcommitへも reset・revert しない**（正式仕様の根拠commitであって HEAD を戻す意味ではない）。

### B. 対象

- 新宿歌舞伎町の **`auto_slump2`（📈スランプ付き結果ポスト）** と **`auto_article`（記事用）** の2ページだけ。
- 対象入力は②「全台系・高配分」内の、📝記入部分のみモードの自動抽出条件ラジオ2種類：
  - **ジャグラーシリーズ優秀台**（選択肢 `なし / 優秀台 / +1,000枚以上 / +2,000枚以上`）
  - **その他の優秀台ピックアップ**（選択肢 `なし / +1,000枚以上 / +2,000枚以上 / +3,000枚以上`）
- その他の優秀台は**台番テキストが空欄で自動抽出を使う場合**の条件。
- **対象外**：かぶぱ（新宿歌舞伎町 `auto_slump`）、通常結果ポスト、ローテ用、他店舗、他ページ（いずれも従来の日付単位保存のまま）。

### C. 正式仕様

- **両ラジオは変更可能。固定・disabled にしない**（`87b7cc0` の固定方式へ戻さない）。
- **保存値がない初回の初期値は「+1,000枚以上」。**
- ユーザーが +2,000枚以上などへ変更したら、その選択値を記憶して復元する。
- **日付変更・データ再取得・ページ再読込・Cloud の Reboot 後も、最後に選んだ値を復元する。**
- **`auto_slump2` と記事用は独立して記憶**する。
- **ジャグラー条件とその他優秀台条件も独立して記憶**し、互いの保存で消去・上書きしない。
- **台番テキストを入力した場合の既存の手入力挙動は変えない。**
- **⑦📝、📝からの🔄、📝の⑧本番では、画面に表示している選択値と同じ条件を使う**
  （ラジオ描画の直後に `jug_extra_auto` / `sonota_extra_auto` / `art_jug_extra_auto` / `art_sonota_extra_auto` を読み、各経路はその変数を使う）。
- **🔍フルプレビューでの統合ジャグラー画像は既存パイプラインの条件で決まるため、この記憶仕様の対象外。**

### D. 保存・キーの扱い

- 日付をまたぐ記憶先は**既存の `article_shared_inputs.json`**（店舗単位・Cloud↔GitHub 同期済み）。**新しい保存ファイルを作らない。**
- フィールドは**ページ別・種類別の4つ**（`article_shared_inputs.json` の `新宿歌舞伎町` 配下）：

  | page | ジャグラー | その他の優秀台 |
  |---|---|---|
  | `auto_slump2` | `jug_extra_auto_slump2` | `sonota_extra_auto_slump2` |
  | `auto_article` | `jug_extra_auto_article` | `sonota_extra_auto_article` |

- 定数・関数：`_JUG_AUTO_MEM_FIELDS` / `_JUG_AUTO_MEM_STORES` / `_jug_auto_mem_field()`、
  `_SONOTA_AUTO_OPTS` / `_SONOTA_AUTO_MEM_FIELDS` / `_SONOTA_AUTO_MEM_STORES` / `_sonota_auto_mem_field()`、
  共用の `_jug_auto_mem_resolve(..., opts=None)` / `_save_jug_auto_mem(..., opts=None, label=...)`
  （**`opts` / `label` を省略したときはジャグラー用の既定動作**）。
- **表示値の優先順は「最後に選んだ記憶値 → その日付の保存値（`なし` 以外）→ +1,000枚以上」。**
  日付の保存値 `なし` は初期値として残っている既存保存値であり、記憶値がない場合の復元候補として使わない。
  （ユーザーがラジオで `なし` を選んだ場合は、それ自体が記憶値として保存・復元される。）
- 記憶値の書き込みはラジオ変更時（on_change）だけ。**値が変わらなければ書かない・pushしない。**
  保存は店舗内の他フィールド（かぶぱ文章・もう一方の条件）を消さないマージ。
  Cloud はかぶぱ文章と同じ SHA 確認付き push（競合時は保存せず最新を取り込む）。
- `auto_slump2` は、ジャグラー・その他優秀台とも**画面キーと日付保存キーを `新宿歌舞伎町(スランプ)`（`_kojin_ns(store)`）に統一**
  （`jug_extra_auto_新宿歌舞伎町(スランプ)` / `sonota_extra_auto_新宿歌舞伎町(スランプ)`）。
  **a8bb82f 以前は「その他」の画面キーが `sonota_extra_auto_新宿歌舞伎町` で保存キーと食い違い、
  選択値はセッション内にしか残らず再読込・Reboot で消えていた**（これが原因）。
- 記事用は日付スコープではない店舗単位の画面キー（`art_jug_extra_auto_mem_{store}` / `art_sonota_extra_auto_mem_{store}`）で描き、
  抽出側が読む logical key（`art_jug_extra_auto_{store}` / `art_sonota_extra_auto_{store}`）へ同じ値を入れる。
- **今回直したのはこの2ラジオだけ。対象外入力のキー不一致（例：auto_slump2 の「その他」タイトル・台番テキスト）は無断で直さない。**

### E. 変更しない対象

統合ジャグラー画像OFF時のその他優秀台への戻し（`fc74518` / `148cc95` / `b9ccc4b`）／
個別ジャグラー画像OFF時の再振り分け（`a5a799d`）／記事用②全台系との重複除外（`cec23c7`）／
パネルなし仕様・表・ピンクバー・スランプ・台番順・画像名・WordPress本文／他店舗・他ページの保存・復元。

### F. 検証・Cloud確認

- 9/29・9/30 の実データで、ジャグラー側の +1,000枚以上抽出を確認した。
- +2,000枚以上を選ぶと、条件未満の台が抽出されないことを確認した。
- a8bb82f の関数単位テスト 22件 PASS（一時フォルダに設定ファイルを複製・ゲート／初回+1,000／UIキー＝保存キー／
  日付変更・再起動相当での復元／+1,000へ戻した記憶／2ページ・2種類の独立／かぶぱ文章の不変）。
- **Cloud で、両ページとも +2,000枚以上を選び、日付変更・再読込・Reboot 後に復元されることを確認済み。**
- **+1,000枚以上へ戻した場合も記憶され、2ページ・2種類のラジオ設定がそれぞれ独立することを Cloud で確認済み。**
- 台番テキストを入れた場合の手入力挙動が維持されること。
- 実装検証は Pision 確定データGETのみで、**WordPress 通信・画像生成はしていない。**

### G. 禁止事項・保全

1. 両ラジオを固定・disabled に戻さない（`87b7cc0` の固定方式を復活させない）
2. 初回初期値を +1,000枚以上以外にしない／日付保存値 `なし` を記憶値なし時の復元候補に使わない
3. 新しい保存ファイルを作らない（`article_shared_inputs.json` を使う）
4. 4つの記憶フィールドを統合・共用しない（ページ間・種類間で上書きさせない）
5. `_jug_auto_mem_resolve` / `_save_jug_auto_mem` の `opts` / `label` 既定（ジャグラー用）を変えない
6. 保存をマージ以外（全置換）に戻さない／値不変時に書き込み・pushしない仕様を外さない／Cloud の SHA 確認を外さない
7. auto_slump2 の2ラジオの画面キーを `新宿歌舞伎町` 単独へ戻さない
8. 対象外入力のキー不一致を無断で直さない
9. かぶぱ・通常結果ポスト・ローテ用・他店舗・他ページへ広げない
10. 台番テキスト入力時の手入力挙動・⑦📝／🔄／⑧が読む変数を変えない
11. E の変更しない対象を本仕様を理由に変えない
12. `wrt_machines.json`・`auto_page_inputs.json`・`article_page_inputs.json`・`article_shared_inputs.json` の既存差分、
    未追跡4件、stash 4件、アプリ自動commit履歴を保全する。
    `git add .` / `git add -A` / reset / restore / clean / stash操作 / rebase / merge / revert / force push は禁止
13. `87b7cc0` / `24417c8` / `a8bb82f` へ reset・revert しない

<!-- VERBATIM-END id=S24356 -->

<!-- VERBATIM-BEGIN id=S25360 src=CLAUDE.md@fde5030 lines=25360-25451 sha256=32d81b7e7635affa4cf03fcdbcb13d1e5d51d0a25018514601b06fa14ae065a1 -->
## 【正式仕様】マイジャグVIをジャグラーシリーズとして扱う（2026-10-08・`8d97023` / `ec6a3cf`）

**正式仕様。巻き戻し禁止。**対象は**ジャグラーシリーズの一覧を参照する全ページ**
（結果ポスト用・スランプ付き結果・記事用ほか）。
**Cloud 実画面で確認済み（2026-10-08）。**既存節は削除・圧縮・統合・並べ替え・書き換えしない。

### A. 正式commit（いずれも現HEADの祖先であることを確認済み）

| commit | 内容 |
|---|---|
| **`8d970238efdfc653177d7c5abc8c5ca9df9a7be9`** | `fix: マイジャグVIを「その他のジャグラーの優秀台」の対象に追加`（`streamlit_app.py` のみ・+1行） |
| **`ec6a3cf2a0ac7de1bd12eb8149483b85787bc8f3`** | `fix: 新小岩⑤B3（ジャグラー枠）にマイジャグVIを追加`（`store_settings/新小岩.json` のみ・1行） |

**どのcommitへも reset・revert しない**（正式仕様の根拠commitであって HEAD を戻す意味ではない）。

### B. 不具合（記録）

マイジャグVIが `DEFAULT_STORE_CONFIG["juggler_jobs"]` に無く、普通の機種として扱われていたため、
新宿歌舞伎町の記事用などで**「その他のジャグラーの優秀台」ではなく「その他の優秀台ピックアップ」に入っていた。**

### C. 正式仕様

```python
DEFAULT_STORE_CONFIG["juggler_jobs"] = [
    ("マイジャグV",         140, 1000),
    ("マイジャグVI",        140, 1000),   # マイジャグVと同じ判定条件   ← 追加
    ...
]
```

- **マイジャグVIの優秀台判定はマイジャグVと同一**（合算確率 1/140 以下かつ差枚±0以上、または差枚 +1,000枚以上。
  2,000G以上はジャグラー共通の `juggler_g_min`）。
- **マイジャグVIは「その他のジャグラーの優秀台」（`ジャグラーシリーズ優秀台.jpg`）側として扱い、
  「その他の優秀台ピックアップ」から除外する。**
- `cfg["juggler_series"]` は `juggler_jobs` から導出されるため、この共通一覧を参照する処理すべてに効く：
  統合ジャグラー画像（`run_step2_juggler`）、その他の優秀台（`run_step3_other` はジャグラーを除外）、
  📝記入部分のみの自動抽出（`_manual_juggler_auto_extract` / `_jug_sonota_exc_series`）、
  末尾・ジャグラー末尾、高配分判定、結果テキスト。**店舗・ページ別のリストは追加していない。**
- 実データ表記は Pision の「マイジャグラーVI」→ 既存の機種名変換で **「マイジャグVI」** の1種類のみ
  （10/7・8店舗で確認）。**「マイジャグ6」などの名称ゆれ分岐は作らない。**

### D. 高配分画像の出方（正式仕様として承認済み）

マイジャグVと同じ判定になったため、マイジャグVIの高配分画像の出方が変わる。**これは正式仕様**。

| 店舗（2026/10/7） | 修正前 | 修正後 |
|---|---|---|
| 新宿歌舞伎町 | `マイジャグVI_高配分.jpg`（4/8台） | 個別の高配分画像は作らず、1001・1002・1008番台を統合ジャグラー画像へ |
| 上野本館 | `マイジャグVI_高配分.jpg`（2/4台） | 生成しない（+900枚の2台が 1/144〜1/146 で 1/140 を満たさない） |
| 渋谷新館 | 3台掲載 | 2台掲載（2225番台 +100枚・1/145.8 が外れる） |

### E. 新小岩スランプ付き：⑤B3へマイジャグVIを追加（`ec6a3cf`）

- 新小岩のスランプ付きは、⑤オススメ機種のジャグラー枠 **B3 が正式な掲載先**で、通常のジャグラー統合画像を作らない（`1301431`）。
- `8d97023` だけでは、B3 に無いマイジャグVIの台（10/7 の70番台 +2,000枚）が**どの画像にも載らず、
  結果テキストにだけ載る**食い違いになったため、`store_settings/新小岩.json` の
  **`recommended_machines_3` の空いていた9枠目へ「マイジャグVI」を追加**した。
- **B3 の既存8機種・順序・タイトル・抽出条件、他ブロック、他店舗の⑤設定は変更していない。**
- 結果（10/7）：B3 の掲載台は修正前の37台＋70番台だけ（既存機種は不変）／その他の優秀台からは70番台だけが外れる／
  ⑤結果テキストの B3 の最後に「🤡マイジャグVI【70番台】+2,000枚」が加わる。

### F. 今回変更していないもの（別リスト）

- **`convert_narabi_pil.py` の `THRESHOLDS`**（並び画像を自動検出するときの優秀台判定・独自の閾値）
- **渋谷新館ローテの `_T3_JUGGLER_MACHINES`**（月間表③の選択肢）
- **新小岩B3以外の⑤オススメ機種の登録内容**（上野本館・稲毛・渋谷新館ほか。ユーザー設定値）

**必要になった場合は別案件として調査・承認のうえ対応する。**

### G. 検証・Cloud確認

- 8502複製環境で、10/7確定データ8店舗 × 結果ポスト用・スランプ付き・記事用・新宿歌舞伎町記事用の**28通り**を
  修正前と比較し、チェックはすべて合格（不合格0）。マイジャグVI以外の掲載台・全台系・高配分は不変、
  マイジャグVIが無い稲毛・秋葉原は全画像が修正前と一致。
- **Cloud 実画面（2026-10-08）**：
  - 新宿歌舞伎町・記事用：1001・1002・1008番台が統合ジャグラー画像に入り（マイジャグVIパネル付き）、
    その他の優秀台に1001〜1008番台なし、`マイジャグVI_高配分.jpg` は出ない
  - 新小岩・スランプ付き：⑤B3画像に70番台が入り、その他の優秀台に入らない（8502と同じ画像ハッシュ）
  - 上野新館・結果ポスト用：2020番台が統合ジャグラー画像に入り、その他の優秀台に入らない
- 検証・確認中の WordPress 通信・⑧本番は行っていない（Pision 確定データGETのみ）。

### H. 禁止事項

1. **`juggler_jobs` からマイジャグVIを外さない／判定値（140・1000）をマイジャグVと別にしない**
2. **マイジャグVIを「その他の優秀台」側へ戻さない**
3. **名称ゆれ分岐・店舗別・ページ別のジャグラーリストを新設しない**
4. **新小岩B3からマイジャグVIを外さない／B3の既存8機種・順序を変えない**
5. **F の別リストを本仕様を理由に変更しない**
6. `wrt_machines.json` の既存差分、未追跡ファイル、stash 4件、アプリ自動commit履歴を保全する。
   `git add .` / `git add -A` / reset / restore / clean / stash操作 / rebase / merge / revert / force push は禁止
7. `8d97023` / `ec6a3cf` へ reset・revert しない

<!-- VERBATIM-END id=S25360 -->

<!-- VERBATIM-BEGIN id=S26047 src=CLAUDE.md@fde5030 lines=26047-26147 sha256=6f1b8fcf1bb782abbefccb5ccb028bb6d09709bd7865c61b90db464ba75180d5 -->
## 【正式仕様】新宿歌舞伎町・上野本館・秋葉原 スランプ付き結果ポスト：「🌐 サイトから取得」を追加（2026-10-13・`04a8daa`）

**正式仕様。巻き戻し禁止。**対象は**【新宿歌舞伎町】【上野本館】【秋葉原】のスランプ付き結果ポスト用の「📈 日付からデータを自動取得」（確定データ）だけ**。
**Cloud 実機で確認済み（2026-10-13・ユーザー承認）。**既存節は削除・圧縮・統合・書き換えしない。

### A. 正式commit

| 項目 | 内容 |
|---|---|
| 正式commit | **`04a8daa802addf941c0c1a1089c0c3cf6fb5c0d0`**（`feat: 3店舗のスランプ結果にサイト取得を追加`・`streamlit_app.py` のみ・+7 / −3） |
| 変更箇所 | 定数 `_SG_FETCH_STORES` / `_SG_HALL_IDS` と、`show_auto_page()` のボタン表示条件1行だけ。新規・削除関数0 |

**`04a8daa` へ reset・revert しない**（正式仕様の根拠commitであって HEAD を戻す意味ではない）。

★「稲毛 … 2系統データ取得（`a51e362`）」節・「新小岩 … slotterguild 確定データ取得対応（`a1d47e9`）」節に書かれた
`_SG_FETCH_STORES` / `_SG_HALL_IDS` の値は**それぞれの commit 時点の記録として正しく、削除・書き換えしない**。
**現在の正式な集合は本節の6店舗（＋「その他」配下は設定ファイル）**である。
新小岩節の「新宿歌舞伎町は SG points 採用不可・上野本館／秋葉原は保留」という判断も**当時の正式記録**であり、
**本節が後発仕様として上書き**する（理由は下記 E の運用前提）。

### B. 店舗別の正式仕様

| 店舗 | 表示するページ | 表示しないページ |
|---|---|---|
| **新宿歌舞伎町** | **スランプ付き結果ポスト用（`page=auto_slump2`）**：🔄 Pisionから取得 ／ 🌐 サイトから取得 | **かぶぱ（`page=auto_slump`）・記事用・ローテ用** |
| **上野本館** | **スランプ付き結果ポスト用（`page=auto_slump`）**：Pision ／ サイト | **非表示中の結果ポスト用（`page=auto`）・ローテ用** |
| **秋葉原** | **スランプ付き結果ポスト用（`page=auto_slump`）**：Pision ／ サイト | **記事用** |

- **取得後は既存の表・スランプ・結果テキスト処理へそのまま流す**（Pision 取得と同じ session_state・同じ下流処理）。
- **秋葉原固有のタイトル型スランプ画像（`_build_slump_title_img()`）等は従来どおり。**
- **Pision 取得は従来どおり残す**（ボタン key `auto_tb_refetch_{store}` も不変）。
- 速報モードは変更しない（slotterguild は確定データのみ）。

### C. 実装要点

```python
_SG_FETCH_STORES = frozenset({"稲毛", "上野新館", "新小岩",
                              "新宿歌舞伎町", "上野本館", "秋葉原"})
# hall_id は slotterguild の店舗一覧（halls.php）で確認した値。
_SG_HALL_IDS = {"稲毛": 566, "上野新館": 570, "新小岩": 573,
                "新宿歌舞伎町": 572, "上野本館": 571, "秋葉原": 568}
...
            elif with_slump and _sg_enabled(store) and not _is_kabupa_pg:
                # ★新宿歌舞伎町のかぶぱ（auto_slump）には出さない（auto_slump2 だけ）。
```

- **ボタン表示を実際に決めているのは `_sg_enabled(store)`（＝`_SG_HALL_IDS` に店舗IDがあるか）と `with_slump`。**
  `_SG_FETCH_STORES` は現在どこからも参照されていないが、既存方針に合わせて3店舗を追加した。
- **★`not _is_kabupa_pg` は必須。**新宿歌舞伎町のかぶぱ（`auto_slump`）も `with_slump=True` のため、
  店舗IDを足すだけではかぶぱにもボタンが出てしまう。
- **新しい取得ロジック・関数は作らない。**既存の `_sg_fetch_excel()` / `_sg_fetch_items()` をそのまま流用する。
- slotterguild の店舗ID（572 / 571 / 568）と Pision の hall_id は**別体系**。混同しない。

### D. 8502 での確認（2026-10-13）

- 3店舗とも **閉店後の本データがそろった 10/11** で、Pision 取得と比較：
  **台番・機種名（変換後）・ゲーム数・BB・RB・AT・差枚が全セル一致、総差枚も一致**
  （新宿歌舞伎町 749台 −65,900／上野本館 375台 −12,800／秋葉原 522台 +144,100）。
- 処理後の**画像（ファイル名・バイト列）と結果テキストが、サイト取得版と Pision 版で3店舗とも完全一致**。
- **スランプグラフ終点は全台一致。**点の取り方が違う台があるため画像の画素差は平均0.16〜0.92%（最大4.3%）だが、
  形・終点・表示差枚は同じ（目視でも確認）。
- 既存のサイト取得店舗（新小岩・稲毛・上野新館・プレサス飯田橋）と、結果ポスト用・記事用・ローテ用に非回帰なし。

### E. 運用前提（取得機能は制限しない）

- **slotterguild は営業途中に収集すると途中データが残ることがある**（回転数が Pision 以下になる）。
- **結果用途では、閉店後に本データを再収集済みの slotterguild データを使う。**
- 上野新館 2026/10/10 では、閉店後の再収集で **Pision と 377/377台・全項目一致**したことを確認済み
  （再収集前は310台で回転数が少なく、総差枚は Pision +131,400 に対し slotterguild +13,800 だった）。
- **今回は Pision との自動照合機能は入れていない。**
- slotterguild に未収集の日（例：新宿歌舞伎町 10/12）に押すと「ページ構造が変わった可能性」と表示されるのは**既存挙動**で、今回は変更していない。

### F. Cloud 確認（2026-10-13）

- **Reboot 後に `04a8daa` が反映されたことを確認**（Reboot 前は旧コードのまま「🔄 取得」だけだった）。health は 200 `ok`。
- **新宿歌舞伎町 10/11：749台取得・プレビュー28枚・エラー0**
- **上野本館 10/12：375台取得・プレビュー14枚・エラー0**
- **秋葉原 10/12：522台取得・プレビュー23枚・エラー0**（タイトル型スランプ画像も正常）
- 新宿歌舞伎町のかぶぱ・記事用・ローテ用、上野本館の非表示中の結果ポスト用・ローテ用、秋葉原の記事用には**サイト取得が出ない**。
- **新小岩・稲毛・上野新館・プレサス飯田橋の既存サイト取得表示に非回帰なし**（これらの店舗で取得ボタンを押す確認は Cloud では行っていない）。
- **PC では2ボタン横並び（各812×40px）、390px相当では縦並び（各344×40px）**。横スクロール・文字切れなし。

### G. ★結果テキストの確認範囲（誤記しないこと）

- **結果テキストは Cloud では確認していない。**結果テキストは⑧本番の実行時にしか出ず、⑧は本番処理になるため Cloud では押していない。
- **8502 では3店舗とも、サイト取得版と Pision 版の結果テキストが完全一致することを確認済み。**
- **「Cloud で結果テキスト確認済み」と書かない。**

### H. 禁止事項

1. **新宿歌舞伎町のかぶぱ（`auto_slump`）へサイト取得を出さない**（`not _is_kabupa_pg` を外さない）
2. **記事用・ローテ用・通常の結果ポスト用へ出さない**（`with_slump` の条件を外さない）
3. **店舗IDを推測で追加しない**（slotterguild の店舗一覧で確認した値だけ）／Pision の hall_id と混同しない
4. **新しい取得ロジック・別の保存先を作らない**（既存の取得処理と session_state を流用する）
5. **Pision 取得ボタンを消さない／key を変えない**
6. **秋葉原のタイトル型スランプ・各店舗の既存処理を本仕様を理由に変えない**
7. **途中データの日を結果用途に使わない**（閉店後の本データを再収集してから使う）
8. **結果テキストを Cloud で確認済みと記録しない**
9. `wrt_machines.json` の既存差分、未追跡ファイル、stash、アプリ自動commit履歴を保全する。
   `git add .` / `git add -A` / reset / restore / clean / stash操作 / rebase / 通常merge / revert / force push は禁止

<!-- VERBATIM-END id=S26047 -->

<!-- VERBATIM-BEGIN id=S26220 src=CLAUDE.md@fde5030 lines=26220-26308 sha256=1a55d9070330aae7df6f2c08faeb1680138f6f57feaa9823bacc74d2070d13db -->
## 【正式仕様】新宿歌舞伎町 スランプ付き結果ポスト用：初期チェック状態をCloudとローカルで一致（2026-10-13・`3e8a051`）

**正式仕様。巻き戻し禁止。**対象は**【新宿歌舞伎町】スランプ付き結果ポスト用（`page=auto_slump2`）の初期チェック状態だけ**。
**Cloud 実機で確認済み（2026-10-13・ユーザー承認）。**既存節は削除・圧縮・統合・書き換えしない。

### A. 正式commit

| 項目 | 内容 |
|---|---|
| 正式commit | **`3e8a05110bb1c9c679eda39edf39cb96a765f4cd`**（`fix: 新宿歌舞伎町の初期チェック状態を修正`） |
| 変更 | **保存データ2行だけ**（`article_shared_inputs.json` 1行・`store_settings/新宿歌舞伎町.json` 1行）。**コード変更なし** |

**`3e8a051` へ reset・revert しない**（正式仕様の根拠commitであって HEAD を戻す意味ではない）。

### B. 正しい初期状態

| 項目 | 正しい初期状態 |
|---|---|
| **⑤ オススメ機種ピックアップ** | **OFF** |
| **② 個別画像「下記の条件で『ジャグラーシリーズ優秀台』を自動抽出」** | **`+1,000枚以上`** |

### C. 原因（コード不具合ではない）

Cloud とローカルで参照している**保存ファイルの内容が違っていた**。

| 項目 | ファイル | Cloud／GitHub HEAD版 | ローカル作業ツリー版 |
|---|---|---|---|
| ⑤ | `store_settings/新宿歌舞伎町.json` の `rec_enabled` | **true** | **false** |
| ② | `article_shared_inputs.json` の `jug_extra_auto_slump2` | **"なし"** | **"+1,000枚以上"** |

- `rec_enabled: true` は 10/12 23:28 のローカル自動commit `6e585e5` で GitHub に入り、ローカルは false に戻したまま push されていなかった。
- `"なし"` は 10/11 03:02 の Cloud 自動commit `87f25dc` で GitHub に入り、ローカルは +1,000枚以上 に戻したまま push されていなかった。
- **`auto_page_inputs.json` はこの2項目に関係しない。**

### D. 値の決まり方

**⑤**
- `_init_recommended_settings()` が `store_settings/新宿歌舞伎町.json` の `rec_enabled` を `rec_enabled_{店舗}` の初期値として読む。
- **保存値がある場合、コード上のデフォルト False より保存値が優先される。**
- **データ取得後の処理で⑤を書き換えることはない**（seed は session_state にキーが無いときだけ）。
- `store_settings` には Cloud↔GitHub の同期経路が無いため、Cloud は**最後の Reboot 時点の HEAD 版**を読む。

**②**
- **`_jug_auto_mem_resolve()` が描画のたびに表示値を決める**。
- 優先順は **`article_shared_inputs.json` の記憶値 → 日付保存値（「なし」以外）→ `+1,000枚以上`**。
- **記憶値が `"なし"` の場合も有効値として採用されるため、コード初期値 `+1,000枚以上` には戻らない。**
- `article_shared_inputs.json` は `_GH_SYNC_FILES` の対象で、Cloud はセッション開始時に GitHub の最新を取り込む。

### E. 正式修正（GitHub上の保存データをローカルの正しい状態へ合わせた）

変更は2行だけ：

1. `article_shared_inputs.json`：`jug_extra_auto_slump2` を `"なし"` → **`"+1,000枚以上"`**
2. `store_settings/新宿歌舞伎町.json`：`rec_enabled` を `true` → **`false`**

**★重要**
- ローカル作業ツリーの `store_settings/新宿歌舞伎町.json` には、**東京喰種・マギレコ・モンキーターンV 等の10/12テスト用⑤設定が未コミットで存在する**。
- **そのファイルを丸ごと commit せず、HEAD 版を基準に `rec_enabled` だけを false へ変えた内容を Git へ登録した**
  （作業ツリーのファイルには触れていない）。
- **テスト用⑤設定は正式commitへ含めていない。**

### F. Cloud確認（2026-10-13）

Reboot 後、新宿歌舞伎町・スランプ付き結果ポスト用で **10/12 の Pision 確定データ 749台**を取得。

- **⑤ オススメ機種ピックアップ：OFF**
- ②は「個別画像も生成する」を ON にした際に表示され、**`+1,000枚以上` が選択**されていることを確認。確認後「個別画像も生成する」は OFF へ戻した。
- **再読み込み・新しいセッションでも⑤は OFF。**
- ②は **GitHub 上の `article_shared_inputs.json` の `+1,000枚以上` を毎回読む**ことを確認。

### G. 他店舗への影響

今回の変更は新宿歌舞伎町専用。Cloud で以下も確認し、非回帰なし：

| 店舗 | Cloud の⑤ | 設定（HEAD版） |
|---|---|---|
| 新小岩 | ON | true |
| 上野本館 | ON | true |
| 稲毛 | OFF | false |

### H. 禁止事項・保全

1. ⑤・②の初期状態をコードの変更で合わせようとしない（原因は保存データ）
2. `store_settings/新宿歌舞伎町.json` を丸ごと commit しない／10/12テスト用⑤設定を commit しない
3. Cloud の画面で⑤を切り替えて直そうとしない（`store_settings` はコンテナ内にしか残らず Reboot で消える）
4. `_init_recommended_settings()` / `_jug_auto_mem_resolve()` の優先順を本件を理由に変えない
5. `auto_page_inputs.json`・`store_settings/新宿歌舞伎町.json`（テスト用⑤設定）・`wrt_machines.json` の既存差分、未追跡4件、stash 5件、
   アプリ自動commit履歴を保全する。`git add .` / `git add -A` / reset / restore / clean / stash操作 / rebase / merge / revert / force push は禁止

<!-- VERBATIM-END id=S26220 -->


---

## 【参照】モグ玄・新宿歌舞伎町 スランプ付き結果ポスト用は新宿歌舞伎町 auto_slump2 と同じ（2026-10-29・`1526531`）

モグ玄・新宿歌舞伎町の 📈スランプ付き結果ポスト用は、既存新宿歌舞伎町 auto_slump2 の仕様（本ファイルの新宿歌舞伎町各節・slotterguild hall_id 572 を含む）をそのまま使う。
データ取得元だけ `_data_store()` で新宿歌舞伎町を共有し、保存・出力は店舗名で分離。スランプ固有デザインは新宿歌舞伎町仕様のまま（後発指示で変更予定）。
正式仕様の本文は [top_ui_tools.md](top_ui_tools.md) の「トップに「モグ玄・新宿歌舞伎町」を追加」節。

---

## 【参照】モグ玄・新宿歌舞伎町 スランプ付き結果ポスト用のスランプは横長カード・1行7台（2026-10-30・`e234268`）

主記録は `result_images.md` の「【正式仕様】モグ玄・新宿歌舞伎町 スランプ付き結果ポスト用：横長スランプカード・1行7台・+5,000/-2,000固定レンジ（2026-10-30・`e234268`）」。`page == "auto_slump2"` かつ `store == "モグ玄・新宿歌舞伎町"` のときだけ適用する。新宿歌舞伎町の auto_slump2 は従来の淡紫カードのまま。

---

## 【参照】モグ玄・新宿歌舞伎町 スランプ付き結果ポスト用は3列台番一覧＋スランプ一覧へ分離（2026-10-30・`799dc89`／先行 `075746a`）

主記録は `result_images.md` の「【正式仕様】モグ玄・新宿歌舞伎町 スランプ付き結果ポスト用：3列台番一覧＋優秀機種/高配分スランプ一覧へ分離（2026-10-30・`799dc89`／先行 `075746a`）」。`page == "auto_slump2"` かつ `store == "モグ玄・新宿歌舞伎町"` の通常経路だけに適用する。統合するカテゴリ（優秀機種・高配分・並び・末尾・⑤・単品）の個別同居画像は出さず、ジャグラー等は従来どおり出す。新宿歌舞伎町本体とモグ玄・新大久保は変更しない。

---

## 【参照】モグ玄・新宿歌舞伎町 スランプ付き結果ポスト用は紫系表画像を全廃し台番一覧＋スランプ一覧の2枚へ（2026-10-30・`be71e60`／先行 `3d4ad38`）

主記録は `result_images.md` の「【正式仕様】モグ玄・新宿歌舞伎町 スランプ付き結果ポスト用：紫系表画像を全廃し、通常／manualとも台番一覧＋スランプ一覧へ統合（2026-10-30・`be71e60`／先行 `3d4ad38`）」。`page == "auto_slump2"` かつ `store == "モグ玄・新宿歌舞伎町"` のときだけ適用し、🔍・🔄・⑧・📝・⑧📝のすべてで紫系の表画像を作らない。ジャグラーも台番一覧＋スランプ一覧へ統合し、🎯・画像チェックは出さない。結果テキストの内容は変えない。新宿歌舞伎町本体とモグ玄・新大久保は変更しない。

---

## 【参照】モグ玄・新宿歌舞伎町 台番一覧の列仕掛けは1入力＝1かたまりで分断しない（2026-10-30・`5fe0082`）

主記録は `result_images.md` の「【正式仕様・後発訂正】モグ玄・新宿歌舞伎町 台番一覧：列仕掛けは1入力単位のまとまりを維持し、列境界で分断しない（2026-10-30・`5fe0082`）」。be71e60 の記録のうち「列は1台ずつ配置」の部分だけを訂正する。ブロック順と追加ブロック（②範囲・個別ピック等＝1台ずつ）は変わらない。

---

## 【参照】モグ玄・新宿歌舞伎町 台番一覧／スランプ一覧の表示整理（2026-10-30・`d55976d`）

主記録は `result_images.md` の「【正式仕様】モグ玄・新宿歌舞伎町 台番一覧／スランプ一覧：タイトル・分類帯・カード文字・グラフ領域・注記の表示整理（2026-10-30・`d55976d`）」。表示とレイアウトだけの変更で、判定・対象台・集計・結果テキスト・cleanup・ファイル名は変わらない。

---

## 【参照】モグ玄・新大久保／モグ玄・新宿歌舞伎町 台番一覧の文字サイズと機種名～台番の間隔（2026-10-31・`b880b52`／`6e18032`、先行 `3869e29`）

主記録は `result_images.md` の「【正式仕様】モグ玄・新大久保／モグ玄・新宿歌舞伎町 台番一覧：タイトル32px・見出し18px・機種名～台番の間隔58へ調整（2026-10-31・`b880b52`／`6e18032`、先行 `3869e29`）」。台番一覧の見た目だけの変更で、判定・対象台・ブロック順・結果テキスト・cleanup・ファイル名・スランプ一覧は変わらない。

---

## 【参照】モグ玄・新宿歌舞伎町 スランプカードの機種名全文表示・差枚32px/y30・G数は台番一覧と同じ50G丸め値（2026-10-31・`5a612c3`／`5a46bf9`）

主記録は `result_images.md` の「【正式仕様】モグ玄・新宿歌舞伎町 スランプカード：機種名全文表示・差枚表示調整・G数を台番一覧回転数へ統一（2026-10-31・`5a612c3`／`5a46bf9`）」。スランプカードの機種名は実データで「…」0件（差枚は32px・上端y=30）、
G数は台番一覧の回転数と同じ 50G 丸め値（`round_games`）。判定・対象台・台番一覧・結果テキストは変わらない。

---

## 【参照】モグ玄・新宿歌舞伎町 スランプ付き結果ポスト用の⑤オススメ機種（ピンクのバー・自動ON・単品／その他から除外・結果テキストの⑤欄）（2026-10-31・`a3c32c2`／`745f0fd`／`0145d5f`／`21402b6`）

主記録は次の3つ。
- ⑤のバー `#D65A8A`・⑤の機種を単品ピックアップ／その他から除外：`result_images.md` の「【正式仕様】モグ玄・新宿歌舞伎町 スランプ付き結果ポスト用：⑤オススメ機種の見出しバーをピンク・⑤の機種を単品ピックアップ／その他から除外（2026-10-31・`a3c32c2`／`0145d5f`）」
- 結果テキストの⑤欄（⑧・⑧📝・⑤画像の掲載台から作る）：`result_text.md` の「【正式仕様】モグ玄・新宿歌舞伎町 スランプ付き結果ポスト用：⑧・⑧📝の結果テキストへ⑤オススメ機種の欄を⑤画像の掲載台から出す（2026-10-31・`21402b6`）」
- データ取得のたびに⑤をON・機種名は店舗単位で保持：`input_persistence.md` の「【正式仕様】モグ玄・新宿歌舞伎町 スランプ付き結果ポスト用：データ取得のたびに⑤をONで始める（機種名は店舗単位で保存・復元）（2026-10-31・`745f0fd`）」

---

## 【参照】モグ玄・新宿歌舞伎町 スランプ一覧の最大3枚化・対象分類の拡張・段数の均等配分（2026-11-01・`f6ab10d`／`ffadcc9`）

主記録は `result_images.md` の「【正式仕様・後発】モグ玄・新宿歌舞伎町 スランプ一覧：最大3枚へ分割し、総段数を均等配分（2026-11-01・`f6ab10d`／`ffadcc9`）」。スランプ一覧は単品ピックアップ以外の全分類のプラス台を、
総段数÷6（切り上げ・最大3枚）の枚数へ段数を均等に配って出す（台番一覧と合わせて最大4枚）。台番一覧・結果テキストは変わらない。

---

## 【参照】モグ玄・新大久保 ②個別「優秀台」の2台設置機種を結果文へ・台番一覧タイトルの半角スペース（2026-11-01・`84e4994`）

主記録は `result_text.md` の「【正式仕様・後発】モグ玄・新大久保：②個別「優秀台」の2台設置機種をはにぃポスト結果文へ反映（2026-11-01・`84e4994`）」と `result_images.md` の「【正式仕様・後発】モグ玄・新大久保 📝・⑧📝の台番一覧タイトルを「M/D はにぃポスト結果考察」へ（日付の後に半角スペース）（2026-11-01・`84e4994`）」。
モグ玄・新大久保だけ、②個別「優秀台」（`is_yushu`）は (1/2台) でもはにぃポスト結果文に出す。自動高配分の降格は従来どおり。

---

## 【参照】モグ玄・新宿歌舞伎町 スランプ一覧の単品追加・タイトルバー81px／42px・複数枚①②③・右下署名廃止（2026-11-01・`b671ec2`／`03c86d8`）

主記録は `result_images.md` の「【正式仕様・後発】モグ玄・新宿歌舞伎町：スランプ一覧の単品追加・タイトルバー拡大・複数枚番号・右下署名廃止（2026-11-01・`b671ec2`／`03c86d8`）」。スランプ一覧は台番一覧に載った単品ピックアップのプラス台も最後に載せ、タイトルバー81px・文字42px、
複数枚はスランプ①②③（1枚は番号なし）、右下の署名「モグ玄」は出さない（下余白34pxは維持）。

---

## 【参照】モグ玄・新宿歌舞伎町 スランプ付き結果ポスト用は専用結果テキスト（☆優秀・🔴高配分・♦並び・🟨末尾・他単品多数・総差／平均／勝率）（2026-11-01・`1ceb716`）

主記録は `result_text.md` の「【正式仕様・後発】モグ玄・新宿歌舞伎町：スランプ付き結果ポスト用の専用結果テキスト（2026-11-01・`1ceb716`）」。`1ceb716` 以降、この店舗の結果テキストは専用の固定構成（共通形式・⑤欄・その他の優秀台は出さない）。画像は不変。

---

## 【参照】モグ玄・新宿歌舞伎町 専用結果テキストの新形式（かぶぱ考察・〇名前　平均　勝/台・1並び1行・並び平均統一）（2026-11-01・`4d0efc5`／`84d3a08`）

主記録は `result_text.md` の「【正式仕様・後発】モグ玄・新宿歌舞伎町：かぶぱ考察・〇形式・1並び1行・並び平均統一（2026-11-01・`4d0efc5`／`84d3a08`）」。`4d0efc5` 以降、🎯かぶぱポスト結果考察＋`・`×5、〇名前　平均　勝/台、♦並びは1並び1行（`ban_range`）、
総差枚／平均差枚の表記。`84d3a08` で並び平均を台番一覧と同じ差枚から再計算し、⑧と⑧📝で一致。画像は不変。

---

## 【参照】モグ玄・新宿歌舞伎町 台番一覧／スランプ一覧の優秀機種・高配分・ジャグラーは機種ごとの塊（2026-11-04・`1db157a`）

主記録は `result_images.md` の「【正式仕様・後発】モグ玄・新宿歌舞伎町 台番一覧／スランプ一覧：優秀機種・高配分・ジャグラーを機種ごとの塊にまとめる（2026-11-04・`1db157a`）」。`1db157a` 以降、この店舗の台番一覧・スランプ一覧の優秀機種・高配分・ジャグラーは、同じ機種を1つの塊にまとめる（機種の順＝台番昇順で最初に出た順・機種内は台番昇順）。対象台・他ブロック・他店舗は不変。

---

## 【正式仕様・後発】モグ玄・新宿歌舞伎町 スランプ付き結果ポスト用：②④⑤⑥の入力欄整理と④プレビュー後の値保持（2026-11-04・`3aa1155`／`5db7fd2`／`07777a9`／`b24554a`）

**正式仕様（後発）。** 対象は **モグ玄・新宿歌舞伎町 × スランプ付き結果ポスト用（auto_slump2）の入力欄**だけ。
判定は `show_auto_page()` 内の `_mk_ui = with_slump and _mogu_kabu_slump_on()`（page=auto_slump2 × store=モグ玄・新宿歌舞伎町）。
本ファイル「新宿歌舞伎町・3系統分離」④表（VERBATIM・新宿歌舞伎町 auto_slump2）と「ジャグラー／その他優秀台の自動抽出閾値をページ別に記憶・復元」節B の記載は、
**モグ玄・新宿歌舞伎町に限り**本節で後から上書きする（既存本文は変更しない。新宿歌舞伎町本体は既存本文のまま）。
⑤の自動ONの訂正は `input_persistence.md` の「【正式仕様・後発訂正】モグ玄・新宿歌舞伎町 スランプ付き結果ポスト用：⑤は常にON（745f0fdのOFF尊重は適用外）・⑧の⑤保存はブロック1の6欄だけ（2026-11-04・`3aa1155`／`5db7fd2`）」。

| commit | 内容 |
|---|---|
| **`3aa1155`** | **`モグ玄・新宿歌舞伎町 スランプ付き：②④⑤⑥の入力欄を整理（②常時表示・④3択・⑤機種名6個・⑥その他に単品/ジャグラー閾値とバラエティ）`（`streamlit_app.py` のみ）** |
| **`5db7fd2`** | **`⑧の⑤保存処理をブロック1・6欄に合わせ、IndexErrorを修正（非表示の保存値は変えない）`（`streamlit_app.py` のみ）** |
| **`07777a9`** | **`④末尾プレビュー後にジャグラー末尾の入力値が消えて空で保存される不具合を修正`（`streamlit_app.py` のみ）** |
| **`b24554a`** | **`④末尾プレビュー後に⑥バラエティの台番テキストが消えて空で保存される不具合を修正`（`streamlit_app.py` のみ）** |

### A. ②個別画像

- 「個別画像も生成する」のチェック欄は出さず、常にON。全台／優秀台の機種名入力欄を常に表示（枠数・「▼ ページを広げる」は従来どおり）
- 説明文（caption）は表示しない
- 「個別機種の優秀台ピックアップ」は表示しない。`_collect_kojin_pick()` は保存値が残っていても使わない（prefix なしの呼び出しだけ）
- 「その他の優秀台ピックアップ」の入力欄は表示しない。**閾値だけ⑥「単品ピックアップ」へ移す**
- 非表示になったその他の優秀台のタイトル・台番テキストの保存値は生成に使わない（`sonota_extra_title` / `sonota_extra_text` を空として扱う）

### B. ④末尾画像

- 通常末尾・ジャグラー末尾とも **全台／プラス台／優秀台 の3択**
- 表示上の「（ピンクバー付き）」表記を出さない（`_mk_mode_label()`）。内部値は `プラス台（ピンクバー付き）` / `優秀台（ピンクバー付き）` のままで、処理は従来のピンクバー付きと同じ
- 保存値が「〜（ピンクバーなし）」の場合は、既存コードの読み替え（session_state 上で「〜（ピンクバー付き）」へ置き換え）に従う
- ④の末尾プレビュー（`st.rerun()`）の後も、ジャグラー末尾のON（`jug_sue_enabled`）・番号1〜3（`jug_sue_tail_input_1〜3`）・モード（`jug_sue_mode`）を保持する（`07777a9`）

### C. ⑤オススメ機種

- 常にON（チェック欄なし）。太字「オススメ機種」＋機種名入力6欄（3列×2行）
- 生成に使うのは **ブロック1だけ**。ブロック1の保存済みタイトル（`rec_title_1`）・抽出条件（`rec_f_1`）を使う
- タイトル・抽出条件・7〜9欄・ブロック2〜6は表示しない。非表示の保存値は消さない
- ⑧のまとめ保存は `recommended_machines_1` の0〜5欄だけを更新し、9欄の配列構造を維持する（タイトル・抽出条件・ブロック2〜6は変えない）（`5db7fd2`）
- ⑤のピンクのバー・単品／その他からの除外（`a3c32c2`／`0145d5f`）は従来どおり

### D. ⑥その他（結果テキスト素材メモを置き換え）

- この対象では「結果テキスト素材メモ」を出さず、⑥「その他」を表示する
- **単品ピックアップ**：+1,000枚以上／+2,000枚以上／+3,000枚以上（内部は従来の「その他の優秀台」閾値 `sonota_extra_auto_*`・`_SONOTA_AUTO_OPTS`）
- **ジャグラーの優秀台**：同じ3択（`_MOGU_JUG_AUTO_OPTS`＝なし／+1,000／+2,000／+3,000。「優秀台」の選択肢はない）
- 2つはそれぞれ独立した単一選択（1つONにすると同じ行の他は外れる）。全部OFFは「なし」
- 記憶先・保存方式は既存のまま（`article_shared_inputs.json` の `jug_extra_auto_slump2` / `sonota_extra_auto_slump2`・店舗単位・`_save_jug_auto_mem()`）
- 選択肢にない保存値は既存コードの既定値へ変換する（`_jug_auto_mem_resolve()` の順で +1,000枚以上、画面の値が選択肢外なら「なし」）
- **バラエティの優秀台**：台番テキスト入力（`variety_range_{店舗}`）。既存のバラエティ台番抽出を使い、モードは全台。空欄なら生成しない
- 従来の「バラエティ画像」節はこの対象では出さない
- ④の末尾プレビュー後も台番テキストを保持する（`b24554a`）

### E. 不具合修正

- `5db7fd2`：⑧開始時の⑤保存（従来の6ブロックのループ）で起きていた IndexError を解消
- `07777a9`：④プレビュー後にジャグラー末尾の入力が消えて空で保存される不具合を防止（`st.rerun()` の前に値を session_state へ入れ直す）
- `b24554a`：④プレビュー後にバラエティ台番テキストが消えて空で保存される不具合を防止（同じ入れ直しの対象に `variety_range_{店舗}` を追加）

### F. 適用範囲

- モグ玄・新宿歌舞伎町のスランプ付き結果ポスト用（`_mk_ui`）だけ
- `1db157a` の機種ごとの塊（台番一覧／スランプ一覧）は維持
- 新宿歌舞伎町本体（auto_slump2・かぶぱ）・他店舗・記事用・WordPress・通常結果ポスト用は従来仕様のまま

### G. 検証履歴

- 8501：画面閲覧のみ・health 正常
- 8502：11/3 実データで⑧・⑧📝の生成に成功
- PC 1024px／スマホ 390px で横スクロールなし
- ユーザーが画面を確認し、問題なしと回答
- **Cloud は未Reboot・未確認**

---

## 【参照】モグ玄・新宿歌舞伎町 スランプ付き結果ポスト用：ブロック順・(優秀台)見出し・並びの塊・末尾見出しの出し分け・スランプ全台表示・クリアでモード解除・店名（2026-11-04・`5886573`／`f4aaa6b`／`0cafb26`／`b74be14`／`2ad5f79`）

主記録は次のとおり（いずれも `page=auto_slump2` × モグ玄・新宿歌舞伎町だけ。新宿歌舞伎町本体・他店舗は対象外）。
- ブロック順・(優秀台)見出し・並びの塊：`result_images.md` の「【正式仕様・後発】モグ玄・新宿歌舞伎町 台番一覧／スランプ一覧：ブロック順の変更・見出しに(優秀台)・並びを機種ごとの塊に（2026-11-04・`5886573`）」
- 末尾・ジャグラー末尾の見出しの出し分け（全台は(優秀台)なし）：`result_images.md` の「【正式仕様・後発】モグ玄・新宿歌舞伎町 台番一覧／スランプ一覧：末尾・ジャグラー末尾の見出しの(優秀台)を④のモードで出し分け（2026-11-04・`f4aaa6b`）」
- スランプ一覧の優秀機種・通常末尾の全台モードは全台表示：`result_images.md` の「【正式仕様・後発】モグ玄・新宿歌舞伎町 スランプ一覧：優秀機種と通常末尾の全台モードはマイナス・±0も含む全台表示（2026-11-04・`0cafb26`）」
- 「🔄 プレビューをクリア」で記入部分のみモードを解除：`result_extraction.md` の「【正式仕様・後発訂正】モグ玄・新宿歌舞伎町 スランプ付き：「🔄 プレビューをクリア」で📝の記入部分のみモードを解除し、クリア後の⑧を通常処理へ（2026-11-04・`b74be14`）」
- 結果テキストの店名「【 エスパス 新宿 歌舞伎 町 】」：`result_text.md` の「【正式仕様・後発訂正】モグ玄・新宿歌舞伎町 スランプ付き結果ポスト用：結果テキストの店名を「【 エスパス 新宿 歌舞伎 町 】」へ（2026-11-04・`2ad5f79`）」

---

## 【正式仕様・後発】モグ玄・新宿歌舞伎町 スランプ付き結果ポスト用：⑥その他に「4Fの優秀台」を追加（2026-11-27・`80f5524`）

**正式仕様。**対象は **`page=auto_slump2` × モグ玄・新宿歌舞伎町（`_mk_ui`／`_mogu_kabu_slump_on()`）だけ**。上の「②④⑤⑥の入力欄整理」節 D（⑥その他）に項目を1つ足す後発。既存の単品ピックアップ・ジャグラーの優秀台・バラエティの優秀台は変えない。

### A. ⑥その他の表示順と入力
1. 単品ピックアップ
2. ジャグラーの優秀台
3. **4Fの優秀台**（新規）：見出し「4Fの優秀台」＋台番テキスト欄（バラエティと同じ「台番を含むテキストをそのまま貼り付け」）
4. バラエティの優秀台

- 台番の読み取りは `parse_ranges()`（バラエティと同じ）。表形式（「台番 機種名 数値…」が2行以上）を貼ったときは各行の先頭の台番も拾う（`parse_ranges()` は表形式だと並び用に連番2台以上だけを返すため）。入力順・重複なし
- 保存キー `f4_range_{店舗}`（`_mogu_kabu_f4_key()`）。`_auto_input_keys()` に追加＝**Excel（日付）単位で `auto_page_inputs.json` に保存**。同じ日の再取得で復元、別の日は空欄で始まる（バラエティと同じ扱い・店舗単位の永続ファイルは使わない）
- `st.rerun()` 直前の入れ直し（④末尾プレビュー後・データ取得失敗時）にも追加（`b24554a` のバラエティと同じ）

### B. 抽出・並び（`_mogu_kabu_f4_rows()`）
- **差枚プラスの台だけ**（±0・マイナスは載せない）
- **差枚の多い順・同値は入力順**
- 差枚は補正後（🔍・⑧は pipeline の補正後 df、⑧📝は補正後 df／結果テキストは総差枚と同じ `diff_raw`）
- 空欄・対象外の page／店舗では常に空

### C. 台番一覧・スランプ一覧（🔍・⑧・📝・⑧📝共通の `_mogu_kabu_lists()`）
- 独立ブロック「4Fの優秀台」を追加（種別 extra）。**見出し色はバラエティと同じ `#5A6B8C`**。見出しに「優秀台」を含むので「(優秀台)」は付けない
- ブロック順：…⑤ → ジャグラー → **4Fの優秀台** → バラエティ → その他の追加 → 単品
- ブロック内は B の順（台番昇順ではない）。スランプ一覧も同じ順
- **単独の画像は作らない**（紫系表画像の全廃 `be71e60` のまま）。4Fの台は単品の自動補充から外れる（バラエティと同じ）

### D. 結果テキスト（`_mogu_kabu_report_text()`・⑧／⑧📝共通）
- 🟨末尾の後（「他単品多数」の前）に出す。B の順

```
4Fの優秀台
・【1403】ToLOVEるトランス→+11,950枚
・【1406】喰霊零Re→+3,950枚
（空行）
```

- 機種名は台番一覧と同じ df の機種名、差枚は `_fmt_diff()`（+N,NNN枚）
- `_mogu_kabu_report_text()` に `store_name` 引数を追加し、`generate_report_text()` から渡す

### E. 4Fが空欄のとき
- 台番一覧・スランプ一覧のブロック、結果テキストの見出しとも出さない＝従来どおり

### F. 適用範囲
- 変わるのは `page=auto_slump2` × モグ玄・新宿歌舞伎町だけ。他店舗では欄を描かず値も入らない
- 通常結果ポスト・他店舗のスランプ付き・新宿歌舞伎町本体・記事用・画像サイズ・スランプ結合・他の保存キーは不変

### G. 確認（隔離複製・11/26実データ749台）
- 8523（変更後）：⑥の順が 単品 → ジャグラー → 4F → バラエティ。入力「4F　1309、1304 1314-1315 / 1305番 1403 1406 1408」で 1315（-300）・1408（-1,500）を除外し、1403 +11,950 → 1406 +3,950 → 1314 +1,900 → 1305 +1,900 → 1309 +900 → 1304 +900（同値は入力順）。⑧・⑧📝とも台番一覧・スランプ一覧・結果テキストが同じ順。見出し色 #5A6B8C、順番は 4F → バラエティ
- 保存・復元：auto_page_inputs.json の「20261126_…xlsx」に保存。再読込→同じ日の再取得で復元。11/25 を取得すると4Fは空欄、11/26 に戻すと復元
- ④末尾プレビュー（末尾⑥）後も、4F・バラエティの台番テキスト、単品（+2,000）・ジャグラー（+1,000）の閾値が残り、保存値も残る
- 4F空欄時：8524（変更前 HEAD `a804836`）と同じ入力・同じ手順（🔍→⑧、クリア→📝→⑧📝）で、⑧・⑧📝の `01_台番一覧.png`・`02〜04_スランプ一覧.png`・`1126_結果.txt` が **SHA256 まで全て一致**
- 本体反映コードは複製と一致（出力先の行を除く）。Cloud は未確認

## 【正式仕様・後発訂正】モグ玄・新宿歌舞伎町 スランプ付き結果ポスト用：「4Fの優秀台」の画像ブロックは台番の若い順（結果テキストは差枚の多い順のまま）（2026-11-27・`8c5d62c`）

**正式仕様。**上の `80f5524` 節 C の「ブロック内は B の順（台番昇順ではない）。スランプ一覧も同じ順」を次のとおり上書きする。対象は `page=auto_slump2` × モグ玄・新宿歌舞伎町の「4Fの優秀台」だけ。

- **画像（台番一覧・スランプ一覧の4Fブロック）**：**台番の若い順**（他の追加ブロックと同じ `_ban_list_blocks_from()` の既定の並び）。`_mogu_kabu_lists()` の差枚順への並べ替えを削除した
- **結果テキスト**：従来どおり**差枚の多い順・同値は入力順**（`_mogu_kabu_f4_rows()`／`_mogu_kabu_report_text()` は変更なし）
- 抽出（差枚プラスだけ）・見出し色 #5A6B8C・ブロック位置（ジャグラーとバラエティの間）・空欄時は出さない、は不変
- バラエティの優秀台・単品ピックアップ・ジャグラーの優秀台・末尾ほか既存仕様は不変

### 確認（隔離複製8523・11/26実データ・入力「4F 1309、1304 1314-1315 / 1305番 1403 1406 1408」）
- 1315（-300）・1408（-1,500）は除外
- 台番一覧・スランプ一覧の4Fブロック（⑧・⑧📝とも）：1304 → 1305 → 1309 → 1314 → 1403 → 1406
- 結果テキスト（⑧・⑧📝とも）：1403 +11,950 → 1406 +3,950 → 1314 +1,900 → 1305 +1,900 → 1309 +900 → 1304 +900
- 4F空欄：変更前（HEAD `a804836` の8524出力）と⑧・⑧📝の `01_台番一覧.png`・`02〜04_スランプ一覧.png`・`1126_結果.txt` が SHA256 まで全一致
- 本体反映コードは複製と一致（出力先の行を除く）。Cloud は未確認

## 【正式仕様・後発訂正】モグ玄・新宿歌舞伎町 スランプ付き結果ポスト用：「4Fの優秀台」結果テキストの台番表記を【XXXX番台】に（2026-11-27・`404cb4a`）

**正式仕様。**上の `80f5524` 節 D の結果テキストの行の書式「・【台番】機種名→差枚」を次のとおり上書きする。対象は `page=auto_slump2` × モグ玄・新宿歌舞伎町の「4Fの優秀台」の結果テキストだけ。

```
4Fの優秀台
・【1403番台】ToLOVEるトランス→+11,950枚
・【1406番台】喰霊零Re→+3,950枚
```

- 「番台」は数字の直後、【】の内側に入れる（`_mogu_kabu_report_text()` の4Fの行だけ。共通の台番書式は変えない）
- 差枚の多い順・同値は入力順・差枚プラスだけ・機種名・補正後差枚・見出し「4Fの優秀台」と位置（🟨末尾の後）は不変
- 画像（台番一覧・スランプ一覧の4Fブロックは台番昇順＝`8c5d62c`・台番表記・見出し色 #5A6B8C）は不変
- ⑥その他の並び（単品 → ジャグラー → 4F → バラエティ）・保存キー・入力欄、他の結果テキスト（優秀機種・高配分・列・並び・末尾ほか）・他店舗は不変

### 確認（隔離複製8523・11/26実データ・入力「4F 1309、1304 1314-1315 / 1305番 1403 1406 1408」）
- ⑧・⑧📝とも、修正前（`8c5d62c` 時点の出力）との差は4Fの6行だけ（・【1403番台】ToLOVEるトランス→+11,950枚 → 1406 → 1314 → 1305 → 1309 → 1304）。結果テキスト内の「番台」はこの6か所だけ
- ⑧・⑧📝とも `01_台番一覧.png`・`02〜04_スランプ一覧.png` は修正前と SHA256 一致（4Fブロックは台番昇順のまま）
- 4F空欄：変更前（HEAD `a804836` の8524出力）と⑧・⑧📝の全5ファイルが SHA256 一致
- 本体反映コードは複製と一致（出力先の行を除く）。Cloud は未確認

## 【正式仕様】slotterguild.com 取得の診断ログ（[SG] 行）を追加（2026-12-04・`d3fa4d8`）

**正式仕様。**Cloud で「🌐 サイトから取得」が「サイトへの接続がタイムアウトしました（20秒）。…」で失敗したとき（2026-12-03 秋葉原で発生）、**どちらのGETで・何秒後に・どの種類の例外で止まったか**を Cloud の Manage app ログから判別できるようにする。**診断ログの追加だけで、取得動作は変えていない。**

### A. 対象処理
- `_sg_get()`・`_sg_fetch_excel()`・`_sg_fetch_items()`（slotterguild.com 取得だけ。Pision 確定・速報・その他の通信は対象外）
- 取得順序は従来どおり **① `stage=excel`（`download_dedama_s_excel`）→ ② `stage=items`（`hall_all.php`・スランプ）**。`_sg_get(query, stage, hall_id, date_str)` の追加引数はログ専用（既定値つき）
- 同じ関数を使う全店舗（エスパス6店舗・ウエスタン環七南葛西・SAP北野・プレサス飯田橋など）に同じログが出る。店舗別ロジックは変えていない

### B. 記録形式（`print` で標準出力＝Cloud のログへ）
```
[SG] 2026-12-04 12:31:54.084 JST START stage=excel hall=568 date=2026-12-03 host=slotterguild.com timeout=20
[SG] 2026-12-04 12:31:54.964 JST OK stage=excel hall=568 date=2026-12-03 host=slotterguild.com status=200 elapsed=0.88s bytes=28075 redirects=0
[SG] … JST HTTP_ERROR stage=items … status=403 elapsed=…s bytes=… redirects=0
[SG] … JST ERROR stage=items … type=ReadTimeout cause=ReadTimeoutError elapsed=20.0xs
```
- 日時は JST 明記・ミリ秒まで。`stage`（excel / items）・`hall`（slotterguild の hall_id）・`date`・`host`・`status`・`elapsed`（GET 開始〜応答受信完了の秒数）・`bytes`（レスポンスサイズ）・`redirects`
- 結果は `OK`（200）／`HTTP_ERROR`（200以外）／`ERROR`（例外）
- 例外は**クラス名だけ**：`type=ConnectTimeout`／`type=ReadTimeout`／`type=ConnectionError`／`type=SSLError` など。内側の原因は `cause=`・`reason=` にクラス名だけ添える（例：`cause=MaxRetryError reason=ConnectTimeoutError`）
- ログが無いことを「通信成功／失敗」の証拠として扱わない

### C. 記録しないもの
- URL全体（クエリ文字列）・HTML本文・Excelの内容・保存JSON・Cookie・認証ヘッダー・Secrets・APIキー・個人情報
- 例外メッセージ本文（requests の例外文は URL を含むため出さない）

### D. 変えていないもの
- `_SG_TIMEOUT = 20`・`requests.get(url, timeout=_SG_TIMEOUT)` の取得条件・リトライなし・取得URL・解析処理・画面のエラー文言・日付変更時の自動取得・プレビュー／画像生成／スランプ／X投稿用画像／結果.txt／ZIP
- ログのための追加通信なし（`bytes` は requests が受信済みの本文の長さ）
- ログ出力（`_sg_diag`／`_sg_diag_exc`）の失敗は握り潰し、取得処理は従来どおり続く

### E. 確認（.git なしの隔離複製・本体 `c499282` との比較）
- 実取得（各GET 1回・間隔2秒）：秋葉原568 12/03（522台・差枚合計 +208,700）とウエスタン245 12/01（280台・−2,097）で、修正前と Excel の内容・items（台番・差枚・G数・BB/RB/ART・points）が完全一致。1関数あたりの通信回数は1回のまま
- ConnectTimeout（到達不能アドレス・timeout 2秒）→ `type=ConnectTimeout`、ReadTimeout（応答しないローカルサーバー）→ `type=ReadTimeout`、ConnectionError／SSLError（モック）→ それぞれのクラス名。画面の文言は修正前と一致
- HTTP 403／404／500／503／204（ローカルサーバー）→ `HTTP_ERROR status=…`。画面の文言は修正前と一致
- 全ログに URL・クエリ・認証情報が含まれないことを確認。`print` が例外を出しても従来どおり `_SGError` になる
- Cloud で実際にタイムアウトが再発したときのログはまだ取れていない（未確認）

### F. 禁止事項
1. 診断ログに URL全体・本文・認証情報・例外メッセージ本文を出さない
2. 診断ログの追加を理由にタイムアウト値・リトライ・URL・解析・文言を変えない（変更する場合はログで原因を確認してから別途承認を得る）
3. Pision・速報など別の取得処理へ横展開しない

## 【正式仕様】slotterguild Cloud手動取込（秋葉原・ウエスタン環七南葛西・SAP北野）（2026-12-04・`2b3393c`）

**正式仕様。**Cloud から slotterguild.com へ接続できない（TCP接続が完了せず ConnectTimeout・2026-12-03〜）ため、**ローカルで直接取得したデータを1つのJSONに保存し、Cloud で手動アップロードして読み込む**。取得後の画像生成処理は既存のまま使う。対象は **秋葉原（hall 568）・ウエスタン環七南葛西（245）・SAP北野（597）の3店舗だけ**（`_SG_BUNDLE_STORES`）。スランプ付き結果ポスト用（`with_slump`・かぶぱ以外・速報でない）の⓪「日付からデータを自動取得」だけに出す。

### A. 取込用ファイル（JSON bundle・version 1）
- `format="guild-image-app/slotterguild-bundle"`・`version=1`・`store`・`hall_id`・`date`・`captured_at`（JST・ISO形式）・`source`・`unit_count`・`columns`・`rows`（Excel の行）・`items`（台ごとの `points` ＝スランプ）
- ファイル名：`YYYYMMDD_店舗名_slotterguild.json`
- 作成：`_sg_bundle_build()`／読込：`_sg_bundle_parse()`。読み込んだ内容から作り直した Excel・items は直接取得と同じものになる（往復でバイト一致）

### B. ローカル（8501）
- 従来どおり「🌐 サイトから取得」と日付変更時の自動取得で slotterguild.com から直接取得する（動作は不変）
- 直接取得に成功した後だけ「📦 Cloud取込用ファイルを保存（slotterguild）」（ダウンロードボタン）を出す。保存するのは Excel の行とスランプ points を1つにまとめた JSON
- 「取得方法」ラジオは出さない（`_sg_bundle_manual_avail()` は `_IS_CLOUD` が False なら常に False）

### C. Cloud
- 「📥 Cloud取込用ファイル（slotterguild）を読み込む」（expander）から JSON を選び、**「📥 このファイルを読み込む」ボタンを押したときだけ**①へ入れる（`_sg_bundle_ui()`）
  - ファイルを選んだだけでは読まない（「未読込です。…」を表示）
  - 取込後の再描画（プレビュー・クリア・入力変更など）では読み直さない。読み直すのはボタンを押したときだけ
  - 取込後は、既存の取得結果と同じキャッシュ（`_auto_tb_file_bytes_fix_`・`_auto_tb_rt_items_`・`_auto_tb_src_` など）へ入れる。取得元は「slotterguild.com（取込ファイル）」と表示する
  - 取込済みのときは「取込済み：ファイル名（取得日時 …）」を表示する
  - 対象日の当日に取得したデータは「⚠️ 対象日当日に取得したデータです。営業途中の可能性があります。」と警告する（読込は許可）
- **ウエスタン環七南葛西・SAP北野（日付変更で slotterguild.com へ自動接続する店舗 `_other_sg_auto`）だけ**、「取得方法」ラジオ（`📥 取込ファイル（手動）`／`🌐 サイトから自動取得`）を出す
  - **既定は「📥 取込ファイル（手動）」**。このときは取込欄が最初から開いている
  - 手動のときは**日付を変えても slotterguild.com へ接続しない**（Pision へも問い合わせない）。20秒のタイムアウト待ちが起きない
  - 「🌐 サイトから自動取得」を選ぶと従来どおり（日付変更で直接取得）
  - 「🌐 サイトから取得」ボタンはどちらのモードでも残す。押したときは従来どおり直接取得する（Cloud では接続できなければ20秒で失敗）
- **秋葉原はラジオを出さない**。日付変更は従来どおり Pision、サイト取得はボタンだけ。取込欄は閉じた状態で出す
- 日付を変えると①は空になり、前の日付の取込データは混ざらない
- Pision 取得・サイト直接取得の後は、以前の取込ファイルを再適用しない（アップローダーにファイルが残っていても読まない）

### D. 拒否するファイル（`_SGError` で「❌ …」を表示し、すでに①に入っているデータはそのまま）
- 別の店舗・店舗名にパスを含むもの・slotterguild の店舗ID（hall_id）違い・日付違い
- 空ファイル・壊れたJSON・UTF-8以外・ZIP/xlsx・pickle相当・別形式のJSON・版違い・NaN
- 台数不一致・行の欠落・台番の食い違い・台番の重複
- 差枚などが整数でない（文字列・bool）・points の形式違い・points 過多・列構成違い・取得日時の不正
- 8MB 超・機種名が長すぎるもの

### E. 確認
- 隔離複製（8531）で、単体テスト 53/53（通信なし・不正ファイル25件・営業途中判定・往復バイト一致）
- 3店舗で取込と直接取得を比較し、プレビュー画像のSHA256が一致：秋葉原（12/03）21枚・ウエスタン環七南葛西（12/01）6枚・SAP北野（12/01）2枚
- ⑦の出力を既存の `_make_zip_bytes(output_dir, exclude=_OUT_EXCLUDE)` でZIP化し、中身が出力元とSHA256一致：秋葉原 22ファイル（画像21＋結果.txt）・ウエスタン 7ファイル・SAP北野 3ファイル。`.guild_generated.json`／`.lock` は入らない。別日付・他店舗のファイルは混ざらない。取込と直接取得で全ファイル一致
- 本体反映コードは隔離複製の検証済み版（v2）とファイルSHA256一致。テスト用の Cloud 判定の切り替えは入れていない
- 本体（`2b3393c`）の Cloud で確認（Reboot なし・push 後に新コードを確認）
  - ウエスタン環七南葛西・SAP北野：ラジオが出て既定は手動。日付を 12/01 に変えても接続せず、25〜30秒待ってもタイムアウトの表示なし
  - ファイル選択だけでは「未読込」。ボタンで 280台／124台、取得元「slotterguild.com（取込ファイル）」
  - 秋葉原：ラジオなし。ボタンで 522台
  - 3店舗ともプレビュー画像が隔離複製と SHA256 一致（6・2・21枚）
  - 秋葉原で取込後に「Pisionから取得」→ 取得元 Pision・取込済み表示なし
  - BIGディッパー戸越銀座など他店舗には取込欄・ラジオが出ない。トップの配置は従来どおり
- ローカルは隔離データで本体と同じコード（8532）で確認：3店舗ともラジオなし・直接取得後に保存ボタン・ウエスタン／SAP北野は日付変更で従来どおり自動取得
- Cloud での⑦（ZIP生成）は実行していない（ZIPは隔離複製で確認）

### F. 変えていないもの
- 画像生成（表・パネル・スランプ・液晶・結果.txt・X投稿用・ZIP）・Pision 確定／速報・ローカルの直接取得と日付変更時の自動取得・slotterguild の取得処理（`_sg_get`／`_sg_fetch_excel`／`_sg_fetch_items`・タイムアウト20秒・リトライなし）・通常の①Excelアップロード・他店舗・YG・スロバース・記事用・トップ
- 保存JSONのキー（新しいキーは session_state だけで、`_auto_input_keys` の対象外）
- 既存コードで変えた行は、日付変更時の `_do_sg_fetch = True` を `_do_sg_fetch or not _sg_manual_mode` にした1行だけ（+301／−1）

### G. 禁止事項
1. 取込をファイル選択や再描画で自動実行しない（明示ボタンのときだけ）
2. 店舗・hall_id・日付・形式の検証を緩めない
3. 対象3店舗以外へ広げない（広げる場合は店舗ごとに検証してから別途承認を得る）
4. Cloud の手動モード既定を、承認なしで自動取得へ戻さない

## 【正式仕様・後発】3対象の差枚上乗せ補正を廃止し、画像・結果テキストは Pision の元の差枚で表示する（抽出・判定・並び順は従来のまま）（2026-12-05・`179b0b7`）

対象は **次の page × 店舗の3つだけ**。それ以外（両モグ玄のローテ・新宿歌舞伎町の結果ポスト用／かぶぱ・スランプ付き・他店舗・スロバース・YG）は従来どおり `_pipeline_calc_d` の補正を続ける。

| page | 店舗 | 範囲 |
|---|---|---|
| `auto_slump2` | モグ玄・新宿歌舞伎町 | スランプ付き結果（🔍・📝・⑧・⑧📝） |
| `auto` | モグ玄・新大久保 | 結果ポスト用（🔍・📝・⑧・⑧📝） |
| `auto_article` | 新宿歌舞伎町 | 記事用（⑦・🔄・⑧・WordPress 見出し・記事コメント） |

### A. 表示（Pision の元の差枚）

- 各台の差枚・機種平均・合計（総差枚）・並び平均・列・末尾・ピンクバー・スランプカード・台番一覧・結果テキスト・WordPress 見出し・記事コメントの数値は、すべて元の差枚から計算する。
- 符号・桁区切り・丸め（平均は `int(round())`）・表記は従来のまま。
- 記事用の「⑦／⑧の並び画像・WP 並び見出し・記事コメントの並び平均を補正後差枚に統一」（`e352e08` / `926f2a8`、article_kabukicho.md の後発訂正節 B）は、**この3対象では「Pision の元の差枚で統一」に置き換わる**。⑦・⑧・結果テキスト・WP 見出し・記事コメントが同じ元の差枚の df から作られる。
- 並び・列の画像（`convert_narabi_pil.py`）は、対象では補正式を注入しない（`COL_CALC_D`／`NARABI_CALC_D` が働かない）。対象外は従来と同じ補正式を注入する。
- 1機種・2機種・3機種以上（2×2）の並びパネル、画像レイアウト、ファイル名、枚数は変更しない。

### B. 抽出・判定・並び順（従来の補正後の値のまま）

- 新宿歌舞伎町・新大久保の Pision 元データは差枚が100枚刻み（実データ19ファイルで確認）。100枚刻みなら補正は「そのまま」か「+50」だけで、100の倍数のしきい値（>0・≥0・≥1,000・ジャグラー差枚ボーナス1,000 など）と台ごとの並び順は補正の有無で変わらない（-30,000〜+30,000 を総当たりで確認）。そのため台ごとの抽出・判定は元の差枚で行い、結果は従来と同じ。
- 平均差枚を使う並べ替え・しきい値だけは補正の有無で結果が変わり得るので、項目に判定専用の `_jk`（従来どおり補正した差枚の平均）を持たせて使う。**`_jk` は表示には使わない。**
  - 対象：結果テキストの全台系・高配分・はにぃポスト・モグ玄歌舞伎町の機種順、⑤カテゴリのまとめ順、平均を表示するかの判定（`_result_summary_lines`）、⑦／⑧の全台系・高配分の画像順（NN_ の採番）、記事用「全台データ」の生成（+50）・配置（+150）、記事コメントの機種順・等級（250／150）・プラス判定
  - 対象外の項目には `_jk` が付かないので、対象外の値は従来と同一
- このため、表示上の平均が降順に見えない箇所があり得る（例：12/3 モグ玄・新大久保「キンハナ30 +833」が「戦国乙女5 +850」より上。補正後平均では 867 > 862）。

### C. データ単位の安全装置

- 対象ページで Excel（アップロード／自動取得）を受け取った直後に `_raw_diff_set_source()` が判定する。全台の差枚が **100枚刻み かつ +19,000枚以下** のときだけ元の差枚で生成する（`_raw_diff_on()`）。
- 満たさないデータ（1枚刻みの値・+19,100枚以上を含む）は、抽出結果を従来と同じに保つため、**そのデータだけ従来どおり補正した差枚で生成**し、画面に注意を出す。表示と判定の値を混ぜない。
  - 1枚刻みでは補正で判定が変わる値が395個ある（例：+1〜+4枚・-1〜-45枚は補正後0枚、+980枚は補正後+1,000枚）。+19,100枚以上は補正後19,000枚に丸まり同順位の扱いが変わる。

### D. 実装（`streamlit_app.py`）

- `_RAW_DIFF_PAGE_STORES`・`_raw_diff_target()`・`_raw_diff_set_source()`・`_raw_diff_on()`
- `_pipeline_calc_d()` は入口だけ（対象なら元の差枚・欠損は0）。補正式は `_pipeline_calc_d_base()` へ名前だけ変更（中身は不変）。並びスクリプトへは base のソースを従来の関数名で注入する
- 判定用：`_jk_mean()`・`_jk_of()`・`_jk_val()`・`_jk_or()`

### E. 検証（2026-12-05・隔離複製 8541＝変更前／8542＝変更後）

- 12/4 新宿歌舞伎町：総差枚 +287,450 → **+274,400**（元 Excel 合計と一致）・平均 +384 → +366・641番台 +13,950 → +13,900・132番台 +11,450 → +11,400。記事用⑧の結果テキストの台番差枚は元 Excel と 28／28 一致
- 12/3 モグ玄・新大久保：総差枚 +10,050 → **+5,000**・ジャグラー全体 +11,600 → +10,100
- UI 経路（AppTest・🔍→⑧／📝→⑧📝）：3対象ともファイル名・枚数が一致、結果テキストは数字を伏せると完全一致（行・機種の順番が同じ）、数値だけ変化
- 対象外：新宿歌舞伎町の結果ポスト用（🔍／📝とも 24／24）・スランプ付き 24／24・新大久保 9／9・上野新館 25／25 が SHA256 一致。両モグ玄のローテの差枚は不変
- 境界データ（980・3・19,500・1,990 を混ぜた4種）は安全装置で従来どおりの補正になり、3対象とも変更前と SHA256 一致

## 【正式仕様・後発】3対象の差枚：安全装置を廃止し、どんな差枚でも表示は Pision の元値・判定は従来の補正後の値（2026-12-05・`f973b94`）

上の節（`179b0b7`）の **C. データ単位の安全装置を廃止**し、A・B・D・E の一部を次のとおり上書きする。過去の節は書き換えない。この節が最新。対象（`auto_slump2`×モグ玄・新宿歌舞伎町／`auto`×モグ玄・新大久保／`auto_article`×新宿歌舞伎町）と対象外は変えない。

### A. 表示用＝常に Pision の元の差枚

- 差枚が1枚刻み・しきい値付近・+19,000枚超・マイナス・欠損（0扱い）のどれでも、画像・結果テキスト・WordPress 見出し・記事コメントには元の差枚を出す。980枚・1,990枚・19,500枚もそのまま表示する。補正した値は表示に出さない。
- 各台の差枚、機種平均、総差枚、並び・列・末尾の平均、ピンクバーの総差枚・平均の値は元の差枚から計算する。
- 旧来、補正で同じ値になった台をまとめていた「+3,700枚×2」のような表記は、元の差枚が違えばまとめない。掲載台と順番は変わらない。

### B. 判定用＝従来の補正後の値（表示とは分ける）

- 差枚で決まるものはすべて、従来と同じ補正後の値（`_pipeline_calc_d_base`）で判定する。
  - 抽出、掲載するかどうか、並び順、しきい値（>0・≥0・≥1,000・ジャグラー +1,000／+2,000／+3,000・+5,000・万枚など）。
  - 台数：「N台中M台+」・勝率のプラス台数、+1,000／+3,000／+5,000／万枚オーバーの台数、全台プラス、記事コメントの台数・等級・代表台の選定など。
- 台ごとの判定は `_jd()`（Series）／`_jdv()`（1台）、平均差枚の判定は既存の `_jk`（`_jk_of`／`_jk_val`）を使う。どれも対象外では入力をそのまま返すので、対象外は従来と同一。
- 旧コードでも元の差枚で数えていた箇所はそのまま：記事コメントの並びのプラス台数（`_npdr`／`_art_nami_plus`）と、Pision データ一覧（`_vt_df`）。
- 並び・列の画像（`convert_narabi_pil.py`）は、従来なら補正していた画像（新宿歌舞伎町の記事用の並び・各対象の列）について、新しいフラグ `WIN_JUDGE_CALC_D` でピンクバーの勝ち台数だけを補正後の値で数える。表の差枚・総差枚・平均は元の差枚のまま。既定 False で、対象外は従来と同一。
- 表示上の平均や台の差枚が降順に見えない箇所はあり得る（並び順は補正後の値で決めるため）。上の節の B と同じ。

### C. 廃止したもの

- `_RAW_DIFF_SAFE_CACHE`・`_raw_diff_safe_series()`・`_raw_diff_set_source()` とその呼び出し2か所、画面の注意表示。`_raw_diff_on()` は「page × 店舗が対象なら常に True」になった。

### D. 検証（2026-12-05・隔離複製 8541＝179b0b7 より前／8542＝179b0b7／8543＝この変更）

- 境界データ2種（12/4 新宿歌舞伎町・12/3 新大久保の Excel から作成）
  - A1：プラス台は −20、マイナス台は +15（980・1,980・−1,485 など）、0枚の台は ±3、上位2台を +19,730／+19,480、欠損2台
  - A2：1枚刻みの乱数（±49）、上位2台を +19,999／+19,050、欠損1台
- 3対象とも、変更前（8541）とファイル名・枚数・抽出順・除外が一致。結果テキストと画像内の文字は数字を伏せると同じ並び。違いは値だけで、補正値の混入は0件。
  - 例（A1・モグ玄・新宿歌舞伎町／新宿歌舞伎町 記事用）：スタハナ30 平均 +2,429 → +2,409（7/7 は不変）、ファンキー2 +2,587 → +2,568（35/38 は不変）、総差枚 +17,000 → +16,860
  - 例（A1・モグ玄・新大久保）：総差枚 +37,100 → +30,220・平均差枚 +123 → +100（元 Excel の合計 30,220・302台と一致）
  - +19,000枚超：変更前は「+19,000」に丸めて表示 → 変更後は +19,730／+19,480／+19,999／+19,050 と元値で表示
  - A2 の新宿歌舞伎町 記事用「その他」：変更前の「×N」をまとめず並べても掲載台数は 237／237 で一致。+975枚（補正後 +1,000＝判定で掲載）は元値 +975 で表示
- 通常データ（100枚刻み）：3対象とも `179b0b7`（8542）と全ファイル SHA256 一致
- 対象外（新宿歌舞伎町の結果ポスト用・スランプ付き、新大久保）：通常データでも境界データでも変更前と全ファイル SHA256 一致
- UI 経路（AppTest・🔍→⑧／📝→⑧📝）：3対象とも通常データは `179b0b7` と全ファイル SHA256 一致。境界データ A1・A2 は変更前とファイル名・枚数が一致し、結果テキストは数字を伏せると同じ並び（A2 の記事用は「×N」をまとめない分だけ行数が違い、掲載台数は 252／252・172／172 で一致）。例外0件。対象外（新宿歌舞伎町の結果ポスト用）は変更前と全ファイル SHA256 一致

## 【正式仕様・後発】3対象の各台の差枚の表示に +19,000枚の上限（平均・合計・判定は変えない）（2026-12-05・`80199a2`）

上の節（`f973b94`）の A「どんな差枚でも元値を表示」のうち、**各台の差枚の表示だけ**を次のとおり上書きする。過去の節は書き換えない。この節が最新。対象（`auto_slump2`×モグ玄・新宿歌舞伎町／`auto`×モグ玄・新大久保／`auto_article`×新宿歌舞伎町）と対象外は変えない。

### A. 各台の差枚の表示＝min(Pision の元の差枚, 19,000)

- 例：+18,950 → +18,950、+19,000 → +19,000、+19,480 → +19,000、+19,999 → +19,000、−1,800 → −1,800（マイナス・欠損はそのまま）。
- 従来の補正（+20〜30 の加算・50枚単位の丸め）は使わない。上限だけを掛ける。
- 適用先：表画像の差枚セル（全画像種・`_format_display_cols`）、台番一覧（`draw_ban_list_image`）、スランプカード／スランプグラフの差枚、画面の台一覧（掲載台を選ぶ）、結果テキストの各台の行（`_format_diffs`・各台の「→+N枚」行・4Fの優秀台）、記事コメントの各台の差枚（`_cmt_unit`・事実一覧の最高差枚／代表台）、並び・列の画像の表の差枚（`convert_narabi_pil.py` の新フラグ `DISP_CAP`。本体が対象のときだけ 19000 を書き込み、既定 None＝上限なし）。どの出力先でも同じ台は同じ値になる。
- 上限後に同じ値が並ぶ台は、結果テキストで従来どおり「+19,000枚×N」とまとめる（掲載台・順番は変わらない）。
- 実装：`_RAW_DIFF_DISP_CAP = 19000`・`_cap_disp(v)`（対象外・欠損・数値以外は入力をそのまま返す）。

### B. 変えないもの

- 機種平均差枚・総差枚・並び／列／末尾の平均・ピンクバーの総差枚と平均・ジャグラー全体・WordPress 見出しの台数／平均は、従来どおり Pision の元の差枚から計算する（上限を掛けた値では計算しない）。
- 抽出機種・対象台・勝率・台数判定・掲載順・ファイル名・画像枚数は `f973b94` のまま（判定は従来の補正後の値）。
- 対象外の店舗・ページ、モグ玄2店舗のローテ、他店舗の差枚補正、Pision 取得、画像レイアウト、ZIP 構成、Cloud 自動保存、保存 JSON・layouts.json。

### C. 検証（2026-12-05・隔離複製 8544＝`f973b94`／8543＝この変更）

- 境界データ A3（12/4 新宿歌舞伎町・12/3 新大久保の Excel から作成）：各機種のプラス最大台と5台に1台を +19,001〜+19,999、差枚1〜4位を +19,480／+19,999／+19,000／+18,950、最小を −1,800、欠損1台。
- 関数経路（3対象）：ファイル名・枚数・抽出順・除外が変更前と一致。画像内の文字と結果テキストで変わった数字は「元値 +19,000超 → +19,000」だけ（画像内：モグ玄・新宿歌舞伎町 238／モグ玄・新大久保 124／新宿歌舞伎町 記事用 238 か所）、それ以外の変化0件、+19,000超の各台の値の残り0件。+18,950・−1,800 は変更前と同じ回数で出る。
- 新宿歌舞伎町 記事用の結果テキスト：「+19,593枚、+19,556枚」→「+19,000枚×2」などのまとめで行数が 201 → 185 に変わるが、×N を展開した各台の数字は上限換算で全一致。総差枚 +2,286,709枚・+772,158枚、平均差枚 +3,126枚は変更前と同じ。
- 境界データ A1（`f973b94` の検証用）：変わったのは +19,730／+19,480 → +19,000 だけ。通常データ（100枚刻み）：3対象とも変更前と全ファイル SHA256 一致。
- 対象外（新宿歌舞伎町の結果ポスト用・スランプ付き、新大久保）：A3・A1・通常データとも変更前と全ファイル SHA256 一致。
- UI 経路（AppTest・🔍→⑧／📝→⑧📝・A3）：3対象ともファイル名・枚数が変更前と一致・例外0件。画像内の文字で変わったのは「+19,000超 → +19,000」だけ（残り0件）。結果テキストはモグ玄2店舗で変更前と同じ（各台の行に +19,000超の台なし）、新宿歌舞伎町 記事用は「×N」のまとめで行数が 223 → 207（📝は 132 → 121）に変わるが、×N を展開した各台の数字は上限換算で全一致。対象外（新宿歌舞伎町の結果ポスト用）は変更前と全ファイル SHA256 一致。記事コメントの各台表記（`_cmt_unit`）は +18,950／+19,000／+19,480／+19,999／−1,800 → +18,950／+19,000／+19,000／+19,000／−1,800、平均用の `_cmt_exact` は上限なしを関数単体で確認

---

## 【正式仕様】秋葉原の結果ポストを「パネル＋表・差枚列なし・ピンクバーなし・結果テキスト簡略版」にする（2026-12-25・`44a9666`）

**正式仕様。巻き戻し禁止。**対象は **秋葉原（エスパス秋葉原）の `page=auto_slump` だけ**（ユーザー指示・2026-12-25）。画面の呼び名は「📊 結果ポスト用」（旧「スランプ付き結果ポスト」）。
「アイランド秋葉原」「エスパス秋葉原（スロバース）」は別店舗で対象外。

### ① 設定（コードの `STORE_CONFIG`・4項目は互いに独立）

```python
"秋葉原": {"slump_page": {"result_format": "panel_table", "diff_column": False,
                          "summary_bar": False, "result_text_format": "simple"}},
```

- 意味と値は「その他」のマルハン大山（`_other_stores.json`・`other_yg.md` の result_format／diff_column・summary_bar／result_text_format の3節）と同じ。書かない項目は従来どおり。
- 読み取りは `_other_page_opt(store, key)` の1か所。`page=auto_slump` のときだけ `slump_page` を読む。**記事用（auto_article）・ローテなどほかのページには効かない。**
- `store_settings/秋葉原.json` には書かない（画面が保存する入力値の置き場所のため）。

### ② 処理（マルハン大山の既存処理を再利用）

- パネル＋表・列とバーの削除・簡略版の文章は、すべてマルハン大山と同じ関数を通る。秋葉原専用の描画・文章処理は作らない。
- 従来は表を捨てて「青タイトルバー＋スランプグラフ」（`_build_slump_title_img`）に組み直していた。⑥プレビュー・🔄・⑦の `store == "秋葉原"` の分岐は、パネル＋表のとき通らない（📝は元から共通処理）。設定を外せば従来の画像に戻る。
- スランプグラフの取得・描画はしない。
- ②「個別機種の優秀台ピックアップ」の画像も掲載対象に登録する（`_kojin_man_slump_on`）。

### ③ 秋葉原固有の維持仕様

- 仕掛け・抽出条件・判定条件・機種名・台番・掲載順・差枚の値・内部集計は従来のまま。
- 「その他の優秀台」は `+1,000／+2,000／+3,000枚以上` の3分割のまま。ジャグラー統合画像は作らず、+1,000枚以上の台をその他へ載せる。
- ⑤オススメ機種の欄は秋葉原の画面に無い（追加しない）。

### ④ 結果テキストの正式書式

```
12/4(金)📝結果📝
エスパス秋葉原

💫本日は注目ポイント多数！
💫全台系、並び、優秀台を確認！

👑優秀機種
・無職転生

👑高配分機種
・ヴァルヴレイヴ2

👑並び仕掛け
・SAOII

👑列仕掛け
・ファンキー2+ウルトラミラジャグ+ハピジャグV+ゴージャグ3

👑優秀末尾
・末尾⑤番台

👑バラエティの優秀台
・とある超電磁砲

👑その他の優秀台
・【3143番台】青ブタ
```

- 冒頭（日付・店名・💫のコメント2行）と見出し（👑優秀機種 など）は秋葉原の従来のまま。
- 差枚・平均・台数・店舗全体の集計は出さない。列・並びの複数機種は「+」でつなぐ。バラエティは機種名だけ。その他の優秀台は `・【台番番台】機種名`。
- 画面・`MMDD_結果.txt`・ZIP は同じ文章。

### ⑤ X投稿用画像

- 配置は `秋葉原|…|panel`（📝は `panel_manual`）で別に保存する。**従来の `…|slump` の配置は消さず、上書きもしない。**
- 新形式では、過去に配置した日付でも配置の確定（✅ この配置で確定）が必要。確定して⑦を実行すると `00_X投稿_001.jpg〜` が出る。
- 表の幅が画像ごとに違うため、列の幅へ拡大して左右の白余白をなくす（`_xpost_wide_mode`・パネル＋表のときだけ）。
- 完成プレビューと出力は寸法・配置が同じ。画素の細かな差は JPEG 保存によるもの。

### ⑥ 本番反映後の操作

- 設定はコード側なので push で反映される。**管理者ページの「読み直す」は不要。**8501 と Cloud は開いている画面を F5 で更新する。Reboot・再起動は原則不要。

### ⑦ 確認（.git なしの隔離複製・12/03／12/04 の Pision 確定データ）

- 掲載台は変更前と完全一致し、文章の対象と順番も同じ（違いは④の省略だけ）。画面＝ファイル＝ZIP（⑦・📝とも）。
- マルハン大山（その他経由）・上野本館・新小岩（スランプ付き）は画像・文章とも変更前と完全一致。
- 100店舗×8ページ×入口2通りの設定判定で、変わったのは秋葉原の auto_slump だけ。

### ⑧ 禁止事項

1. 指示のない店舗へ `slump_page` を書かない・4項目を1つの設定にまとめない
2. 秋葉原の3分割・抽出条件をマルハン大山の仕様で置き換えない
3. 記事用・YG用・スロバース用へ広げない
4. 従来の `…|slump` の配置を削除・変換しない

---

## 【正式仕様】渋谷新館の結果ポスト用を「パネル＋表・差枚列なし・ピンクバーなし・渋谷新館固有の簡略版テキスト」にする（2026-12-26・`81367ea`）

**正式仕様。巻き戻し禁止。**対象は **渋谷新館の「⚡ 結果ポスト用」（`page=auto`）だけ**（ユーザー指示・2026-12-25）。

### ① 設定（コードの `STORE_CONFIG`・4項目は互いに独立）

```python
"渋谷新館": {..., "auto_page": {"result_format": "panel_table", "diff_column": False,
                               "summary_bar": False, "result_text_format": "simple_shibuya"}},
```

- 読み取りは `_other_page_opt(store, key)` の1か所。`page=auto` のときだけ `auto_page` を読む。書かない項目・店舗は従来どおり。
- 画像の3項目（result_format／diff_column／summary_bar）はマルハン大山・秋葉原と同じ意味で、同じ処理を通る。
- 結果テキストの `simple_shibuya` は渋谷新館固有。**`simple` とは別の値で、互いに影響しない**（判定は `_result_text_shibuya()`）。

### ② 画像

- 「タイトル＋機種パネル＋表」。差枚数の列・ピンクバーは出さず、余白も残さない。スランプグラフは取得も描画もしない。
- `page=auto` は元はパネル合成を通らない経路なので、`show_auto_page` の `_img_merge`（スランプ付き、またはパネル＋表）で⑥・🔄・📝・⑦の既存の合成処理へ入れる。
- 掲載台が1機種だけの⑤オススメ画像などにも、その機種のパネルを付ける（`_other_apply_panel`・`page=auto` のときだけ。大山・秋葉原の挙動は変えない）。
- ⑦の再実行・🔄でパネルが二重に付かないよう、前回の `NN_` 画像の整理に `page=auto` のパネル＋表も含める。

### ③ `simple_shibuya` の書式（`simple` との違い）

| 部分 | `simple`（大山・秋葉原） | `simple_shibuya`（渋谷新館） |
|---|---|---|
| 冒頭 | 日付・店名・💫2行 | 左に加えて `📮ななこポスト考察📮`・`📍`×7・`✅渋谷ななこのポストからは連日ヒントを確認🧐` まで**すべて従来のまま** |
| 優秀機種〜末尾・その他の優秀台 | 機種名だけ／末尾は対象末尾だけ／`・【台番番台】機種名` | 同じ |
| 📈オススメポスター機種📈・📈週間オススメ機種📈 | なし | **台番を残し、枚数だけを書かない** |
| 【ジャグラーシリーズ】 | なし | 📍の各項目と `・機種名` だけ |
| ⑤のその他の追加枠 | 見出しと `・機種名` | 従来の見出し・機種名・`【台番番台】`（枚数だけを書かない） |
| ④素材メモ | 従来どおり | 台番・機種名・手入力の本文はそのまま、自動で付く枚数だけを書かない |

- 日付付きの集計見出し（`📈12/24の結果📈`）から下は出さない（どの日付でも）。
- セクションの順番・区分・掲載条件・掲載順は従来のまま。【ジャグラーシリーズ】は📍を全部並べた後に機種名を並べる現行の形で、同じ機種名は1行だけ。
- 台番がない枠へ台番を足さない。`📌2F／📌3F` の見出し・台のデータがないときの「（データなし）」もそのまま。
- 画面・`MMDD_結果.txt`・ZIP は同じ文章（📝も同じ書式）。

```
📈オススメポスター機種📈
【東京喰種】
【2078番台】
【2079番台】

📈週間オススメ機種📈
📌2F週間オススメ機種
📌3F週間オススメ機種
・SAOII
【3117番台】

【ジャグラーシリーズ】
📍まろ吉、ベコたん、コンたろ(列!?)
📍ガールズ2人(高配分◎!?)
・ファンキー2
・ネオアイム

👑その他の優秀台
・【3064番台】Vivy
```

### ④ X投稿用画像

- 配置は `渋谷新館|…|panel`（📝は `panel_manual`）で別に保存する。**従来の `…|auto` の配置は消さず、上書きもしない。**
- 過去の日付を新形式で出し直すときは、🧩エディターで「✅ この配置で確定」を押し直す。
- 列の幅へ拡大して左右の白余白をなくす処理は、結果ポスト用の従来のもの。

### ⑤ 適用対象外

渋谷新館の記事用（auto_article）・ローテ・その他のページ、他店舗、マルハン大山・秋葉原（従来の正式仕様のまま）、YG用・スロバース用。差枚の値・抽出条件・内部集計・画面の入力内容と保存先は変えない。

### ⑥ 本番反映後の操作

コード側の設定なので push で反映される。8501 と Cloud は開いている画面を F5 で更新する。**管理者ページの「読み直す」は不要。Reboot・再起動も原則不要。**

### ⑦ 確認（.git なしの隔離複製・12/24 の Pision 確定データ）

- 文章は変更前と対象・台番・順番が同じ（違いは③の省略だけ）。画面＝ファイル＝ZIP（⑦・📝とも）。
- マルハン大山（その他経由・12/22）・秋葉原（12/04）・赤坂見附（12/24）は画像・文章とも変更前と完全一致。
- 全店舗×8ページ×入口2通りの設定判定で、変わったのは渋谷新館の `page=auto` だけ。

### ⑧ 禁止事項

1. 指示のない店舗へ `auto_page` を書かない・4項目を1つの設定にまとめない
2. `simple` の動作を変えて渋谷新館に合わせない（逆も同じ）
3. オススメ機種の台番・📍・【ジャグラーシリーズ】・✅の行を消さない
4. 従来の `…|auto` の配置を削除・変換しない

---

## 【正式仕様】上野本館・上野新館・新小岩のスランプ付き結果ポスト用を「結果ポスト用（パネル＋表・差枚列なし・ピンクバーなし）」にする（2026-12-26・`833eedc`）

**正式仕様。巻き戻し禁止。**対象は **上野本館・上野新館・新小岩の `page=auto_slump` だけ**（ユーザー指示・2026-12-26）。**結果テキストは変更しない。**

### ① 設定（コードの `STORE_CONFIG`・3店舗とも同じ）

```python
"上野本館": {"slump_page": {"result_format": "panel_table", "diff_column": False, "summary_bar": False}},
```

- 意味と処理は秋葉原の `slump_page` と同じ。**`result_text_format` は書かない**（文章は従来のまま。`simple`／`simple_shibuya` を適用しない）。

### ② 画像

- 「タイトル＋機種パネル＋表」。スランプグラフは取得も描画もしない。差枚数の列・ピンクバーは出さず、余白も残さない。画像の区分・掲載台・掲載順は従来のまま。
- **スランプ付きの横長画像（`_side.jpg`）は廃止**（スランプがないため作られない）。📝記入部分のみでは、その分だけ後ろの画像の先頭番号が繰り上がる（承認済み）。
- 掲載台が1機種だけの⑤オススメ画像などにも、その機種のパネルを付ける（`_other_apply_panel`・渋谷新館と同じ。秋葉原の挙動は変えない）。
- 🔄と⑦で作り直した表は、実際に載せた台でパネルを選ぶ（`_panel_by_table_on(store)`）。

### ③ ボタン名称と画面見出し

- 機能選択画面のボタンは「📊 結果ポスト用」（`_slump_page_btn_label(store)`・`slump_page` を「パネル＋表」にした店舗だけ）。ページの見出しは「結果ポスト用（パネル＋表）」。遷移先は従来の `page=auto_slump` のまま。
- **新小岩の従来の「⚡ 結果ポスト用」（`page=auto`）はボタンだけ非表示**（`_AUTO_BTN_HIDE_STORES` へ追加・上野本館／上野新館と同じ方式）。ページ・処理・入力値・店舗設定・保存済みレイアウトは残し、URL からは従来どおり開ける。集合から外せば再表示できる。

### ④ X投稿用画像

- 秋葉原と同じ合成方式（列の幅へ拡大し左右の白余白なし）。配置は `…|panel`（📝は `…|panel_manual`）で別に保存し、**従来の `…|slump` の配置は消さず、上書きもしない。**

### ⑤ 適用対象外

3店舗の記事用・ローテ・その他のページ、他店舗、マルハン大山・秋葉原・渋谷新館（それぞれの正式仕様のまま）、YG用・スロバース用。抽出条件・掲載条件・内部集計・差枚の値・保存先は変えない。

### ⑥ 本番反映後のユーザー操作

- 8501 と Cloud の画面を F5 で1回更新する。**「読み直す」は不要。Reboot・再起動も原則不要。**
- 過去の日付を新形式で出し直すときは、🧩エディターで「✅ この配置で確定」を押し直す。

### ⑦ 確認（.git なしの隔離複製・上野本館 12/23／上野新館 12/13／新小岩 12/09 の Pision 確定データ）

- 結果テキストは9組（通常・📝・並び／列／末尾／⑤枠の追加・🔄後の⑦）すべて変更前と完全一致。画面＝ファイル＝ZIP。
- X投稿はプレビューと出力の位置ずれなし。既存の配置138件は不変。
- マルハン大山（その他経由）・秋葉原・渋谷新館・稲毛は画像・文章とも変更前と完全一致。設定判定1,629通りで変わったのは対象3店舗の `auto_slump` だけ。

### ⑧ 禁止事項

1. 指示のない店舗へ `slump_page` を書かない・3店舗へ `result_text_format` を足さない
2. 新小岩の従来の結果ポスト用のコード・ページ・保存データを削除しない
3. 従来の `…|slump` の配置を削除・変換しない

---

## 【正式仕様】新小岩の結果ポスト用（auto_slump）の結果テキストを固有の簡略版 `simple_shinkoiwa` にする（2026-12-26・`2713795`）

**正式仕様。巻き戻し禁止。**対象は **新小岩の `page=auto_slump`（ボタン「📊 結果ポスト用」）だけ**（ユーザー指示・2026-12-26）。同日の画像仕様（`833eedc`）の節の「結果テキストは変更しない／`result_text_format` を足さない」は、**新小岩についてだけ**この節で上書きする（上野本館・上野新館は従来のまま）。

### ① 設定（コードの `STORE_CONFIG`・4項目は互いに独立）

```python
"新小岩": {"slump_page": {"result_format": "panel_table", "diff_column": False,
                        "summary_bar": False, "result_text_format": "simple_shinkoiwa"}},
```

- 画像3項目は変更なし。判定は `_result_text_shinkoiwa()`。**`simple`・`simple_shibuya` とは別の値で、互いに影響しない。**

### ② 書式

- 冒頭（日付・店名・✨2行・改行）は従来のまま。
- 優秀機種・高配分機種・並び仕掛け・列仕掛け・優秀末尾は `simple`（マルハン大山）と同じ処理。機種名だけ、複数機種は半角「+」、末尾は `・末尾⑦番台` だけ。0件は従来どおり「（なし）」。
- その他の優秀台は `・【台番番台】機種名`。
- **日付付きの結果集計見出し（`📈M/Dの結果📈`）から下は出さない**（内部の集計は残す）。
- 掲載対象・抽出条件・掲載順は従来のまま（書き方だけの変更）。

### ③ ⑤オススメ機種の欄

- 従来の2段構成（`🍀集計` と `🎁台番一覧`・`252a39b`）を、**このページに限り** 1つの見出しの下の「機種名＋台番」へ置き換える。集計だけの段は出さない。⑤の機種を下の優秀機種・高配分機種へ重ねて出さない扱いは従来どおり。
- 見出しは**枠番号で固定**（`_SHINKOIWA_REC_TITLES`）。設定画面・画像のタイトルは変えない。

| 枠 | 見出し |
|---|---|
| 1 | 🍀週間オススメ機種の優秀台 |
| 2 | 🍀毎日オススメ機種の優秀台 |
| 3 | 🍀主役機種の優秀台 |
| 4 | 🍀ジャグラーシリーズの優秀台 |
| 5 | 🍀沖スロ系の機種の優秀台 |

- 機種名は `・機種名`、台番は次の行から**1台1行**。機種の間に空行を入れない。差枚・集計値は書かない。
- **台番（+1,000枚以上の台）が1台もない機種は機種名も載せない。**載る機種が1つもない枠は見出しも出さない。

```
🍀週間オススメ機種の優秀台
・スマスロ北斗の拳
【2272番台】
【2281番台】
・北斗転生2
【2265番台】
【2267番台】

🍀その他の優秀台
・【2200番台】アサルトリリィ
```

### ④ 従来のまま維持するもの

- ⑤の6枠目（従来の見出し・差枚付きの書式）
- ④素材メモ（手入力の本文・自動で付く差枚とも）
- 📝記入部分のみ（従来どおり⑤の欄は出さない。ほかの項目には②の書式が付く）
- 画像・X投稿・ZIP の処理、店舗設定、従来の結果ポスト用ページ（`page=auto`）

### ⑤ 反映後の操作

8501 と Cloud の画面を F5 で1回更新する。「読み直す」・Reboot・再起動は原則不要。文章だけの変更なので、X投稿の配置の再確定も不要。

### ⑥ 確認（.git なしの隔離複製・12/25 の Pision 確定データ）

- 12/25 の台番84件はすべて残り、掲載順も同じ。画面＝ファイル＝ZIP。🔄後の⑦・並び／列／末尾／6枠目／素材メモの追加・📝の各経路で全文照合に合格。画像は変更前と完全一致。
- マルハン大山（その他経由）・秋葉原・渋谷新館・上野本館・上野新館・新小岩の `page=auto` は画像・文章とも変更前と完全一致。

### ⑦ 禁止事項

1. 他店舗・他ページへ `simple_shinkoiwa` を書かない
2. `simple`・`simple_shibuya` の動作を変えて新小岩に合わせない（逆も同じ）
3. ⑤の2段構成を戻さない・台番のない機種名を⑤へ足さない
4. ⑤の設定画面や画像のタイトルを、文章の見出しに合わせて変えない

---

## 【正式仕様】上野本館の結果ポスト用（auto_slump）の結果テキストを固有の簡略版 `simple_ueno_honkan` にする（2026-12-26・`6a08c98`）

**正式仕様。巻き戻し禁止。**対象は **上野本館の `page=auto_slump`（ボタン「📊 結果ポスト用」）だけ**（ユーザー指示・2026-12-26）。同日の画像仕様（`833eedc`）の節の「結果テキストは変更しない／`result_text_format` を足さない」と、`simple_shinkoiwa`（`2713795`）の節の「上野本館は従来のまま」は、**上野本館についてだけ**この節で上書きする（上野新館は従来のまま）。

### ① 設定（コードの `STORE_CONFIG`・4項目は互いに独立）

```python
"上野本館": {"slump_page": {"result_format": "panel_table", "diff_column": False,
                          "summary_bar": False, "result_text_format": "simple_ueno_honkan"}},
```

- 画像3項目は変更なし。判定は `_result_text_ueno_honkan()`。`simple`・`simple_shibuya`・`simple_shinkoiwa` とは別の値で、互いに影響しない。

### ② 書式

- 冒頭（日付・店名・💫2行・改行）、👑の見出し、掲載順は従来のまま。
- 優秀機種・高配分機種・並び仕掛け・列仕掛け・優秀末尾は `simple`（マルハン大山）と同じ処理。機種名だけ、複数機種は半角「+」、末尾は `・末尾⑤番台` だけ。0件は「（なし）」。
- その他の優秀台は `・【台番番台】機種名`。
- **日付付きの結果集計見出し（`📈M/Dの結果📈`）から下は出さない**（内部の集計は残す）。
- 掲載対象・抽出条件は従来のまま（書き方だけの変更）。

### ③ ⑤オススメ機種の欄（1～6枠すべて）

- 見出しは `🍯`＋**設定画面の枠のタイトル**（連動。枠番号では固定しない）。現在の使用枠は 月間／週間／毎日オススメ機種の優秀台。4～6枠目を使った場合も同じ書式。
- 機種名は `・機種名`（従来の🌺✨⭐などは使わない）、台番は次の行から**1台1行**。差枚・集計値は書かない。機種の間に空行を入れない。
- **台番が1台もない機種は載せない。載る機種がない枠は見出しも出さない。**

```
🍯月間オススメ機種の優秀台
・カバネリ海門決戦
【3087番台】
・東京喰種
【3123番台】
【3126番台】

👑その他の優秀台
・【3111番台】戦国乙女5
```

### ④ 従来のまま維持するもの

- **全台系の機種を⑤にも登録した場合は、👑優秀機種と⑤の両方に載る**（新小岩は⑤だけ。店舗間でそろえない）。高配分機種の掲載条件も従来どおり。
- ④素材メモ（手入力の本文・自動で付く差枚とも）
- 📝記入部分のみ（⑤と素材メモは出さない。ほかの項目には②の書式が付く）
- 画像・X投稿・ZIP の処理、店舗設定、従来の結果ポスト用ページ（`page=auto`）

### ⑤ 反映後の操作

8501 と Cloud の画面を F5 で1回更新する。「読み直す」・X投稿の配置の再確定・Reboot・再起動は原則不要。

### ⑥ 確認（.git なしの隔離複製・12/25 の Pision 確定データ）

- 本番で出力済みの12/25の文章を基準に全文照合して合格。台番26件は維持、掲載順も同じ。画面＝ファイル＝ZIP。🔄後の⑦・並び／列／末尾／⑤の追加枠／素材メモの追加・📝の各経路も合格。画像は変更前と完全一致。
- マルハン大山（その他経由）・秋葉原・渋谷新館・新小岩・上野新館・上野本館の `page=auto` は画像・文章とも変更前と完全一致。

### ⑦ 禁止事項

1. 他店舗・他ページへ `simple_ueno_honkan` を書かない（上野新館を含む）
2. ほかの簡略版の動作を変えて上野本館に合わせない（逆も同じ）
3. ⑤の見出しを枠番号で固定しない・新小岩の固定見出しを流用しない
4. 台番のない機種名・差枚・集計値を⑤へ足さない

---

## 【正式仕様】上野新館の結果ポスト用（auto_slump）の結果テキストを固有の簡略版 `simple_ueno_shinkan` にする（2026-12-26・`70f4f2a`）

**正式仕様。巻き戻し禁止。**対象は **上野新館の `page=auto_slump`（ボタン「📊 結果ポスト用」）だけ**（ユーザー指示・2026-12-26）。同日の画像仕様（`833eedc`）・新小岩（`2713795`）・上野本館（`6a08c98`）の節にある「上野新館の結果テキストは従来のまま」は、この節で上書きする。

### ① 設定（コードの `STORE_CONFIG`・4項目は互いに独立）

```python
"上野新館": {"slump_page": {"result_format": "panel_table", "diff_column": False,
                          "summary_bar": False, "result_text_format": "simple_ueno_shinkan"}},
```

- 画像3項目は変更なし。判定は `_result_text_ueno_shinkan()`。既存の4つの簡略版とは別の値で、互いに影響しない。

### ② 書式

- 冒頭（日付・店名・💫2行・改行）、👑の見出し、掲載順は従来のまま。
- 優秀機種・高配分機種・並び仕掛け・列仕掛け・優秀末尾は `simple`（マルハン大山）と同じ処理。機種名だけ、複数機種は半角「+」、末尾は `・末尾⑤番台` だけ。0件は「（なし）」。
- その他の優秀台は `・【台番番台】機種名`。
- **日付付きの結果集計見出し（`📈M/Dの結果📈`）から下は出さない**（内部の集計は残す）。
- 掲載対象・抽出条件は従来のまま（書き方だけの変更）。

```
👑高配分機種
・モンハンサンブレイク
・ツインエンジェル2

👑並び仕掛け
（なし）

👑その他の優秀台
・【2260番台】カバネリ海門決戦
・【2096番台】ゴッド神々の軌跡
```

### ③ 従来のまま維持するもの

- **⑤オススメ機種ピックアップは簡略化しない。**見出し・`🎯機種名`・`【台番番台】+差枚枚` とも従来の書式。その他の優秀台（差枚なし）と書式が異なるのは承認済みの仕様。
- ④素材メモ（手入力の本文・自動で付く差枚とも）
- 📝記入部分のみ（⑤と素材メモは出さない。ほかの項目には②の書式が付く）
- 画像・X投稿・ZIP の処理、店舗設定、従来の結果ポスト用ページ（`page=auto`）

### ④ 反映後の操作

8501 と Cloud の画面を F5 で1回更新する。「読み直す」・X投稿の配置の再確定・Reboot・再起動は原則不要。

### ⑤ 確認（.git なしの隔離複製・12/25 の Pision 確定データ）

- 本番で出力済みの12/25の文章を基準に全文照合して合格。その他の優秀台の台番10件は維持、掲載順も同じ。画面＝ファイル＝ZIP。🔄後の⑦・並び／列／末尾／⑤／素材メモの試験入力・📝の各経路も合格し、⑤と素材メモの文章は変更前と完全一致。画像は変更前と完全一致。
- マルハン大山（その他経由）・秋葉原・渋谷新館・新小岩・上野本館・上野新館の `page=auto` は画像・文章とも変更前と完全一致。

### ⑥ 6店舗の対応完了（画像仕様の変更＋結果テキストの簡略化）

| 店舗 | 対象ページ | `result_text_format` | ⑤オススメ機種の文章 |
|---|---|---|---|
| マルハン大山 | その他経由（`other_slump`） | `simple` | 機種名だけ |
| 秋葉原 | `auto_slump` | `simple` | 機種名だけ |
| 渋谷新館 | `auto` | `simple_shibuya` | 台番だけ（枚数なし） |
| 新小岩 | `auto_slump` | `simple_shinkoiwa` | 1〜5枠は固定見出し＋1台1行の台番 |
| 上野本館 | `auto_slump` | `simple_ueno_honkan` | 1〜6枠とも設定タイトル＋1台1行の台番 |
| 上野新館 | `auto_slump` | `simple_ueno_shinkan` | 従来の書式（差枚付き） |

文章の仕様は店舗ごとに独立して管理し、そろえない。ほかの店舗への展開は個別の指示を受けてから行う。

### ⑦ 禁止事項

1. 他店舗・他ページへ `simple_ueno_shinkan` を書かない
2. 新小岩・上野本館の⑤の簡略化処理を上野新館へ流用しない
3. ほかの簡略版の動作を変えて上野新館に合わせない（逆も同じ）

---

## 【正式仕様】赤坂見附・稲毛の結果ポスト用（page=auto）を「パネル＋表・差枚列なし・ピンクバーなし」＋固有の簡略版テキストにする（2026-12-26・`f5065b0`）

**正式仕様。巻き戻し禁止。**対象は **赤坂見附・稲毛の `page=auto`（ボタン「📊 結果ポスト用」）だけ**（ユーザー指示・2026-12-26）。稲毛の非表示の `page=auto_slump` は対象外で、全仕様を維持する。

### ① 設定（コードの `STORE_CONFIG`・画像3項目と文章設定は互いに独立）

```python
"赤坂見附": {"auto_page": {"result_format": "panel_table", "diff_column": False, "summary_bar": False,
                        "result_text_format": "simple_akasaka", "panel_label": True}},
"稲毛":     {"auto_page": {"result_format": "panel_table", "diff_column": False, "summary_bar": False,
                        "result_text_format": "simple_inage", "panel_label": True}},
```

- `panel_label` は表示だけの設定。`True` の店舗は、機能選択ボタンとサイドバーの現在地が「📊 結果ポスト用」、画面見出しが「結果ポスト用（パネル＋表）」になる（`_auto_page_btn_label()`）。渋谷新館など書いていない店舗の表示は従来のまま。
- 判定は `_result_text_akasaka()`／`_result_text_inage()`。ほかの簡略版とは別の値で、互いに影響しない。

### ② 画像

- タイトル＋機種パネル＋表。スランプ・差枚列・ピンク色の集計バー・不要な余白なし。スランプの取得もしない。
- **ジャグラーの末尾にもパネルを付ける。**選び方は通常の末尾と同じ処理（差枚上位の機種から最大4枚・3機種なら上位2枚）。対象は `_JUG_TAIL_PANEL_PAGE_STORES`（2店舗の `page=auto` だけ）。`_other_apply_panel()` で通常の末尾と同じ扱いにするだけで、専用の描画は持たない。
- **②台番ピックアップの画像はパネルなし**が正式仕様。
- ⑤オススメ機種ピックアップの画像もパネル＋表にする（文章は従来のまま）。
- タイトル・分類・掲載順・抽出条件・対象台・内部集計は従来のまま。
- X投稿用完成画像は左右の列幅をそろえ、縦横比を維持する。単体画像・完成画像・ZIP とも出力する。

### ③ 結果テキスト（2店舗とも同じ書き方・設定は別々）

- 冒頭・👑の見出し・掲載順・掲載条件は各店舗の従来のまま。
- 優秀機種・高配分機種は `・機種名` だけ。並び・列・末尾は `simple`（マルハン大山）と同じ処理。複数機種は半角「+」。
- その他の優秀台は `・【台番番台】機種名`。
- **日付付きの結果集計見出し（`📈M/Dの結果📈`）から下は出さない**（内部の集計は残す）。
- **⑤オススメ機種と④素材メモの文章は従来の書式（差枚付き）のまま。**📝記入部分のみの出力対象も従来のまま。
- 「👑優秀末尾」と「👑ジャグラーの優秀末尾」の間に空行が1行入る（承認済み）。

### ④ 店舗固有の処理（変更しない）

- 赤坂見附：見出しの両側に👑を付ける処理と、「→」を「➡」にする処理（`STORE_RESULT_TRANSFORMS`）
- 稲毛：並び画像を⑥と⑦で同じ描画にする処理（`_NARABI_APP_DRAW_PAGE_STORES`）、1/2台の高配分機種を残す処理、非表示の `auto_slump` の全仕様

### ⑤ X投稿の配置と反映後の操作

- 新形式の配置は `…|panel`（📝は `|panel_manual`）のキーで別に保存する。旧形式（`|auto` など）の配置は**削除も上書きもしない**。
- 8501 と Cloud の画面を F5 で1回更新する。「読み直す」・Reboot・再起動は原則不要。
- 旧形式で配置を確定済みの日付を新形式で出し直すときは、配置を確定し直す（確認済みの該当日：赤坂見附 12/25、稲毛 12/7・12/25。ほかの過去日付も同様）。

### ⑥ 確認（.git なしの隔離複製・12/25 の Pision 確定データ）

- 実データ・試験入力・📝で結果テキストを全文照合して合格。画像の種類・順番・掲載台番は変更前と同じ。ジャグラーの末尾は⑥・🔄・⑦・📝・X投稿画像でパネル付きを確認。
- 設定判定とパネル処理の前後比較で、変わったのは2店舗の `page=auto` だけ。
- 本番での実際の画像・文章の出力は、次回の通常業務で確認する。

### ⑦ 正式採用店舗の対応表（8店舗・上の節の6店舗の表に2店舗を追加した最新版）

| 店舗 | 対象ページ | `result_text_format` | ⑤オススメ機種の文章 |
|---|---|---|---|
| マルハン大山 | その他経由（`other_slump`） | `simple` | 機種名だけ |
| 秋葉原 | `auto_slump` | `simple` | 機種名だけ |
| 渋谷新館 | `auto` | `simple_shibuya` | 台番だけ（枚数なし） |
| 新小岩 | `auto_slump` | `simple_shinkoiwa` | 1〜5枠は固定見出し＋1台1行の台番 |
| 上野本館 | `auto_slump` | `simple_ueno_honkan` | 1〜6枠とも設定タイトル＋1台1行の台番 |
| 上野新館 | `auto_slump` | `simple_ueno_shinkan` | 従来の書式（差枚付き） |
| 赤坂見附 | `auto` | `simple_akasaka` | 従来の書式（差枚付き） |
| 稲毛 | `auto` | `simple_inage` | 従来の書式（差枚付き） |

文章の仕様は店舗ごとに独立して管理し、そろえない。ほかの店舗への展開は個別の指示を受けてから行う。

### ⑧ 既存の未解決事象（正常な仕様として確定したものではない・原因未調査・未修正）

1. **並び・列画像のプレビューと完成画像で、位置・寸法が数px程度違う**（赤坂見附：並び・列、稲毛：列）。変更前からある。
2. **同じ並び・列画像で、合算確率の数値がプレビューと完成画像で一致しない**（例：1/126.8 と 1/127.4）。画像圧縮の差とは別の、**掲載データの正確性に関わる事象**。
3. **ジャグラー画像を OFF にして🔄したときの不一致。**

### ⑨ 禁止事項

1. 他店舗・他ページへ `simple_akasaka`／`simple_inage`／`panel_label` を個別の指示なしに書かない
2. 稲毛の `auto_slump` へこの節の仕様を適用しない
3. ②台番ピックアップへパネルを付けない
4. ⑤オススメ機種・④素材メモの文章を簡略化しない
5. ⑧の3件を「正常」とみなして仕様化しない

---

## 【正式仕様】モグ玄・新宿歌舞伎町の結果ポスト用（page=auto_slump2）を「一覧表だけ・BIG／REG／AT列」にする（2026-12-26・`8163f17`）

**正式仕様。巻き戻し禁止。**対象は **モグ玄・新宿歌舞伎町の `page=auto_slump2` だけ**（ユーザー指示・2026-12-26）。

**上の節の8店舗（パネル＋表）とは別の仕様。**この店舗に機種パネルは付けない。8店舗の対応表にも入れない。result_images.md にあるこの店舗のスランプ一覧の仕様と台番一覧の差枚数列は、この節で置き換える（コードは残置）。

### ① 設定（コードの `STORE_CONFIG`・2項目は独立）

```python
"モグ玄・新宿歌舞伎町": {"slump2_page": {"slump_image": False, "ban_list_columns": "bonus"}},
```

- `_other_page_opt(store, key)` が `page == "auto_slump2"` のときだけ読む。設定がない店舗・ページは従来のまま。
- ページ識別子（`auto_slump2`）・保存キーは変えていない。

### ② 名称

- ボタンとサイドバー「📈 結果ポスト用」、見出し「【モグ玄・新宿歌舞伎町】結果ポスト用」、プレビューの説明「📋 台番一覧のプレビュー」。ボタンの色と位置は従来のまま。

### ③ 画像は一覧表の1枚だけ

- スランプ画像は取得・生成・プレビュー・出力・ZIP のどれも行わない（🔍・🔄・⑧・📝・⑧📝とも）。「サイト取得」は表だけを取得する。
- 列は `機種名｜台番｜回転数｜BIG｜REG｜AT`。カテゴリの色付き見出しバーも同じ列構成。差枚数列と、差枚用の赤文字・赤背景は廃止。
- 横3列（📝は従来の構成）・カテゴリ名・色・掲載順・文字サイズ・行の高さは従来のまま。
- 寸法の例（12/24の実データ）：1789×1795px → **1978×1795px**。1列分656px、BIG・REG・AT は各39px。機種名の長さで画像の幅が変わるのは従来どおり。

### ④ BIG・REG・AT の値

- 取得元はほかの店舗と同じ BB・RB・AT 列（Pision の `bb`・`rb`・`art`）。
- **0回は「0」、AT非搭載で元データが0の台も「0」、元データの欠損は空欄。**
- 共通の読込処理（`normalize_df()`）は欠損を0に変えるため、その前に欠損の台番をこの画面だけ控える（`_bonus_na_note()`）。共通の読込処理は変えていない。
- 欠損の情報は一覧表の表示だけに使う。差枚の取得・抽出・判定・内部集計・結果テキストには使わない。
- **既存の制約（許容・修正しない）**：BB・RB の回数列がなく確率だけの CSV を手動で読み込んだ場合は、共通処理が回数を逆算する。逆算できない台は空欄ではなく「0」になる。

### ⑤ 過去のスランプ画像の保護

- ⑧・⑧📝とも、過去に作ったスランプ一覧の画像を**削除しない**（`.guild_generated.json` に記録がある画像も `_out_publish(…, keep=…)` で残す）。
- 残した画像は、新しい ZIP・「生成されたファイル」の一覧・プレビューには出さない。
- 今回作る一覧表画像と結果テキストの上書き・整理は従来どおり。ほかの店舗は `keep` を渡さないので整理処理も従来どおり。

### ⑥ 結果テキスト・出力

- 結果テキストは一切変えていない（差枚数・集計値も従来どおり載る）。
- 新規の出力は一覧表画像と結果テキストだけ。ZIP の例（12/24）：`01_台番一覧.png`・`1224_結果.txt`。
- X投稿用画像はこのページにはなく、新設しない。

### ⑦ 反映後の操作

8501 と Cloud の画面を F5 で1回更新する。旧形式のプレビューが開いていれば作り直す。「読み直す」・8501 の再起動・Reboot・X投稿の配置の再確定は不要。

### ⑧ 確認（.git なしの隔離複製）

- 12/24 の実データ140台、📝158台、全カテゴリの試験入力253行、サイト取得（12/20）148台で、BIG・REG・AT・回転数が元データと全件一致。機種名・台番・掲載順と結果テキストは変更前と一致。
- わざと値を欠いた5台・7か所だけが空欄になり、0回は「0」のまま。
- 管理記録付きの過去のスランプ画像3枚は、⑧・⑧📝の後も SHA256 が一致。ZIP とファイル一覧への混入なし。
- モグ玄・新大久保と西武新宿の出力は変更前と一致。
- 未確認：Cloud での実際の一覧表画像、速報データでの実行（次回の通常業務で確認）。Cloud でタイトルの日付・店舗名の書体が異なるのは従来仕様。

### ⑨ 禁止事項

1. 個別の指示なしに、ほかの店舗・ページへ `slump2_page` を書かない
2. この店舗へ機種パネルを付けない
3. 欠損の表示のために共通の読込処理を変えない
4. 過去のスランプ画像を削除する処理へ戻さない

---

## 【正式仕様・参照・後発】モグ玄・新宿歌舞伎町の結果テキストは「🔶優秀機種」＋機種名だけ・下段の集計なし（2026-12-26・`694e092`）

- 上の `8163f17` の節の⑥「結果テキストは一切変えていない」は、この変更で優秀機種の書き方と下段の総差枚・平均差枚・勝率だけを置き換えた。ほかの文章と画像の仕様（`slump2_page` の2設定）は変更なし。
- 8店舗の簡略版テキストとは別の仕様。詳細は result_text.md の同日の節。
- **後発（2026-12-26・`6722967`）**：🔴高配分機種も「〇機種名」だけにした。画像の仕様は変更なし。詳細は result_text.md の同日の節。

---

## 【正式仕様】モグ玄・新大久保の結果ポスト用（page=auto）：一覧画像は BIG／REG／AT列・結果テキストは機種名だけ（2026-12-26・`c1c3bcf`）

**正式仕様。巻き戻し禁止。**対象は **モグ玄・新大久保 × `page=auto` だけ**（ユーザー指示・2026-12-26）。

```python
"モグ玄・新大久保": {"auto_page": {"ban_list_columns": "bonus", "result_text_format": "simple_mogu_shinokubo"}},
```

- 2つの設定は独立。`ban_list_columns` は画像だけ、`result_text_format` は文章だけに効く。片方だけ外せば、その分だけ従来へ戻る。
- 画像：プレビュー・🔄・⑧（`_ban_list_image`）と、📝・⑧📝（`_ban_list_image_manual`）の両方。列の見た目だけを新宿歌舞伎町と共通の描画（`bonus_cols`）で変え、デザインはこの店舗のまま。
- BIG＝bb・REG＝rb・AT＝art を Pision の確定・速報から使う。値がない台は `_bonus_na_note()` で控え、`_bonus_na_blank()` が空欄にする（0回は 0 のまま・推測しない）。
- 抽出条件、判定条件、掲載の優先順位、一覧の75マス上限、差枚を使う内部集計は変更なし。
- 同じ関数を使うモグ玄・上野新館は設定がないため従来のまま。モグ玄・新宿歌舞伎町（`slump2_page`）も変更なし。
- 確認（.git なしの隔離複製・12/25 の Pision 確定データ）：通常63台・📝9台の回転数／BIG／REG／AT が元データと全件一致。機種名・台番・回転数・色・区切り線は変更前と画素一致。プレビュー＝実行、画面＝ファイル＝ZIP。欠損（試験入力）は空欄。速報は応答を差し替えた試験で確定と一致。新宿歌舞伎町・上野新館は画像・文章とも変更前後で SHA256 一致。
- ⑤オススメとジャグラー末尾のカテゴリは画像で未確認（試験入力が75マス上限に達したため。見出しの描画は全カテゴリ共通・ユーザー了承済み）。実際の速報収集と本番での出力は次回の通常業務で確認する。

---

## 【正式仕様・後発】モグ玄・新宿歌舞伎町の結果ポスト用（page=auto_slump2）は5,000G基準・⑥の対象台は全台掲載（2026-12-28・`12dc118`／②③は `79e316a`、⑥は `72e255a`、②高配分と末尾の文章は `6ac0f4e`、②全台系は `0659203` で改定）

この節は、これより前の節（この文書・result_images.md・result_text.md）にある④⑤⑥のモード、単品の「残りセルだけ」「+1,000枚以上」、行数・台数の上限の記述より優先する。設定は `STORE_CONFIG["モグ玄・新宿歌舞伎町"]["slump2_page"]["games_min"] = 5000`。このページだけに効く。

### ②③：平均ゲーム数の条件は②全台系だけ（2026-12-28 改定・`79e316a`）
**②全台系の平均5,000Gの条件は `0659203` で廃止した（文書末尾の節を優先する）。**

- **②全台系**：記入した機種の平均が5,000G以上（丸める前の実数）。**既存の自動抽出の条件は変えない**（5,000Gは手入力の機種だけに掛ける）。除外した機種を自動抽出で②へ戻さない。外れた台は、⑥などの条件に合えばそちらで載せる。
- **②高配分**：平均ゲーム数の制限なし。記入した機種は**台を選ばず全台を載せる**（`6ac0f4e` で改定。下の節）。
- **③並び**：平均ゲーム数の制限なし。記入した範囲の実在する台をすべて載せる。1台ごとのゲーム数・差枚でも除外しない。
- 除外のお知らせは②全台系だけに出す。入力値・保存値は変えない。
- 同じ機種を全台系と高配分の両方へ記入し、全台系だけが外れたときは、高配分として載せる。
- 抽出の優先順位と重複除外は従来どおり。②③に載せた台は⑥に載せない。高配分と並びの両方に記入した台は、両方に載る。高配分に記入した機種は全台が高配分に載るため、⑥には出ない。

### ②高配分（優秀台）：記入した機種は全台掲載（2026-12-29・`6ac0f4e`）
理由：新宿歌舞伎町の Pision データに差枚が載らなくなり（12/27 は749台すべて0）、差枚・ゲーム数・合算確率で選ぶと、機種ごと画像と結果テキストから外れていた。
- 記入した機種の、データに実在する全台を高配分に載せる。0G・5,000G未満・マイナス・0枚・差枚なしの台も載せる。機種平均・優秀台の条件・割合・台数では絞らない（`_kojin_yushu_filter(all_units=True)`）。
- 記入した機種名はすべて結果テキストの🔴高配分機種に載る。同じ機種名を2回記入しても1回だけ。
- 記入した機種は自動の全台系（優秀機種）にしない（②全台と同じ `kojin_zentai_machines` の仕組み。差枚が全台0だと自動で全台系と判定され、二重に載るため）。
- データにない機種名は画面に警告を出す（画像と結果テキストには載らない）。
- 高配分と③並び、高配分と④末尾の両方に当たる台は、従来どおり両方に載る。
- 記入していない機種の自動抽出、②全台系の平均5,000G、③〜⑥の条件は変更なし。🔍・🔄・⑦・📝・⑦📝・ZIPで同じ結果。
- **別件として記録（今回は変更しない）**：差枚が全台0の日は、記入していない機種の多くが自動の優秀機種になる（12/27 は749台中381台）。自動抽出の条件が今のデータに合っていないため、当面は「記入部分のみ」での生成を推奨する。自動抽出の条件変更や🔍ボタンの非表示は、指示を受けてから行う。

### ④⑤⑥・4F・バラエティ：1台ごとに判定
- ④末尾・ジャグラー末尾：「全台」「5,000G以上の台」を**記入欄ごと**に選ぶ。
- ⑤オススメ：「全台」「5,000G以上の台」を**機種名の記入欄ごと**に選ぶ。
- ⑥単品ピックアップ・ジャグラーの優秀台：それぞれ「なし」（チェックOFF＝抽出しない）と「5,000G以上の台」（チェックON・差枚は問わない）の2つ。独立して選ぶ。**⑥「台番テキスト」が空欄のときだけ働く**（下の節）。
- 4F・バラエティ：記入した台番のうち5,000G以上の台だけ。
- 差枚の条件がないモードは、プラス・マイナス・0枚をすべて対象にする。
- 同じ末尾・同じ機種を2つの欄へ入れたときは「全台」を優先し、二重に載せない。

### 旧モードの読み替え（読み込み時だけ。保存値を一括で書き換えない）
- ④：旧「プラス台」「優秀台」→「5,000G以上の台」、ほかは「全台」。旧設定（全欄共通の `suebangai_mode`／`jug_sue_mode`）は残し、欄ごとの値は `suebangai_mode_1`〜`_3`／`jug_sue_mode_1`〜`_3` に保存する。
- ⑤：旧「+1,000枚以上」など枚数の条件・「プラス台」「優秀台」→「5,000G以上の台」、ほかは「全台」。欄ごとの値は店舗設定の `recommended_g5_modes_1`（6欄）で、モードを変えたときだけ書く。
- ⑥：差枚の条件がついた旧設定（「+1,000／+2,000／+3,000枚以上」、「5,000G以上の台(+1,000枚以上)」「5,000G以上の台(+2,000枚以上)」）は、すべて「5,000G以上の台」。「なし」はそのまま。未設定は「なし」。値の決め方は従来どおり「店舗ごとの記憶値 → その日付の保存値」の順。

### ⑥「台番テキスト」：入力があれば最優先（2026-12-28・`72e255a`）
「単品ピックアップ」の上の入力欄「台番テキスト（台番を含むテキストをそのまま貼り付け）」。🔍・🔄・⑦・📝・⑦📝・画像・ZIPで同じ結果になる。
- **入力あり**：貼った台番だけを⑥に載せる。下の2項目がONでも自動抽出の台は足さない。ゲーム数・差枚の条件はない（5,000G未満・マイナス・0枚も載せる）。
  - ほかのカテゴリに実際に載っている台だけを台番単位で外す。②高配分に記入した機種は全台が高配分に載るため、貼っても⑥には出ない（`6ac0f4e` 以降）。
  - 画像の見出しは「**その他の単品ピックアップ**」（色・文字は従来の単品と同じ、差枚の多い順）。**ジャグラーも6台以上でも分けず、この1カテゴリにまとめる。**
  - データに実在する台番が1台も取れないときは欄の下に警告を出し、⑥は0台のまま。自動抽出へ切り替えない。
- **入力なし**（空白・改行だけを含む）：下の2項目のチェックに従う。見出し（「単品ピックアップ」）とジャグラーの振り分けは従来どおり。
- 貼っても消しても、下の2項目の選択と保存値は変えない。
- **保存**：原文のまま、日付（Excel）ごとに `auto_page_inputs.json` の `sonota_ban_text_{店舗}` へ保存する。別の日付は空欄で始まる。欄が描かれなかった回の後は、空にせず保存値を入れ直す。
- **台番の読み取り**（`_ban_text_bans`。範囲・飛び台の展開は既存の `parse_ranges`）：この店舗は1番台からあり、BIG・REG・日付なども実在台番と同じ数になるため、行ごとに「表の台番列 → 『N番台』『台番N』の表記 → 機種名と照合した最初の台番」の順で決める。重複は1台、実在しない台番は載せない。
- **読み取りの制約**：「1,356G」のように19番台以下の台番とG数をカンマだけでつないだ書き方は、1,356Gと区別できない。推測で台番にしない（「1番台」と書くかタブ区切りにすれば読める）。
- 結果テキストの書式は変えない。⑥の台番は文章に書かない。

### 台番一覧画像
- 抽出した台をすべて載せる。**横3列・必ず1枚**。高さと台数の上限なし。分割しない、文字と行の高さを縮めない、空きセル不足で省かない。
- 横幅は従来どおり機種名の長さで変わる。
- ジャグラーは6台以上で専用カテゴリ、5台以下は単品に入れる（従来どおり。「台番テキスト」に入力があるときは分けない）。
- 配色・フォント・列構成・カテゴリ順・差枚順・優先順位・重複除外・ファイル名・ZIPの構成は変更なし。

### 結果テキスト
- 末尾・ジャグラー末尾は「〇末尾⑤番台」のように**番号だけ**。平均差枚と勝率は書かない（2026-12-29・`6ac0f4e`）。見出し・記号・ほかの書式は従来のまま。
- 載せる台が0台の末尾は、画像にもテキストにも出さない。

### 対象外と確認
- 新宿歌舞伎町の記事用（モード名も含む）、ほかの店舗・ページ、共通の画像描画関数、自動pull、Cloud自動保存は変更なし。指示があるまで広げない。
- 検証（隔離複製・11/20と12/24）：🔍＝🔄＝⑦、漏れ・重複なし。②③の改定後、11/20の高配分66台・並び18台は5,000G基準の導入前と一致。対象外のページは変更前と一致。⑥の `72e255a` は、空欄のとき4通り（両方なし・片方ずつ・両方）が改定前と一致、入力ありの掲載台が期待と一致。8501・Cloudの画面で新しい欄と選択肢を確認。②高配分の `6ac0f4e` は、12/27 の実データと、12/24 に0G・マイナス・差枚なしを混ぜたデータで、全経路の全台掲載と、⑥・優秀機種との重複0台を確認。対象外の4ページは変更前と一致。本番の画像生成は次回の通常業務で確認する。

---

## 【正式仕様・後発】モグ玄・新大久保の結果ポスト用（page=auto）は⑥の「🔍 自動でプレビュー作成」ボタンを出さない（2026-12-29・`d07a43e`）

**正式仕様。巻き戻し禁止。**対象は **モグ玄・新大久保の `page=auto` だけ**（ユーザー指示・2026-12-29）。⑥のボタンについて書いた前の節（top_ui_tools.md の `4d13c3a` を含む）より、この店舗のこのページでは優先する。

- ⑥のボタンは「📝 記入部分のみプレビュー作成」だけ。横幅いっぱいに出し、空白は残さない。
- **自動プレビューの内部処理は残す。** ボタンを描画しないだけで、処理・保存キーは削除しない。
- 📝を押さずに⑦を実行したときは、従来どおり自動抽出を含む一覧画像を作る。
- 設定：`STORE_CONFIG["モグ玄・新大久保"]["auto_page"]["auto_preview_btn"] = False`（`_other_page_opt()` で読む。新宿歌舞伎町の記事用 `1352d67` と同じ項目名。書いていない店舗は従来どおり2つのボタンを出す）。
- 📝・🔄プレビュー更新・⑦・抽出条件・画像・結果テキスト（「高稼働機種」と🧐を含む）・ZIP・入力値は変更なし。
- モグ玄・上野新館、モグ玄・新宿歌舞伎町、その他の店舗・ページへは広げない。
- 検証（.git なしの隔離複製・12/28 の確定データ）：📝・🔄・⑦の画像、📝なしの⑦の画像は変更前と画素まで一致、結果テキストとZIPは全文一致。モグ玄・上野新館、モグ玄・新宿歌舞伎町、渋谷新館は画面の部品が変更前と一致。

---

## 【正式仕様・後発】モグ玄・新宿歌舞伎町の結果ポスト用（page=auto_slump2）：⑥その他の自動抽出に機種別の基準を追加（2026-12-29・`d9661f9`）

**正式仕様。巻き戻し禁止。**対象は **モグ玄・新宿歌舞伎町の `page=auto_slump2` の⑥だけ**（ユーザー指示・2026-12-29）。同ページの5,000G基準の節（`12dc118`／`72e255a`）にある⑥の自動抽出の条件・チェックの表示名の記述と、article_kabukicho.md の `5868f48` の節にある「モグ玄・新宿歌舞伎町へは広げない」の記述より優先する。

### 抽出条件（台番テキストが空欄で、チェックONのときだけ）
- **ジャグラーの優秀台**：5,000G以上 かつ 機種別の合算確率基準と同じか、それより良い台。REGの条件はない。
- **単品ピックアップ**：5,000G以上 かつ 次のとおり。
  1. 合算確率の基準がある機種：基準を満たす台
  2. REG回数の基準がある機種：REG15回以上の台（ちょうどを含む）
  3. **どちらの基準もない機種：5,000G以上の台をすべて掲載する**
- 基準の機種と値は新宿歌舞伎町の記事用と同じ共通の一覧（article_kabukicho.md の `5868f48` の節）。このページだけの値は作らない。合算確率は丸める前の値で判定する。
- **差枚の条件と掲載台数の上限はない。** 従来の「優秀台」判定は使わない。
- 基準がある機種で、判定データの欠損により基準を満たすと確認できない台は対象外。基準がない機種の扱いにはしない。BIG・REGの片方が欠けていても、残りの回数だけで合算確率の基準を満たす台は掲載する。

### 台番テキスト
- **入力があるときは、この条件を一切適用しない**（`72e255a` のまま）。5,000G未満・基準未達の台も載せ、自動抽出の台は足さない。

### 画面と保存値
- 表示名：単品「5,000G以上（機種別条件あり）」、ジャグラー「5,000G以上＋合算確率基準クリア」。
- 保存値（`5,000G以上の台`／`なし`）・キー・既存のチェック状態は変えない。2つのチェックは独立。

### 既存仕様のままの動き
- ジャグラーは、基準で絞った後の台数が6台以上で専用カテゴリ、5台以下は単品に入る。
- 📝の掲載対象が0台のときは警告を出してプレビューを作らない。そのまま⑦を実行すると、自動抽出を含む通常の生成になる。
- ⑥の台が減った分だけ、画像の高さと各台の位置が変わる。

### 実装
- 設定：`STORE_CONFIG["モグ玄・新宿歌舞伎町"]["slump2_page"]["machine_rule"] = True`。判定は記事用と同じ `_art_machine_rule_mask()`（関数と共通の基準は変更なし）。
- 🔍・🔄・⑦・📝・⑦📝のすべてに同じ条件を使う。画像とZIPは同じ台になる。結果テキストの書式は変えない。

### 変えないもの
②〜⑤・4F・バラエティ・画像デザイン・カテゴリの分け方と順番・ファイル名・結果テキストの書式・保存処理・新宿歌舞伎町の記事用。**他店舗・他ページへは広げない。**

### 検証（.git なしの隔離複製・12/24と12/27の取得済みデータ）
- 記入部分のみ：12/24 はジャグラー 94→50台・単品 82→74台、12/27 は 228→78台・193→158台。自動：12/24 は 22→16台・57→50台、12/27 は 44→11台・51→21台。台番は別に計算した期待と一致し、基準がない機種は増減なし。
- 境界（4,999G／5,000G、基準ちょうど、REG14／15回、差枚マイナス・0・欠損、判定データ欠損）、チェック4通り、台番テキスト、⑥0台、全経路の一致、⑥以外の掲載台と結果テキストの一致を確認。対象外の4ページは変更前と一致。
- 未確認：本番での画像・結果テキスト・ZIP（次回の通常業務で確認）。

---

## 【正式仕様・後発】モグ玄・新宿歌舞伎町の結果ポスト用（page=auto_slump2）：「🔍 自動でプレビュー作成」ボタンを出さない（2026-12-29・`ac9f219`）

**正式仕様。巻き戻し禁止。**対象は **モグ玄・新宿歌舞伎町の `page=auto_slump2` だけ**（ユーザー指示・2026-12-29）。番号は画面の見出し（「⑦ プレビュー」「⑧ 実行」）に合わせる。

- 「⑦ プレビュー」では「📝 記入部分のみプレビュー作成」だけを横幅いっぱいに出す。空白は残さない。
- 設定：`STORE_CONFIG["モグ玄・新宿歌舞伎町"]["slump2_page"]["auto_preview_btn"] = False`。表示の分岐はモグ玄・新大久保の結果ポスト用（`d07a43e`）と同じものを使う。
- **自動プレビューの処理は残す。** プレビューを作らずに「⑧ 実行」を押すと、従来どおり自動抽出を含む通常の生成になる。
- **変えないもの**：📝・🔄更新・「⑧ 実行」の動き、抽出条件、画像、結果テキスト、ZIP、入力欄、チェック状態、保存値。**他店舗・他ページへは広げない。**
- 検証（隔離複製・12/24と12/27）：📝→🔄→⑧ と、プレビューなしの⑧で、画像・掲載台・結果テキスト・ZIPが変更前と一致。ボタンの幅は457px→930px（本文幅）。
- 未確認：本番画面でのボタン表示（台データを読み込むまで出ないため、次回の通常業務で確認）。スマホ表示は確認対象外。

---

## 【正式仕様・後発】モグ玄・新宿歌舞伎町の結果ポスト用（page=auto_slump2）：②全台系に記入した機種は全台掲載（2026-12-29・`0659203`）

**正式仕様。巻き戻し禁止。**対象は **モグ玄・新宿歌舞伎町の `page=auto_slump2` の②全台系（手動指定）だけ**（ユーザー指示・2026-12-29）。`12dc118`／`79e316a` の「記入した機種の平均が5,000G以上」より優先する。

- 記入した機種の、データに実在する全台を全台系として載せる。機種平均・1台ごとのゲーム数・差枚・合算確率・台数では絞らない。0G・マイナス・0枚・差枚なしの台も載せる。
- 平均5,000G未満でも、結果テキストの「🔶優秀機種」に載せる。
- 「平均5,000G未満のため②全台系の対象から外します」のお知らせは出さない。
- 📝・🔄更新・⑧実行・プレビューなしの⑧・内部の自動プレビュー・結果テキスト・ZIPで同じ結果になる。

### 既存仕様のままの動き
- 全台系に載せた台は、従来の重複除外で⑤オススメと⑥（台番テキストを含む）から外れる。③並び・④末尾・ジャグラー末尾と重なる台は両方に載る。
- 同じ機種を②全台系と②高配分の両方に記入すると、両方に載る。
- 同じ機種を②全台系に2回記入すると、画像の台は重複しないが、結果テキストには2行出る。
- フロア指定（・2F／・3F）、データにない機種名の扱いは変更なし。

### 変えないもの
記入していない機種の自動抽出、②高配分、③〜⑥・4F・バラエティの条件、画像デザイン、結果テキストの書式、ファイル名、保存処理。新宿歌舞伎町の記事用は②全台系の平均5,000G以上のまま（共通の `_art_g5_filter_inputs()` は変更なし）。**他店舗・他ページへは広げない。**

### 検証（隔離複製）
- 12/24のデータに0G・マイナス・差枚なしを混ぜ、平均5,000G未満の5機種（1,688G〜3,478G）が全経路で全台載ることを確認（優秀機種 19→120台）。12/24・12/27の保存済み入力では変更前と一致。新宿歌舞伎町の記事用とモグ玄・新大久保の結果ポスト用は変更前と一致。
- 未確認：本番での平均5,000G未満の機種の画像・結果テキスト・ZIP（次回の通常業務で確認）。
