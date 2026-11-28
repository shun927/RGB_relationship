# XIAO＋スイッチのUSB試験 — ユーザー報告

2026-10-06。ユーザーがRGBSwitchCheck.inoで実機試験し、以下のログを報告した。接続したセンサ・電池の有無、電流の測定値、スイッチ型番は今回の報告には含まれない。

報告ログの該当部分：

```text
RUN: boot=1, ext0_wake=NO; GPIO44 is a logic probe only
RUN: GPIO4=0, GPIO44=1, boot=1
E (12098) i2c.master: I2C transaction unexpected nack detected
E (12099) i2c.master: s_i2c_synchronous_transaction(945): I2C transaction failed
E (12100) i2c.master: i2c_master_transmit_receive(1248): I2C transaction failed
OFF: IMU readback FAILED/ABSENT (bare XIAO: ABSENT is expected)
OFF: GPIO44/7/1 LOW, going to deep sleep; RUN wakes GPIO4
RUN: boot=2, ext0_wake=YES; GPIO44 is a logic probe only
RUN: GPIO4=0, GPIO44=1, boot=2
```

初回boot=1で通常起動し、OFF処理の後にboot=2、ext0_wake=YESで復帰してRUN表示が続いた。**USB試験でのスイッチ休止・GPIO4による復帰を1回確認できた**と記録する。ログのGPIO44=1はソフト読み出しであり、テスターで電圧や待機電流を測った証拠ではない。

センサ未接続ならI²CのNACKとFAILED/ABSENTはこの確認プログラムでは想定内。センサ接続済みなら、配線・電源・アドレスを調べる必要があり、センサ休止の合格として扱わない。

続いて20回のOFF→ON反復試験を案内し、ユーザーから「テストok」と報告を受けた。**USBでの反復休止・復帰は成功として記録**。反復分の個別ログや電流測定値は提供されていない。

続いてOFFのままUSBを抜き差しし、勝手にRUNにならず、ON操作でRUNへ戻る確認を案内した。ユーザーから「ok」と報告を受け、USBでのOFF起動も成功として記録。個別ログは未提供。

電池だけでの復帰、待機電流、OFF中のUSB充電、本番MOSFET回路と8灯の停止、実センサの休止は未確認。今回の成功だけで製造発注可能とはしない。

## 電池測定の延期

同日、テスターが今ないため電池での測定は後で行うとのユーザー指示。測定未実施のまま[今後すること](../../docs/NEXT_STEPS.md)へ記録した。今回追加した測定結果はない。
