# コードの確認と今後の作業

2026-10-09。元のコードを保持して作品の流れを確認し、会話で決めた改善をwork/へ実装した。原本と保存用コピーは変更していない。

|場所|用途|
|---|---|
|REVIEW_20261022_JA.md|**最終ハードとの照合（2026-10-22）**。直すべきIR送信停止の不具合A1など|
|REVIEW_JA.md|現行の動き、実装済みの機能、追加・改善候補|
|baseline-20261009/|この時点の保存用コピー。今後の実装では編集しない|
|[work/README_JA.md](work/README_JA.md)|改善版コードの動作・設定・ビルド方法|
|[BRINGUP_JA.md](BRINGUP_JA.md)|**3台を1台ずつ書き込み・確認する流れ**（スクリプト `work/tools/bringup.ps1`、結果は validation/bringup/）|
|[HARDWARE_TEST_LOG_JA.md](HARDWARE_TEST_LOG_JA.md)|実機試験の記録（2026-10-23〜）|
|[work/TEST_GUIDE_JA.md](work/TEST_GUIDE_JA.md)|到着した基板・完成内装で行う実機試験|
|baseline-manifest.json|19ファイルのSHA-256とコピーの一致確認|

元のプロジェクト直下のsrc/・include/・test/・platformio.ini・IR_Protocol.mdは変更していない。開始時には保存用・作業用とも19ファイルをバイト単位で複製した。baseline-manifest.jsonはその保存時点の記録であり、実装後のwork/との一致を示すものではない。work/には独立したplatformio.ini、src/、include/、test/がある。

改善版には繰り返し受信・5秒の混合・リセット中の受信停止・送信中の振り・低電池の減光/休止・OFF→RUNでの復帰を実装した。実機への書込みはしていない。作業用コピーには既存の旧構成向け試験も含まれるため、現在の基板でそれらをそのまま実行できるという意味ではない。

今後はwork/を作業場所とする。8灯WS2812B-V6、通常XIAO ESP32-S3、GY521 MPU6050を使用し、ORB_ID=0/1/2で赤/緑/青を選ぶ。新旧の通信形式は異なるため、受け渡しする球は改善版へそろえる。
