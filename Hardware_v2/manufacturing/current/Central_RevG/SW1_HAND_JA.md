# 中央RevG：SW1はSS-12D00G3を手付け

更新：2026-10-07。ユーザー指定の[秋月115707 SS-12D00G3](https://akizukidenshi.com/catalog/g/g115707/)を手付けする方針。工場は15部品（SMT13＋縦型PH J2/J3の2個）。旧SW1工場実装案は現行に混ぜません。

## 基板との照合

メーカー図面の推奨PCB穴は直径0.8mm×3、端子間隔2.5mm。現在のSW1穴も直径0.8mm×3、間隔2.5mmで一致。端子は0.5×0.3mm、3本のみで、追加の取付穴は図面にありません。
本体8.5×3.7mmは既存の部品領域9×4mmに公称寸法で収まります。旧品本体8.5×3.5mmから幅が0.2mm増えます。図面上は直接挿入可能です。
実物の挿入・公差・底面の着座、ケースや操作レバーとの干渉は未試験。レバー高さは旧品と異なり、CADは旧JS102011CQNのままなので、旧3D表示で高さの互換性を判断しません。

根拠：メーカー図面・仕様書、最終ページのPCB LAYOUT／寸法図。読み取り照合の記録。SW1の穴・端子座標は維持しています。中央RevGはUSB検出C3を追加したためGerber/BOM/CPLを同じRevGで揃えます。

## 購入数

確認時1個20円・税込、在庫あり。まず作品1台なら1個＋予備1個＝2個40円。中央5枚すべてを完成させるなら5個＋必要な予備。LEDやソケットと秋月の同じ注文にまとめれば、送料を別々に増やさずに済みます。

## JLCへアップロード

- [BOM_JLC_HAND_SWITCH.csv](BOM_JLC_HAND_SWITCH.csv)
- [CPL_JLC_HAND_SWITCH.csv](CPL_JLC_HAND_SWITCH.csv)

両方をセットで再アップロード。SW1が工場一覧から消え、J2/J3を含む15部品がTopで選択されていることを確認。
PHの公開ライブラリに対する脚位置/番号の計算照合は済みですが、注文画面で全脚・ピン1・キー側の最終確認が必要です。[PH照合資料](PH_PIN_CHECK_JA.md)。古い輪郭基準の1.2mm補正版は使いません。

## 取り付け方

電池・USBを外す。中央端子が共通です。PCBの2番＝RUN_SW_N（GPIO4）、3番＝GND、1番＝未接続。
片側の接点を未接続にするので、製品表記がON-ONでも、この回路ではON/OFFとして使えます。電池の大電流を直接切る用途ではなく、動作指示の信号用です。
はんだ前に差し込み、右ONで2–3が導通、左OFFで開放になることをテスターで確認。図面に端子番号と操作方向の対応指定がないため、左右は実物で確定します。逆ならはんだ前に向きを合わせ、合わない時は短い絶縁線と別固定で対応します。
片脚を仮止めし、まっすぐ・浮き・操作方向を確認して残りを付ける。メーカーの手はんだ耐熱試験条件は320±5℃、2±1秒。各端子を短時間で作業し、やり直しは冷ましてから。完了後、短絡と左右の導通を再確認。

工場備考：

```text
Assemble only the 15 designators in the uploaded BOM on TOP.
Include J2 and J3 through-hole headers. Leave SW1, U1, U4, J1,
R7 and R8 unpopulated. SW1 will be hand assembled by the customer.
Preserve all existing holes and the finished 60 x 38 mm outline.
Confirm J2/J3 pin 1 and keyed housing orientation before assembly.
```
