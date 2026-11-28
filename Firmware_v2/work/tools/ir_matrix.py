"""IR の送り手×受け手を全部の組み合わせで試し、受け手が受け取れない原因を記録する（2026-10-24）。

  python tools/ir_matrix.py            # 3 台なら 6 通り
  python tools/ir_matrix.py --cm 30    # 距離を指定（既定 10 cm）
  python tools/ir_matrix.py --pairs blue,red green,red   # 組み合わせを選ぶ

全台で "ir log on" にして、BAD になった信号の失敗箇所（IRBAD 行）も残す。
ログは Firmware_v2/validation/ir/matrix-<日時>.txt に保存する。
"""
import argparse, collections, datetime, itertools, re, sys, time

from orb_bringup import RESULTS, ask, go
from orb_exchange import connect, show

OUT = RESULTS.parent / "ir"
IRBAD = re.compile(r"IRBAD n=(\d+) at=(-?\d+) sym=(\d+)/(\d+) (\d+)/(\d+)(.*)")


def collect(orbs, secs, log, label):
    """Read every orb for secs; keep all lines; return the status lines seen last and IRBAD lines."""
    bad, end = collections.defaultdict(list), time.time() + secs
    while time.time() < end:
        for n, o in orbs.items():
            lines = o.readlines(0.05) or []
            for l in lines:
                log.write(f"{label}\t{n}\t{l}\n")
                if l.startswith("IRBAD"): bad[n].append(l)
    return bad

def summary(lines):
    """Where decode() gave up, as a short text: e.g. 'n=56:at=0 x5, n=12 x3'."""
    c = collections.Counter()
    for l in lines:
        m = IRBAD.match(l)
        if not m: continue
        n, at = int(m[1]), int(m[2])
        c[f"n={n}" + (f":at={at}" if n == 56 else "")] += 1
    return ", ".join(f"{k} x{v}" for k, v in c.most_common(4)) or "なし"


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(); ap.add_argument("--cm", type=int, default=10)
    ap.add_argument("--pairs", nargs="*", default=[], help="送り手,受け手 をいくつでも（例 blue,red green,red）")
    a = ap.parse_args()
    orbs = connect()
    print(f"つながっている球：{', '.join(orbs)}")
    if len(orbs) < 2: print("2 台以上を USB につなぐ"); return
    for o in orbs.values(): print("  " + (o.command("ir log on") or "（返事なし）"))
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"matrix-{datetime.datetime.now():%Y%m%d-%H%M}.txt"
    results = []
    with open(path, "w", encoding="utf-8") as log:
        try:
            pairs = [tuple(x.split(",")) for x in " ".join(a.pairs).replace(",", " , ").replace(" , ", ",").split()] or list(itertools.permutations(orbs, 2))
            for giver, receiver in pairs:
                if giver not in orbs or receiver not in orbs: print(f"  {giver},{receiver}：つながっていない"); continue
                for o in orbs.values(): o.command("forget")
                before = {n: o.status() for n, o in orbs.items()}
                others = [n for n in orbs if n not in (giver, receiver)]
                print(f"\n■ {giver} → {receiver}（{a.cm} cm）" + (f"　{', '.join(others)} は離しておく" if others else ""))
                go(f"{receiver} を表を上に置き、{giver} を裏返して窓を {receiver} の窓の真上 {a.cm} cm に向ける。7 秒持って表に戻す")
                bad = collect(orbs, 9.0, log, f"{giver}>{receiver}")
                after = {n: o.status() for n, o in orbs.items()}
                b, r = before[receiver], after[receiver]
                g0, g1 = before[giver], after[giver]
                if not (b and r and g0 and g1): print("  読めない"); continue
                row = {"giver": giver, "receiver": receiver, "tx": g1["tx"] - g0["tx"], "rx": r["rx"] - b["rx"],
                       "mix": r["mix"] - b["mix"], "bad": r["bad"] - b["bad"], "rgb": r.get("rgb"), "why": summary(bad[receiver]),
                       "self": g1["self"] - g0["self"], "gbad": g1["bad"] - g0["bad"]}
                results.append(row)
                print(f"  送った {row['tx']}、受け手 RX +{row['rx']} MIX +{row['mix']} BAD +{row['bad']}（{row['why']}）rgb={row['rgb']}")
                print(f"  送り手の受信：SELF +{row['self']} BAD +{row['gbad']}")
        except KeyboardInterrupt:
            print("\n中止した")
        finally:
            for o in orbs.values():
                o.command("ir log off"); o.close()
    if results:
        print("\n送り手 → 受け手：受け取った／送った（BAD）")
        for r in results: print(f"  {r['giver']:>5} → {r['receiver']:<5}：{r['rx']:>2}/{r['tx']:<2}（BAD {r['bad']}）{r['why']}")
        with open(RESULTS / "exchange.md", "a", encoding="utf-8") as f:
            f.write(f"\n## {datetime.datetime.now():%Y-%m-%d %H:%M}　IR の組み合わせ（{a.cm} cm、ログ {path.name}）\n\n|送り手|受け手|送った|RX|MIX|BAD|BAD の中身|受け手 rgb|\n|---|---|---|---|---|---|---|---|\n")
            for r in results:
                f.write(f"|{r['giver']}|{r['receiver']}|{r['tx']}|{r['rx']}|{r['mix']}|{r['bad']}|{r['why']}|{r['rgb']}|\n")
    print(f"\nログ → {path}")

if __name__ == "__main__":
    main()
