# CAD と印刷

2026-10-22。今の設計は赤道リング案です。

|探すもの|場所|
|---|---|
|印刷データ（3MF）|[eq-ring-20261021/print/](eq-ring-20261021/print/)（説明は [README_JA.md](eq-ring-20261021/README_JA.md)）|
|STL|[eq-ring-20261021/stl/](eq-ring-20261021/stl/)|
|Fusion の文書|`test / RGBrelationship-2026930 / rgb-ph3-chain-8-eq-ring`（保存済み v46）|
|手元の控え（f3d）|[eq-ring-20261021/rgb-ph3-chain-8-eq-ring_v46.f3d](eq-ring-20261021/rgb-ph3-chain-8-eq-ring_v46.f3d)（v46、2026-10-31。それより前は `eq-ring-20261021/backup/`）|
|作り方・修正の手順|[fusion_scripts/README_JA.md](eq-ring-20261021/fusion_scripts/README_JA.md)|
|A/B 比較と控え|compare_A_B/README_JA.md|
|今のファイル一覧とハッシュ|[current-files.json](eq-ring-20261021/current-files.json)／[Fusion の読み戻し](eq-ring-20261021/fusion_readback.json)|
|3MF のひな形（Ender-3 V3・eSUN PLA Basic の設定）|[v64-ender3v3-esun-20261021/](v64-ender3v3-esun-20261021/README_JA.md)|

## 今の形の要点

- **印刷する部品**：フレーム（リングとハブ）、中央ケース、IR 台座、クリップ（v46。2.5〜2.7 mm から殻に合わせて選ぶ）、ポートマスク、IR スペーサーの 6 点です。PLA は白をおすすめします。
- **刷る向き**：フレームはリングを下にします。自動配置で上下がひっくり返らないように注意してください。
- **アクリル球の穴**：直径 21 mm を、球のてっぺんに開けます。
- **ねじ**：注文済みの M2×6・M2×10・M3×10 と、M2・M3 のナットで組めます。数と場所は [ねじの一覧](../../docs/SCREWS_JA.md)。

## v64 以前と比較案

- Fusion の旧文書 `rgb-ph3-chain-8-with-wire-candidates`（v64）は、そのまま残しています。
- それまでの検討フォルダと変更履歴は archive/organization-20261022 へ移しました。削除はしていません。
