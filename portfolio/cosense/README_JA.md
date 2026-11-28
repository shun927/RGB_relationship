# Cosense 用ポートフォリオ素材（RGBな関係）

2026-11-06 作成。

## Cosense への書き込み（2026-11-06）

- https://scrapbox.io/shun-public/RGB_Relationship と https://scrapbox.io/shun-public/RGB_Relationship制作記録 に、`RGB_Relationship.txt`・`RGB_Relationship制作記録.txt` の本文を書き込み済み（API で読み戻して 1 行ずつ一致を確認）。
- 画像 23 か所も入れ済み（Chrome から shun-public のファイル置き場へアップロード）。URL は `uploaded_urls.json`、公開後のページ本文は `published_*.txt`。
- 下の「ページ」の表は、最初の下書き（RGBな関係 名義）のときの説明。現在のファイルは上の 2 つ。

## ページ

| ファイル | Cosense のページ名 | 内容 |
|---|---|---|
| `01_RGBな関係.txt` | RGBな関係 | 作品紹介（コンセプト、遊び方、仕組み、基板、Fusion、アプリ、ファーム） |
| `02_RGBな関係_制作記録.txt` | RGBな関係 制作記録 | 時系列の制作記録（決めたこと・失敗・直し方・学び） |

### 貼り方

1. Cosense で新しいページを作り、txt の中身を全部貼る。1行目がページ名になる。
2. `【画像】ファイル名` の行を消して、`images/` の同じ名前の画像をドラッグ＆ドロップする（Gyazo にアップロードされ、`[https://gyazo.com/…]` に変わる）。
3. `【GIF】videos/…` の行は、その GIF をドラッグ＆ドロップする。`【動画】` の行（実機）は、動画をアップロードした先（YouTube など）の URL に置き換える。
4. 「実機」の節は空けてある。ご自身で写真・動画を入れる。

表は `table:` 記法（タブ区切り）、図は `code:` 記法。行頭の空白は箇条書きのインデント。

## 画像（images/）

| ファイル | 内容 |
|---|---|
| fusion_01_iso.png 〜 fusion_07_ir_tip_closeup.png | Fusion `rgb-ph3-chain-8-eq-ring` v46 の画面（全体・横・上・下から・後ろ・中央ケース・IR先端） |
| history_00_concept_20260913.png | 9月の構想イメージ（AI 生成画像。ポートフォリオに載せるかは判断してください） |
| history_01 〜 history_04 | 上下骨方式の変遷（v35、v37、v4x、v64） |
| history_05 〜 history_06 | 赤道リング方式（最初の形、v2） |
| history_07 〜 history_09 | IR 先端・台座・クリップ |
| pcb_*.png | 基板（中央 RevG、IR RevE、LED RevG） |

| app_00_not_connected.png | アプリ：球をつなぐ前 |
| app_01_overview.png | アプリ：画面全体（縦に長い 1 枚） |
| app_02_red_mixed.png ／ app_03_green_low_battery.png ／ app_05_blue_usb.png | アプリ：赤・緑・青（デモ表示） |
| app_04_settings.png | アプリ：設定 |
| app_06_desktop.png | アプリ：PC の幅で開いたところ |

アプリの画面は、`Firmware_v2/panel/index.html` の「デモ」表示を Edge（iPhone と同じ幅 390 px、2 倍の解像度）で撮影。

## 動画（videos/）

| ファイル | 内容 |
|---|---|
| app_demo.mp4（29 秒）／ app_demo.gif | アプリ：赤を逆さにしてあげる → 緑が受け取って黄色に → 赤を振って戻す → 明るさを変える。字幕付き |
| fusion_turntable.mp4（6 秒）／ fusion_turntable.gif | Fusion v46 の内部構造を一周 |

- Cosense には GIF をドラッグ＆ドロップすると、そのまま動く画像として貼れる。mp4 は YouTube などに上げて URL を貼る。
- アプリの動画は、デモ表示に状態を順に流し込んで再現したもの（撮影時だけページに字幕と動きを足した。`index.html` は変えていない）。実機の受け渡しを撮ったものではない。
- 撮影スクリプト：`tools/record_app_demo.py`（Playwright と Edge。引数に作業用フォルダ）、`tools/fusion_views.py`・`tools/fusion_turntable.py`（Fusion の MCP で実行。モデルは変更・保存しない）。
