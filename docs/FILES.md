# フォルダの案内

2026-10-22。ハードがほぼ完成したので、今使うものだけを表に残し、検討の途中のものは archive へ移しました。archive にあった古い 3D データとツールの実行ファイル（約 2.0 GB）は、了承を得てごみ箱へ移しました（一覧）。文字の記録は残しています。経緯の要約は [DESIGN_HISTORY](DESIGN_HISTORY_JA.md) にあります。

```text
RGB_relationship/
├─ README.md                  最初の入口
├─ docs/                      システム・組み立て・ねじの一覧・今後すること・設計の経緯・この案内
├─ Hardware_v2/
│  ├─ CAD/
│  │  ├─ README.md            CADと印刷の入口
│  │  ├─ eq-ring-20261021/    今の設計：print/（3MF）・stl/・f3d控え・Fusionスクリプト・A/B比較
│  │  └─ v64-ender3v3-esun-20261021/   3MFのひな形（印刷設定）。eq-ringの3MF作成が参照
│  ├─ manufacturing/
│  │  ├─ current/             注文資料：中央G・IR E・LED G
│  │  └─ ORDER_CURRENT.zip    同じ資料のまとめZIP
│  ├─ central_base/revG/      中央基板（KiCad）
│  ├─ ir_module/revE/         IR基板（KiCad）
│  ├─ led_module/revG/        LED基板（KiCad）
│  ├─ power-switch-review/    電源の確認プログラム・実測記録
│  ├─ validation/             基板の設計検査の記録
│  └─ references/             メーカーの資料
├─ Firmware_v2/
│  ├─ work/                   プログラムの作業版（改善版）。球ごとの書き込み・試験スクリプトは work/tools/
│  ├─ panel/                  3 つの球を見る・設定するページ（Web Bluetooth）
│  ├─ tsop_tester/            IR 受光部（TSOP38238）だけを試す小さなプログラム
│  ├─ baseline-20261009/      改善前の保存用コピー（編集しない）
│  └─ validation/             ビルド・試験の記録
├─ src/・include/・test/・platformio.ini   元の版のプログラム（gitで管理）
├─ tools/                     目次・リンクのチェック、Fusion MCPの呼び出し
└─ archive/
   ├─ organization-20261022/  古いCAD検討（v37〜v64、比較案）、一時ファイル
   ├─ organization-20261007/  旧基板・比較注文資料・作業スクリプト
   └─ organization-20261006/  以前の回路・CAD・比較案
```

- [CADと印刷](../Hardware_v2/CAD/README.md)
- [注文設定](../Hardware_v2/manufacturing/current/START_HERE_JA.md)
- [実装範囲](../Hardware_v2/ASSEMBLY_SCOPE.md)
- [プログラム](../Firmware_v2/work/README_JA.md)
- [ねじの一覧](SCREWS_JA.md)
- [球のパネル](../Firmware_v2/panel/README_JA.md)

KiCadは、最新版フォルダの.kicad_proを開きます。同じフォルダにある専用ライブラリも一緒に残してください。

Fusionは `test / RGBrelationship-2026930 / rgb-ph3-chain-8-eq-ring` の保存済みv46を使います（2026-10-31）。旧文書の `rgb-ph3-chain-8-with-wire-candidates`（v64）は変更せずに残しています。

.git/は履歴、.pio/はビルド環境、.vscode/は設定です。移したファイルの元と先、中身が変わっていないことの確認結果は、今回の一覧にあります。
