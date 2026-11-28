# green（ORB_ID=1）の実機確認

`tools/orb_bringup.py` の記録。新しい結果が下に追記される。


## 2026-10-24 01:52　ソース 3ac44a6371

|番号|項目|結果|内容|
|---|---|---|---|
|2|書き込み|OK|orb_green、ソース 3ac44a6371、照合一致|
|3|起動・ID・BLE 開始|OK|ID=1, protocol=A3, 8 LEDs, IR 33%/38000Hz, colour base|
|4|USB・電池の電圧|OK|USB=5088mV BAT=4197mV|
|5|USB コマンド|OK|IR duty=33% carrier=38000Hz|
|6|IMU の向き（正立）|OK|z=9.6|
|7|あげる（逆さで全部送る）|OK|GIVING → EMPTY、TX +11（全部送ると 11）|
|8|ぶつけてもリセットしない|OK|EMPTY のまま（ぶつけてもリセットしない）|
|9|振ってリセット|NG|RESETTING にならない（EMPTY BAT=4201mV 100% USB=5097mV z=9.7 IR=33%/38000Hz TX=11 RX=0 MIX=0 SELF=0 BAD=2）|
|10|途中で戻す（A1）|NG|1 回目：送らない（EMPTY BAT=4205mV 100% USB=5094mV z=9.6 IR=33%/38000Hz TX=11 RX=0 MIX=0 SELF=0 BAD=2）|
|11|色を覚える（OFF → RUN）|NG|MIXED から始める（EMPTY BAT=4201mV 100% USB=5090mV z=9.6 IR=33%/38000Hz TX=11 RX=0 MIX=0 SELF=0 BAD=2）|
|12|電池電圧の補正|OK|テスター 4216mV、raw 4201〜4206mV、offset 11mV（保存）|
|13|電池だけで動く・起動する|NG|A：TX が増えていない／再起動した（11 → 11）|
|14|BLE（iPhone）|OK|RSSI -35dBm、Battery 100%（球の値 100%）、Status・Command OK|
|15|LED|SKIP|LED 基板なし|
|16|IR の受信雑音（1 台）|SKIP|IR 基板なし|


## 2026-10-24 01:58　ソース ae4c8e5238

|番号|項目|結果|内容|
|---|---|---|---|
|9|振ってリセット|NG|3 回とも RESETTING にならない（最後の衝撃：最大 9.9、0 回）|
|10|途中で戻す（A1）|OK|途中で戻しても毎回送った（TX 20 → 26 → 32）|
|11|色を覚える（OFF → RUN）|OK|OFF → RUN で MIXED（色を覚えていた）|
|13|電池だけで動く・起動する|OK|電池だけで動き続け（TX 0→5）、OFF→RUN で起動し MIXED を覚えていた|


## 2026-10-24 02:08　ソース 6898586e02

|番号|項目|結果|内容|
|---|---|---|---|
|7|あげる（逆さで全部送る）|OK|GIVING → EMPTY、TX +11（全部送ると 11）|
|8|ぶつけてもリセットしない|OK|EMPTY のまま（ぶつけてもリセットしない）|
|9|振ってリセット|NG|MIXED にならない（NORMAL BAT=4215mV 100% USB=5095mV z=9.7 IR=33%/38000Hz TX=11 RX=0 MIX=0 SELF=0 BAD=0）|


## 2026-10-24 02:10　ソース 6898586e02

|番号|項目|結果|内容|
|---|---|---|---|
|9|振ってリセット|OK|1 回目で判定（/a/ 最大 22.7）、約 5.5 秒で NORMAL|


## 2026-10-24 15:54　ソース a89f9982ca

|番号|項目|結果|内容|
|---|---|---|---|
|2|書き込み|OK|orb_green、ソース a89f9982ca、照合一致|
|3|起動・ID・BLE 開始|OK|ID=1, protocol=A3, 8 LEDs, IR 33%/38000Hz, colour restored, start=usb|
|4|USB・電池の電圧|OK|USB=5087mV BAT=4207mV|
|12|電池電圧の補正|OK|テスター 4215mV、raw 4193〜4197mV、offset 18mV（保存）|
|16|IR の受信雑音（1 台）|OK|静かな 10 秒で BAD +0、RX +0（どちらも 0 がよい）|
