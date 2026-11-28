# 現在のハードウェア

2026-10-07。中央RevG／IR RevE／LED RevG、外球160mm・LED8灯。

|種類|編集する設計|寸法|注文|
|---|---|---|---|
|中央|[RevG](central_base/revG/README.md)|60×38×1.6mm|Economic、Top、15部品。SW1は手付け|
|IR|[RevE](ir_module/revE/README.md)|12×24.2×1.6mm|PCBのみ。全5部品と配線は手元|
|LED|[RevG](led_module/revG/README.md)|20×18×1.6mm、8枚|PCBのみ。LED・C1・PHは手元|

[注文資料](manufacturing/current/START_HERE_JA.md)／[実装分担](ASSEMBLY_SCOPE.md)／[部品と接続](PARTS_AND_CONNECTIONS_CURRENT.md)／[CADと印刷](CAD/README.md)／[電源試験](power-switch-review/README.md)。

実装部品は1台56個（中央19＋IR5＋LED32）。工場15、手元41。中央SW1はSS-12D00G3を手付け。ソケット・オスピン・電池・配線・ねじは別です。
LED RevGはRevFの端子印字を引き継ぎ、LEDごとに100nFのC1を追加した版です。LED・PH・固定穴の位置と外形は維持しています。
IR RevEの小さい3部品は裏面へ集約。現在はIRも基板のみ注文し、全て手付け。

2026-10-22 筐体：赤道リング案（Fusion `rgb-ph3-chain-8-eq-ring` v18）に決定。IR先端を細くし、アクリル球の穴は直径21mm、首はM20×1.5。印刷データ・組み立ての変更点は[CADと印刷](CAD/README.md)。Fusion v37〜v64時代のCAD記録はarchive/organization-20261022へ移した。

[今後すること](../docs/NEXT_STEPS.md)に未確認事項をまとめています。製造確定前の検査記録はvalidation/、外部の部品資料はreferences/。
旧基板・過去の注文ZIP・比較資料は今回のアーカイブへ移しました。

[最新の購入品と工場実装の一覧](manufacturing/current/PURCHASE_AND_ASSEMBLY_JA.md)

2026-10-07 SW1更新：SS-12D00G3を手付け、中央工場15部品。図面の推奨穴と現在のPCB穴は一致。現物の着座とレバー操作空間は確認する。

2026-10-08電気確認：中央RevGにUSB検出C3を追加。工場15・手元41、計56部品。LED送信周期も修正済み。GY521の通信・加速度・8往復の休止復帰と端子電圧はユーザー確認済み。IC電源の測定点同定と支持金具の実物適合は残ります。発注前の今回の確認結果を参照。
