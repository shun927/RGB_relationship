"""IR の強さを決める：強さを変えながら、近い距離と遠い距離で受け渡しを試す（2026-10-24）。

  python tools/ir_tune.py                   # 10 cm で届き、30 cm で届かない強さを探す
  python tools/ir_tune.py --near 10 --far 30

決めた値は全台に保存される（"ir <duty>"）。結果は validation/bringup/exchange.md に追記する。
"""
import argparse, datetime, sys

from orb_bringup import RESULTS, ask, yes
from orb_exchange import connect, pour


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(); ap.add_argument("--near", type=int, default=10); ap.add_argument("--far", type=int, default=30)
    a = ap.parse_args()
    orbs = connect()
    print(f"つながっている球：{', '.join(orbs)}")
    if len(orbs) < 2: print("2 台以上を USB につなぐ"); return
    giver, receiver = list(orbs)[:2]
    st = orbs[giver].status()
    print(f"送り手 {giver}、受け手 {receiver}。目標：{a.near} cm で届き（80 % 以上）、{a.far} cm で届かない（20 % 以下）")
    print(f"いまの IR：{st['duty']}%／{st['hz']}Hz")
    rows = []
    try:
        while True:
            v = ask("試す強さ（%）を入力（例 20、10、5。終わるなら空のまま Enter）：")
            if not v: break
            replies = [o.command(f"ir {v}") or "" for o in orbs.values()]
            if not all("IR set" in r for r in replies): print("  設定できなかった：" + " / ".join(replies)); continue
            result = {}
            for d in (a.near, a.far):
                r = pour(orbs, giver, receiver, f"{giver} を裏返し、{receiver} の窓の真上 {d} cm に窓をまっすぐ向けて 7 秒持つ。そのあと表に戻す")
                result[d] = r["share"] if r else None
                print(f"  → {v}%、{d} cm：" + (f"受け取り {r['share']:.0%}（MIX {r['mix']}、BAD {r['bad']}）" if r else "送らなかった"))
            near, far = result[a.near], result[a.far]
            ok = near is not None and far is not None and near >= 0.8 and far <= 0.2
            rows.append((v, near, far, ok))
            print(f"  {'◎ 目標どおり' if ok else '× 目標と違う'}：{a.near} cm {near if near is None else f'{near:.0%}'}、{a.far} cm {far if far is None else f'{far:.0%}'}")
            if ok and yes(f"{v}% に決める？（全台に保存済み）"): break
    except KeyboardInterrupt:
        print("\n中止した")
    finally:
        final = orbs[giver].status()
        for o in orbs.values(): o.close()
    if rows:
        with open(RESULTS / "exchange.md", "a", encoding="utf-8") as f:
            f.write(f"\n## {datetime.datetime.now():%Y-%m-%d %H:%M}　IR の強さ（{giver} → {receiver}、目標 {a.near} cm で届き {a.far} cm で届かない）\n\n|強さ|{a.near} cm|{a.far} cm|判定|\n|---|---|---|---|\n")
            for v, n, fr, ok in rows:
                f.write(f"|{v}%|{'-' if n is None else f'{n:.0%}'}|{'-' if fr is None else f'{fr:.0%}'}|{'目標どおり' if ok else '-'}|\n")
            if final: f.write(f"\n最後に全台へ保存した値：{final['duty']}%／{final['hz']}Hz\n")
    if final: print(f"\nいま全台に保存されている IR：{final['duty']}%／{final['hz']}Hz")

if __name__ == "__main__":
    main()
