# JLCPCB注文設定 — 中央RevG／IR RevE／LED RevG

更新：2026-10-08。注文画面へ入力するための詳細版です。
3台分の発注直前チェック：今回の数量は中央5枚（全5枚を実装）、IR5枚、LED30枚です。中央PHとQ3/Q4はユーザー提供の今回のJLC配置画像で確認済みです。
発注前の再検査結果と残る確認。旧 `manufacturing/ORDER_CURRENT/` フォルダは保存用です。資料ZIPは空の場所へ展開してください。
**最新方針：中央は工場実装。IRとLEDは基板のみ注文し、部品は自分ではんだ付けします。**

買う部品・数量・マルツの購入先は [購入品と実装分担](PURCHASE_AND_ASSEMBLY_JA.md) にまとめました。中央SW1はSS-12D00G3を手付けします。中央は15部品のBOM/CPLを使います。

## 0．電気確認後の変更：中央RevGを使う

**2026-10-08最終確認修正版を使用します。** R6/R9/R11を移してGY521支持穴周囲に直径7mmを確保し、C4を電池電圧の入力端子近くへ移しました。以前のGerberとCPLは両方入れ替えてください。回路・配置の再確認／[支持金具の条件](Central_RevG/GY521_SUPPORT_JA.md)。

中央のUSB検出端子へC3=100nFを追加しました。**中央Gerber/BOM/CPLをRevGの3点へ全て入れ替えます。工場は15部品（SMT13＋PH2）、SW1は手付け。**
IR RevEとLED RevGは現行Gerberを維持し、基板のみ注文します。
電気確認の全文と残る測定を参照してください。GY521のユーザー試験結果は2026-10-08の確認結果へ記録しました。今回のPH注文プレビューは画像で配置確認済みです。スイッチ方向と電池の実物極性はユーザー指定により基板到着後に確認します。旧中央RevFと支持修正前RevGの注文一式はアーカイブへ保管しました。

## 1．注文するものと枚数

JLCPCBの「標準PCB/PCBA」で、3種類を別の項目として作り、最後に同じカートへまとめます。
作品は3台。使う枚数は中央3・IR3・LED24です。

|入力する項目|中央RevG|IR RevE|LED RevG|
|---|---|---|---|
|注文名の例|RGB Central RevG|RGB IR RevE|RGB LED RevG PCB ONLY|
|PCBの製造枚数|5枚|5枚|30枚|
|PCBAの完成実装枚数|5枚（既に見積もり確認）|0枚、組み立てOFF|0枚、組み立てOFF|
|作品1台に使う枚数|1枚|1枚|8枚|
|3台を組んだ後の予備|実装済み2枚|未実装2枚|未実装6枚|
|寸法|60×38mm|12×24.2mm|20×18mm|
|PCBA方式|Economic／エコノミック|なし|なし|
|実装面|Top／トップ面のみ|工場なし。手付けのR1/R4/C1はBottom|なし|
|工場部品数／単板|15個（SMT13＋PH2、SW1は手付け）|0個|0個|

IRはPCB5枚を注文し、3枚を組み立てます。工場実装を使わず、裸基板を受け取ります。以前の13.99 USD／2,766円はPCBA込みの比較見積もりで、今回の基板のみ価格ではありません。
中央5枚を買うことは、最初から作品5台を作る意味ではありません。LEDを40枚へ増やす必要はありません。

## 2．アップロードするファイル

このSTART_HERE_JA.mdと同じ場所に、3基板のフォルダがあります。

|画面の欄|中央RevG|IR RevE|LED RevG|
|---|---|---|---|
|基板／Gerberアップロード|[Central_RevG/Gerber.zip](Central_RevG/Gerber.zip)|[IR_RevE/Gerber.zip](IR_RevE/Gerber.zip)|[LED_RevG/Gerber.zip](LED_RevG/Gerber.zip)|
|BOM追加|[BOM_JLC_HAND_SWITCH.csv](Central_RevG/BOM_JLC_HAND_SWITCH.csv)|不要|不要|
|CPL追加|[CPL_JLC_HAND_SWITCH.csv](Central_RevG/CPL_JLC_HAND_SWITCH.csv)|不要|不要|

**ORDER_CURRENT.zipは資料一式です。まず展開し、各基板のGerber.zipだけを基板欄へ入れます。**
Gerber.zipの中身はガーバーとドリル。BOM/CPLは組み立て工程へ進んだ後、別の欄へ追加します。
CentralのCentroid_SMT.csv、Placement_THT.csv、Placement_all_factory.csvは補助資料。今回JLCのCPL欄へ入れるのはCPL_JLC_HAND_SWITCH.csvです。
HAND_ONLY_do_not_factory_fit.csvやLEDのBOM_HAND_purchase.csvは手元作業用。工場へ実装させるBOMとして使いません。

