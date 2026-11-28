# RGB Orb パネル（iPhone・PC で球の状態を見る）

`index.html` 1 枚だけのページ。球の BLE（電池残量・Status・Command）をそのまま使うので、ファームの変更はいらない。

- **見られるもの**：電池の残量と電圧（少ないと赤く出る、USB 給電中の表示）、状態（いつもの色／あげている／混ざった色／空っぽ／戻している）、いま出している色、受け渡しの回数（送った・受けた・混ぜた・自分の反射・読めない）、IR の強さ、向き、起動からの時間、最後の更新時刻、異常（FAULT）
- **できること**：IR の強さを変える、電池電圧の補正、覚えている色を消す、コマンドを送る
- 3 台までつなげる。切れたら自動でつなぎ直す。
- 「デモ」で、球をつながずに画面を試せる。
- 明るさ（5〜100 %）を変えられる。ファームが古い球では、スライダーは動かせない。

## 開き方

**公開先：https://rgb-orb-panel.sk42.workers.dev**（Cloudflare Workers、2026-10-28）

Web Bluetooth を使うので、**https** で配信されたページを、Bluetooth が使えるブラウザで開く。

- **iPhone**：App Store の **Bluefy**（無料）でページの URL を開く。Safari と Chrome（iPhone 版）は Bluetooth が使えない。
- **PC**：Chrome か Edge。手元で試すなら、このフォルダで `python -m http.server 8000` を動かし、`http://localhost:8000` を開く（localhost は https なしで使える）。

## 注意

- 球の Command は鍵なしで書き込める（ファームの仕様）。近くにいる人も同じページで IR の強さなどを変えられる。
- 休止中（SW1 が OFF）の球は見つからない。

## 公開しなおすとき

`index.html` を直したら、このフォルダで次を実行する（最初の 1 回は `npx wrangler@4 login` でログインする）。

```
npx wrangler@4 deploy
```

- 設定は `wrangler.jsonc`。公開されるのは `index.html` だけ（`.assetsignore` で、ほかのファイルを全部除いている）。
- 古い版を URL で開けないように、プレビュー URL は切ってある。
- `.wrangler/` には Cloudflare のアカウント情報が入るので、公開もコミットもしない（`.gitignore` 済み）。
