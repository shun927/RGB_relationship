# blue（ORB_ID=2）の実機確認

`tools/orb_bringup.py` の記録。新しい結果が下に追記される。


## 2026-10-24 02:44　ソース 6898586e02

|番号|項目|結果|内容|
|---|---|---|---|
|1|準備（つなぐ部品の確認）|OK|電池=あり LED=なし IR=なし|
|2|書き込み|OK|orb_blue、ソース 6898586e02、照合一致|
|3|起動・ID・BLE 開始|OK|ID=2, protocol=A3, 8 LEDs, IR 33%/38000Hz, colour base|
|4|USB・電池の電圧|OK|USB=5090mV BAT=4209mV|
|5|USB コマンド|OK|IR duty=33% carrier=38000Hz|
|6|IMU の向き（正立）|OK|z=9.7|
|7|あげる（逆さで全部送る）|OK|GIVING → EMPTY、TX +11（全部送ると 11）|
|8|ぶつけてもリセットしない|OK|EMPTY のまま（ぶつけてもリセットしない）|
|9|振ってリセット|OK|1 回目で判定（/a/ 最大 26.3）、RESETTING → NORMAL|
|10|途中で戻す（A1）|NG|1 回目：MIXED にならない（EMPTY BAT=4212mV 100% USB=5091mV z=9.4 IR=33%/38000Hz TX=22 RX=0 MIX=0 SELF=0 BAD=9）|
|11|色を覚える（OFF → RUN）|OK|OFF → RUN で MIXED（色を覚えていた）|
|12|電池電圧の補正|NG||
|13|電池だけで動く・起動する|NG|状態を読めない|
|14|BLE（iPhone）|NG|30 秒以内に Command が届かない|
|15|LED|SKIP|LED 基板なし|
|16|IR の受信雑音（1 台）|SKIP|IR 基板なし|


## 2026-10-24 02:54　ソース ed492acfd2

|番号|項目|結果|内容|
|---|---|---|---|
|2|書き込み|OK|orb_blue、ソース ed492acfd2、照合一致|
|3|起動・ID・BLE 開始|OK|ID=2, protocol=A3, 8 LEDs, IR 33%/38000Hz, colour restored, start=usb|
|10|途中で戻す（A1）|OK|途中で戻しても毎回送った（TX 5 → 10 → 13）|
|12|電池電圧の補正|OK|テスター 4215mV、raw 4204〜4209mV、offset 11mV（保存）|
|13|電池だけで動く・起動する|OK|電池だけで動き続け（TX 13→17）、OFF→RUN で起動し MIXED を覚えていた|
|14|BLE（iPhone）|OK|RSSI -31dBm、Battery 100%（球の値 100%）、Status・Command OK|


## 2026-10-24 15:56　ソース a89f9982ca

|番号|項目|結果|内容|
|---|---|---|---|
|2|書き込み|OK|orb_blue、ソース a89f9982ca、照合一致|
|3|起動・ID・BLE 開始|OK|ID=2, protocol=A3, 8 LEDs, IR 33%/38000Hz, colour restored, start=usb|
|4|USB・電池の電圧|OK|USB=4917mV BAT=4198mV|
|12|電池電圧の補正|OK|テスター 4204mV、raw 4186〜4194mV、offset 10mV（保存）|
|16|IR の受信雑音（1 台）|OK|静かな 10 秒で BAD +0、RX +0（どちらも 0 がよい）|