## 3．PCB設定 — 3基板共通

項目名はWebとJLCONEアプリで少し変わることがあります。表示がない項目は詳細オプションを開くか、既定値のまま進めます。

|画面の項目|選ぶ値|確認すること|
|---|---|---|
|製品|標準PCB/PCBA|高度PCBなどへ切り替えない|
|ベース素材／Base Material|FR-4|銅コア・アルミは使わない|
|層／Layers|2|Gerber解析でも2層|
|寸法／Dimensions|上の各基板の寸法|Gerber解析値を維持。縦横が逆でも同じ外形ならよい|
|PCB数量|中央5／IR5／LED30|製造枚数とPCBA枚数は別の欄|
|異なるデザイン／Different Designs|1|中央・IR・LEDを1つのGerberへ混ぜない|
|納品形式／Delivery Format|面付けなし／Single PCB|自作パネルではない|
|厚さ／PCB Thickness|1.6mm|3基板共通|
|PCBカラー／Solder Mask|緑／Green|Economicの条件を維持|
|シルク／Silkscreen|白／White|LED RevGの端子印字が含まれる|
|素材の種類／Material Type|FR4 TG135（通常品）|高耐熱の有料品へ変更不要。選択欄がなければ通常FR-4|
|表面仕上げ／Surface Finish|無鉛HASL／LeadFree HASL|「HASL」だけの有鉛品と区別。ENIGへ変更不要|
|外層銅箔／Outer Copper Weight|1oz|2ozへ増やさない|
|ビア処理／Via Covering|レジストカバー／Tented|ビアプラグ・樹脂充填不要|
|Via Plating Method|Not Specified／既定|特殊工程不要|
|最小ビア径／内径・外径|0.3mm（0.4/0.45mm）等の通常選択|画面の通常0.3mmを基準。ガーバー実穴を拡大する指定ではない。解析に警告が出たら確認する|
|基板外形公差|±0.2mm／Regular|有料Precision不要|
|Confirm Production File|Yesが選べればYes|製造データを確認できるようにする。料金が付く場合は確認する|
|PCB上のマーク／Mark on PCB|マーク除去／Remove Mark|独自シルクを消す意味ではない。白印字のLED端子名は残す|
|電気テスト|Flying Probe／Full Testの通常値|PCBの断線・短絡検査。作品の動作試験とは別|
|金端子／Gold Fingers|いいえ／No|なし|
|端面スルーホール／Castellated Holes|いいえ／No|なし|
|Edge Plating|No|なし|
|Blind Slots|No|なし|
|UL Marking|No|不要|
|Humidity Indicator Card|No|別売カード不要|
|インピーダンス制御等|No／通常|特殊仕様を追加しない|
|PCB製造時間|追加料金0の通常納期|有料24h・特急を選ぶ必要なし。0 USDの24h表示ならそのままでよい|

基板寸法を70×70mmへ手入力で変更しません。中央60×38、IR12×24.2はEconomicの最小10×10mm内です。今回はLED PCBAを使わないため、Standard PCBA用のパネルを作る必要もありません。

## 4．PCBA設定 — 中央だけ

中央だけ「PCB組み立て」をON。IR/LEDはOFFのままです。

|画面の項目|中央|
|---|---|
|PCB組み立て／PCB Assembly|ON|
|PCBAタイプ|Economic|
|組み立て面／Assembly Side|Topのみ|
|PCBA数量|5|
|ツーリングホール／Tooling Holes|JLCPCBに追加される|
|エッジレール／Edge Railsが出る場合|Economicの既定値|
|部品配置の確認／Confirm Parts Placement|Yesが選べればYes|
|部品の選択／Parts Selection|顧客による／セルフサービス|
|ステンシル保管／Stencil Storage|No|
|フィクスチャ保管／Fixture Storage|No|
|組み立て納期|追加料金0の通常|

ツーリングホールは工場作業用です。既存の取付穴や基板外形を変える指定にしません。追加穴・レール・分割の提案があれば、最終単板寸法と部品/ねじ位置が維持されているか製造図で確認します。
中央は表面のSMTとPHのTHTを混在実装します。スイッチは手元で付けます。THTのはんだ付け面と、部品を差し込むTop指定は別です。

### 詳細オプションの入力

