# RGB Relationship

**球を近づけると、色が混ざる。**

赤・緑・青の 3 つの光る球。持った人どうしが近づくと、赤外線で色を受け渡して新しい色が生まれます。振ると、生まれた色に戻ります。
ボタンも画面も使わず、**逆さにする・近づける・振る** という体の動きだけで他者と関われるデバイスです。

<p align="center">
  <img src="portfolio/cosense/images/real_exhibition_rgb_20261101.jpg" width="48%" alt="展示中の3つの球">
  <img src="portfolio/cosense/images/real_exhibition_mix_20261101.jpg" width="48%" alt="色が混ざった球">
</p>

- 制作：2026 年 10〜11 月（v2）。v1 は芝浦祭 2025
- 企画・回路/基板設計・3D CAD・3D プリント・ファームウェア・Web アプリ・組み立てまで 1 人で制作
- `Fusion` `KiCad` `ESP32-S3` `PlatformIO` `Web Bluetooth` `3D プリント`

---

## 遊び方

| 動作 | 何が起きるか |
|---|---|
| **あげる** | 球を逆さにすると、赤外線で自分の色を送り始める（約 5 秒で送りきって暗くなる） |
| **混ざる** | 近づけた相手の球は、受け取った色を自分の色に足していく。赤→緑で黄、赤→緑→青で白 |
| **戻る** | 振ると、3 秒かけて生まれた色（固有色）に戻る |
| **覚える** | 電源を切っても、混ざった色を覚えている |

<p align="center"><img src="portfolio/cosense/videos/app_demo.gif" width="360" alt="アプリで見た あげる→混ざる→戻る の流れ"></p>

## 仕組み

```text
[逆さにする] → 加速度センサ (MPU6050) が向きを判定
      ↓
[赤外線で送信] 38 kHz・独自形式（RGB ＋ 進行段階 ＋ CRC、54 bit）
      ↓
[相手が受信] 受け取った時間ぶん色を足す → 8 灯の LED がなめらかに変化
      ↓
[振る] 加速度の上下を 1 秒に 4 回 → 固有色へ戻る
```

- **近づいたときだけ混ざる**よう、IR の強さを実測で決定（デューティ 10 %：10 cm で 100 %、30 cm で 10 % 受信）
- **振る判定**は、振る・ぶつける・置くの加速度を記録して閾値を決定
- iPhone / PC から BLE で電池・状態を確認し、明るさや IR の強さを設定できる [Web パネル](Firmware_v2/panel/README_JA.md)

## ハードウェア

| 部分 | 内容 |
|---|---|
| 外球 | 直径 160 mm のアクリル球（すりガラス風に加工） |
| マイコン | Seeed Studio XIAO ESP32-S3 |
| センサ | MPU6050（GY-521） |
| 光 | WS2812B × 8 灯（赤道まわりに 45° おき） |
| 赤外線 | 送信 OSI5FU3A11C ／ 受信 TSOP38238（球のてっぺんの窓） |
| 電池 | 保護回路付き 1 セル LiPo 約 2000 mAh、USB-C 充電 |
| 基板（自作） | 中央 Rev G 60×38 mm ／ IR Rev E 12×24.2 mm ／ LED Rev G 20×18 mm × 8 枚 |
| 筐体 | 3D プリント（PLA）：赤道リングフレーム、中央ケース、IR 台座・ポートマスク・クリップ |

<p align="center">
  <img src="portfolio/cosense/images/fusion_02_side.png" width="32%" alt="Fusion 側面">
  <img src="portfolio/cosense/images/real_interior_complete_20261106.jpg" width="32%" alt="完成した内部">
  <img src="portfolio/cosense/images/pcb_central_revG_top.png" width="32%" alt="中央基板 Rev G">
</p>

## フォルダ構成

| フォルダ | 内容 |
|---|---|
| [`Firmware_v2/work/`](Firmware_v2/work/README_JA.md) | **現在のファームウェア**（PlatformIO、`orb_red` / `orb_green` / `orb_blue`） |
| [`Firmware_v2/panel/`](Firmware_v2/panel/README_JA.md) | BLE で状態を見る Web パネル（HTML 1 枚、Cloudflare Workers で公開） |
| [`Firmware_v2/`](Firmware_v2/README.md) | 実機の立ち上げ手順・試験記録・IR 受信テスター |
| [`Hardware_v2/`](Hardware_v2/README.md) | KiCad 基板（`central_base` / `ir_module` / `led_module`）と部品表 |
| [`Hardware_v2/CAD/`](Hardware_v2/CAD/README.md) | Fusion データ・STL・3MF（Ender-3 V3 ／ eSUN PLA Basic） |
| [`Hardware_v2/manufacturing/current/`](Hardware_v2/manufacturing/current/START_HERE_JA.md) | 基板発注データ（Gerber・BOM・CPL） |
| [`docs/`](docs/) | システム説明・組み立て手順・ねじ一覧・設計の経緯 |
| [`portfolio/`](portfolio/cosense/README_JA.md) | 作品紹介用の画像とその生成スクリプト |
| `src/` `include/` `test/` `platformio.ini` `IR_Protocol.md` | **v1 の元コード**（v2 とは通信形式が異なり互換性なし） |

主な資料：[部品と接続](Hardware_v2/PARTS_AND_CONNECTIONS_CURRENT.md) ／ [組み立て](docs/ASSEMBLY.md) ／ [ねじ一覧](docs/SCREWS_JA.md) ／ [設計の経緯](docs/DESIGN_HISTORY_JA.md) ／ [今後すること](docs/NEXT_STEPS.md)

## ファームウェアのビルド

```powershell
cd Firmware_v2/work
pio run -e orb_red -t upload     # 緑・青は orb_green / orb_blue
```

- ボードは XIAO ESP32-S3（pioarduino）。3 台とも同じコードで、`ORB_ID` だけが違います
- 詳しい設定・シリアルコマンド（`ir` `light` `cal` `forget` など）は [Firmware_v2/work/README_JA.md](Firmware_v2/work/README_JA.md)、試験手順は [TEST_GUIDE_JA.md](Firmware_v2/work/TEST_GUIDE_JA.md)
