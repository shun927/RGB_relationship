# red（ORB_ID=0）の実機確認

`tools/orb_bringup.py` の記録。新しい結果が下に追記される。


## 2026-10-24 02:16　ソース 6898586e02

|番号|項目|結果|内容|
|---|---|---|---|
|2|書き込み|OK|orb_red、ソース 6898586e02、照合一致|
|3|起動・ID・BLE 開始|OK|ID=0, protocol=A3, 8 LEDs, IR 33%/38000Hz, colour base|
|4|USB・電池の電圧|OK|USB=5056mV BAT=4204mV|
|5|USB コマンド|OK|IR duty=33% carrier=38000Hz|
|7|あげる（逆さで全部送る）|OK|GIVING → EMPTY、TX +11（全部送ると 11）|
|8|ぶつけてもリセットしない|OK|EMPTY のまま（ぶつけてもリセットしない）|
|9|振ってリセット|OK|1 回目で判定（/a/ 最大 19.8）、RESETTING → NORMAL|


## 2026-10-24 15:51　ソース a89f9982ca

|番号|項目|結果|内容|
|---|---|---|---|
|2|書き込み|OK|orb_red、ソース a89f9982ca、照合一致|
|3|起動・ID・BLE 開始|OK|ID=0, protocol=A3, 8 LEDs, IR 33%/38000Hz, colour restored, start=usb|
|4|USB・電池の電圧|OK|USB=5057mV BAT=4211mV|
|12|電池電圧の補正|OK|テスター 4222mV、raw 4201〜4203mV、offset 19mV（保存）|
|16|IR の受信雑音（1 台）|OK|静かな 10 秒で BAD +0、RX +0（どちらも 0 がよい）|
|17|IR の送受信（自分の反射、1 台）|NG|TX +8、自分の反射 SELF +0、BAD +0、MIX +0（反射が届かない：近づける、白い紙を敷く）|