|項目|入力案|
|---|---|
|Bake Components|No／既定。工場が対象部品のため必須とする処理は従う|
|Photo Confirmation|No（有料の追加写真を依頼しない）。製造用配置確認とは別|
|Board Cleaning|No／既定|
|Conformal Coating|No|
|Special Stencil|No|
|Packaging|通常の帯電防止包装／既定|
|Solder Paste|High temp.／Economic既定|
|Nitrogen reflow soldering|Economicの既定。固定のYesならそのまま。以前の見積もりにも計上あり|
|Depanel boards & edge rail before delivery|レール等が追加される場合はYesで価格を確認し、単板で受け取る。単板のままなら対象なし|
|Flying Probe Test（PCBAの追加検査）|No／既定。PCB画面の通常電気テストは維持|
|Function Test|No。作品用の試験手順や治具を工場へ渡していない|
|Firmware Programming|No。XIAOは手元実装|
|Assembly Remark|下の備考文を使用|

PCB設定の下にある独立した「ステンシル」注文スイッチはOFFで構いません。PCBA内部で使うステンシル料金は必要な工程費であり、独立スイッチOFFでは消えません。LED基板のみにはPCBA内部のステンシル料金もありません。

## 5．中央RevG — BOMと配置の確認

**2026-10-08の今回の注文プレビューで配置確認済みです。** J2/J3の脚・穴列・向き、Q3/Q4の回転、Top15部品とBottom実装なしをユーザー提供画像で照合しました。CPLの追加回転・移動は不要です。以前のずれたプレビューとは区別します。確認結果。R7/R8の空パッドは意図したDNPです。工場が製造図を変更した場合は再確認します。

BOM/CPL処理後、**合計15部品が工場実装として選択**されていることを確認します。

|部品番号|品番・値|JLC番号|
|---|---|---|
|J2|B3B-PH-K-S(LF)(SN)、縦型PH3|C131339|
|J3|B4B-PH-K-S(LF)(SN)、縦型PH4|C131334|
|Q3|2N7002、SOT-23|C8545|
|Q4|AO3401A、SOT-23|C15127|
|R2/R3/R10/R11/R12|100kΩ、0805W8F1003T5E|C149504|
|R6|330Ω、0805W8F3300T5E|C17630|
|R9|4.7kΩ、0805W8F4701T5E|C17673|
|C1|10µF/25V/X5R/0805、CL21A106KAYNNNE|C15850|
|C2|22µF/25V/X5R/1206、CL31A226KAHNNNE|C12891|
|C3/C4|各100nF/50V/X7R/0805、CC0805KRX7R9BB104|C49678|

- SW1、U1 XIAO、U4 GY521、J1電池PH2は工場実装しません。ソケットとモジュールは手元作業です。
- R7/R8は不実装。選択に追加しません。
- 全部Top。裏面へ工場部品を追加しません。
- Q3/Q4の端子位置・品番、SW1の向き、J2/J3の種類と向きを照合します。
- 基板の未使用穴へ不要な部品が付かず、後でソケット・J1を取り付けられる状態であることを確認します。
- BOMの調達数量はロス分を含む場合があります。「部品数の購入数」と「完成PCBA5枚」を混同しません。

中央RevG元BOMと今回の工場BOMを同期しました。C1=25V品、Q3=JSCJ C8545、C3/C4=Yageo C49678、SW1手付け。旧比較品番を混ぜません。

備考欄へ貼る文：

```text
RGB Central RevG. Finished single-board size 60 x 38 mm.
Assemble ONLY the 15 designators in the uploaded BOM on TOP.
Include J2 and J3 through-hole parts. Leave SW1, U1, U4, J1,
R7 and R8 unpopulated. Preserve all module/socket and mounting holes.
Preserve the finished outline and existing hole positions.
If manufacturing rails/panelization are added, confirm the drawing
and deliver depanelized single boards. No component substitutions,
firmware programming, battery connection or device function test.
```

## 6．IR RevE — 基板のみ・全5部品を手付け

**PCB組み立てOFF・独立ステンシルOFF。工場実装0部品です。**
Gerberは [IR_RevE/Gerber.zip](IR_RevE/Gerber.zip)。BOM/CPLは不要。
R1=2kΩ、R4=100Ω、C1=100nFの0805部品は裏面に手付けします。D1送信LEDは表、U1受信素子は裏から脚を成形。尾の4線も手付けです。
購入型番・各10個のCT・送受信素子・PH4ケーブルは [購入品一覧](PURCHASE_AND_ASSEMBLY_JA.md) を参照。
端子印字は受信側VS/GND/OUT、送信側K−/A＋、尾V/G/T/R。
旧BOM_JLC.csv／CPL_JLC_bottom.csv／BOM_factory.csvは過去の工場実装案として残します。今回アップロードしません。

