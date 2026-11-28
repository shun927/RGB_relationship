# 電源スイッチの確認

**現在のGY521版は[RGBSwitchCheckMPU.ino](arduino/RGBSwitchCheckMPU/RGBSwitchCheckMPU.ino)を開く。** 同じフォルダのapp.incとヘッダーも必要。全体を動かす場合は[RGBPowerCheckMPU.ino](arduino/RGBPowerCheckMPU/RGBPowerCheckMPU.ino)。
Arduino ESP32 3.3.2、XIAO ESP32-S3、USB CDC有効・Hardware CDC/JTAG・OPI PSRAMで、両方ビルド済み。今回実機に書き込んでいない。
build-check.ps1はビルドのみで自動書き込みしない。標準はMPU。旧LSMを使うときだけ-Imu LSMを指定する。

## すでに報告された試験

旧[RGBSwitchCheck.ino](arduino/RGBSwitchCheck/RGBSwitchCheck.ino)で、USBのOFF→休止→ON→EXT0復帰、20回反復、OFF起動がユーザー合格報告。
電池だけでUSBを外し、D7対GNDでOFF約0V→ON約3.3V→OFF→ONも合格報告。
[当時のログ](physical-usb-test-20261006.md)と[当時のソース・ビルド記録](validation.json)を保持。この記録を新しいMPUモジュールの実機合格へ読み替えない。

## 今残っていること

- GY521の実物で3.3V入力、レギュレータ後の電圧、I²Cアドレス0x68とSDA/SCLのHIGHを確認。
- 新MPU版でOFF時のIMU sleep読み戻しOK、ON復帰と通常の読取りを確認。
- GY521のPWR LEDとレギュレータ、IR受信部を含むOFF電流を測る。電池線に直列で測り、電流レンジで電池両端へ直接当てない。
- Q3/Q4で8灯の給電が切れる実負荷確認、OFF中の充電とUSB挿抜。

センサ未接続のI²Cエラー／ABSENTはXIAO単体試験では想定内で、センサ休止の合格ではない。GPIO44は制御信号、LED給電端子ではない。
スイッチはD3/GPIO4とGNDの接続がRUN、開放がOFF。書き込みは既存プログラムを上書きするので、戻すプログラムを保持して行う。
新構成の検査／[今後すること](../../docs/NEXT_STEPS.md)。