PCB備考欄があれば貼る文：

```text
RGB IR RevE, bare PCB only. Finished single-board size 12 x 24.2 mm.
No component assembly and no separate stencil.
Preserve all holes and TOP/BOTTOM silkscreen labels.
```

## 7．LED RevG — PCBのみ

Gerberアップロード後、**PCB組み立てOFF・ステンシルOFF**のままカートへ保存します。BOM/CPLを入れる工程へ進みません。

- 基板20×18mm、数量10。単板で8枚使い、2枚は予備。
- 工場でLEDやPHを付ける注文ではありません。部品代・実装設定料・ステンシル・治具費が付いていたら、PCBAがONになっていないか戻って確認します。
- 表の端子名は1 V+、2 DO、3 GND、4 DI。3番側に三角印。
- PHの表示は1+、2G、3Iまたは3O、IN/OUT。RevEの無印版を再アップロードしません。
- [表の確認画像](LED_RevG/Board_F.png)／[裏の確認画像](LED_RevG/Board_B.png)。
- 手元購入はC1 100nF×8、WS2812B-V6×8、S3B-PH-K-S(LF)(SN)×16。秋月のLED10個パックなら予備2個。[購入表](LED_RevG/BOM_HAND_purchase.csv)。

PCB備考欄があれば貼る文：

```text
RGB LED RevG, bare PCB only. Finished single-board size 20 x 18 mm.
No component assembly and no separate stencil.
Preserve the mounting holes and all TOP/BOTTOM silkscreen labels.
```

## 8．見積もり・カートで確認

|確認項目|今回の状態|
|---|---|
|中央|PCB5枚・PCBA5枚、Economic/Top、15部品、SW1は手付け。追加C3を含めて再見積もり。過去34.40 USDは今回の確定価格ではない|
|IR|裸基板5枚（これまでの入力案）、PCBA0。部品は別購入・全て手付け|
|LED|裸基板10枚、PCBA0。以前のLEDのみ実装39.91 USDの項目は使わない|
|カート|中央・IR・LEDの3種類。過去の比較注文が重複していない|
|送料|3種類をまとめた配送条件と価格を確認。USD価格の足し算だけでは総額にならない|
|配送方法|到着予定日と送料を見て選ぶ。特急製造や最速配送は今回必須ではない|
|配送先|本人の名前・住所・郵便番号・電話番号を確認|
|クーポン|実際に適用後の合計を確認。表示だけで値引き確定と扱わない|
|税・通関費|最終画面で表示される費用と、配送条件を確認|
|商品説明|実態に合う電子回路基板/試作用PCB等を選ぶ。分類や価格を偽らない|

上の過去価格は再見積もりの目安で、在庫・枚数・配送・クーポン変更後の確定価格ではありません。

## 9．支払い・製造確定前のチェック

- [ ] 中央G、IR E、LED Gの各Gerberを使っている。
- [ ] PCB寸法は中央60×38、IR12×24.2、LED20×18mm。
- [ ] 中央PCBA5枚。IRは裸基板5枚、LEDは裸基板30枚。
- [ ] 中央は15部品Top、SW1は手付け。IR/LEDはPCBA OFF。
- [ ] 中央の工場品番・向きを確認。IRの手付け購入品は購入表で照合。
- [ ] LED RevGの端子名と三角印がガーバープレビューに見える。
- [ ] 工場が追加するレール/穴/分割が既存の形状・穴・部品を妨げない。
- [ ] 手元実装するソケット、電池PH、LED/C1/PH、IR素子の穴が空いている。
- [ ] 重複した旧注文を選択していない。最終枚数・総額・送料・住所を確認。

この資料は注文入力と実装分担の手順です。GY521の実寸/3.3V動作、待機電流、組立後Q3/Q4給電、LED/IR実機などの残る確認は[今後すること](../../../docs/NEXT_STEPS.md)を参照。

## 公式情報

Economicの片面SMT/THT、2〜50枚、最小10×10mm、緑1.6mm/無鉛HASLの対応は[JLCPCB PCBA capabilities](https://jlcpcb.com/capabilities/pcb-assembly-capabilities)で2026-10-07に確認。
Web/アプリの表示や受付条件がこの資料と違う場合は、工場の現在の条件と対象品番を確認してから変更します。

2026-10-07 LED変更：RevGはC1 100nF用の表面パッドを追加した版。[手はんだ手順と新配置図](LED_RevG/START_HERE_JA.md)を確認してください。旧RevFガーバーを再利用しません。
