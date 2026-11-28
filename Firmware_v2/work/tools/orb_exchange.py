"""RGBな関係：2〜3 台を USB で同時につなぎ、IR の受け渡しを確かめる（2026-10-24）。

  python tools/orb_exchange.py               # 全部の項目
  python tools/orb_exchange.py --only 3      # 3 番（届く距離）だけ
  python tools/orb_exchange.py --only 2 --pair red,blue   # 送り手と受け手を選ぶ
  python tools/orb_exchange.py --list

起動は tools/exchange.ps1。各球は orb_bringup.py の 1〜17 番に合格していること。
結果は Firmware_v2/validation/bringup/exchange.md に追記する。
"""
import argparse, datetime, re, sys, time

from orb_bringup import IDS, RESULTS, Orb, ask, do, esp_ports, go, probe_name, yes

BASE = {"red": (255, 0, 0), "green": (0, 255, 0), "blue": (0, 0, 255)}


def rgb(st):
    h = st.get("rgb") if st else None
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) if h else None

def gained(before, after, giver):
    """Share of the giver's colour the receiver took in (0..1), on the giver's own channel."""
    ch = BASE[giver].index(255)
    if not before or not after: return 0.0
    return max(0, after[ch] - before[ch]) / 255

def show(name, st):
    if not st: return f"{name}：（読めない）"
    return f"{name}：{st['state']:<9} rgb={st.get('rgb') or '------'} TX={st['tx']} RX={st['rx']} MIX={st['mix']} SELF={st['self']} BAD={st['bad']}"


def connect():
    orbs = {}
    for p in esp_ports():
        name = probe_name(p.device)
        if name in IDS and name not in orbs:
            o = Orb(name); o.serial_no = p.serial_number
            if o.open(5): orbs[name] = o
    return dict(sorted(orbs.items(), key=lambda kv: IDS[kv[0]]))

def fresh(orbs):
    """Every orb back to its base colour, counters noted."""
    for o in orbs.values(): o.command("forget")
    time.sleep(0.3)
    return {n: o.status() for n, o in orbs.items()}

def watch(orbs, giver, secs):
    """Poll all orbs until the giver has finished (EMPTY or MIXED again) or secs pass."""
    end, seen_giving, last = time.time() + secs, False, {}
    while time.time() < end:
        for n, o in orbs.items():
            st = o.status()
            if st: last[n] = st
        g = last.get(giver)
        print("\r  " + "  ".join(f"{n}:{last[n]['state'][:5]} {last[n].get('rgb') or ''}" for n in last), end="", flush=True)
        if g and g["state"] == "GIVING": seen_giving = True
        if seen_giving and g and g["state"] != "GIVING": break
    print()
    time.sleep(0.6)   # the receiver's 180 ms fade
    return {n: o.status() for n, o in orbs.items()}, seen_giving

def pour(orbs, giver, receiver, text, secs=12):
    before = fresh(orbs)
    go(text)
    after, gave = watch(orbs, giver, secs)
    for n in orbs: print("  " + show(n, after[n]))
    b, a = before[receiver], after[receiver]
    if not gave or not a or not b: return None
    return {"rx": a["rx"] - b["rx"], "mix": a["mix"] - b["mix"], "bad": a["bad"] - b["bad"],
            "share": gained(rgb(b), rgb(a), giver), "rgb": a.get("rgb"), "giver_state": after[giver]["state"]}


# ---------------------------------------------------------------- steps
def x_check(orbs, ctx):
    for n, o in orbs.items():
        st = o.status(); print("  " + show(n, st) + (f"  IR={st['duty']}%/{st['hz']}Hz" if st else ""))
        if not st or not st.get("rgb"): return "NG", f"{n} が古いファーム（rgb= がない）。bringup の 2 番で書き直す"
    irs = {(o.status() or {}).get("duty") for o in orbs.values()}
    note = "IR の設定は全台同じ" if len(irs) == 1 else "IR の設定が台ごとに違う（4 番で合わせる）"
    return "OK", f"{', '.join(orbs)}：{note}"

def x_pair(orbs, ctx):
    giver, receiver = ctx.get("pair") or list(orbs)[:2]
    print(f"  送り手 {giver}、受け手 {receiver}。受け手は表を上にして机に置く（IR の窓が上）。")
    r = pour(orbs, giver, receiver, f"{giver} を裏返し、{receiver} の窓の真上 10 cm に窓を向けて、7 秒そのまま持つ。そのあと表に戻す")
    if not r: return "NG", f"{giver} が送らなかった"
    note = f"{giver}→{receiver} 10 cm：RX +{r['rx']}、MIX +{r['mix']}、BAD +{r['bad']}、受け取り {r['share']:.0%}（{receiver} rgb={r['rgb']}）"
    return ("OK" if r["share"] >= 0.8 else "NG"), note

def x_partial(orbs, ctx):
    giver, receiver = ctx.get("pair") or list(orbs)[:2]
    r = pour(orbs, giver, receiver, f"{giver} を裏返して {receiver} の真上 10 cm に向け、2〜3 秒たったら横へ 1 m 離し、そのまま 7 秒まで逆さを続ける。そのあと表に戻す")
    if not r: return "NG", f"{giver} が送らなかった"
    note = f"途中で離す：受け取り {r['share']:.0%}（30〜70 % がよい）、MIX +{r['mix']}"
    return ("OK" if 0.15 <= r["share"] <= 0.85 else "NG"), note

def x_distance(orbs, ctx):
    giver, receiver = ctx.get("pair") or list(orbs)[:2]
    rows = []
    for d in (10, 30, 60, 100):
        if not yes(f"{d} cm を試す？（定規で窓どうしの距離を測る）"): continue
        r = pour(orbs, giver, receiver, f"{giver} を裏返し、{receiver} の窓の真上 {d} cm に向けて 7 秒持つ。そのあと表に戻す")
        rows.append(f"{d}cm={r['share']:.0%}(MIX{r['mix']},BAD{r['bad']})" if r else f"{d}cm=送らず")
        print(f"  → {rows[-1]}")
    duty = (list(orbs.values())[0].status() or {}).get("duty")
    return ("OK" if rows else "SKIP"), f"IR {duty}%：" + "、".join(rows) if rows else "測らなかった"

def x_tune(orbs, ctx):
    st = list(orbs.values())[0].status()
    print(f"  いまの IR：{st['duty']}%／{st['hz']}Hz。届きすぎるなら下げる（例 20 → 10 → 5）。")
    v = ask("全台に設定する値（例 '20' や '10 36000'、変えないなら空のまま Enter）：")
    if not v: return "SKIP", f"変更なし（{st['duty']}%／{st['hz']}Hz）"
    replies = [f"{n}：{o.command('ir ' + v)}" for n, o in orbs.items()]
    for r in replies: print("  " + r)
    ok = all("IR set" in r for r in replies)
    return ("OK" if ok else "NG"), f"ir {v} を全台に設定" + ("（保存）" if ok else "：" + " / ".join(replies))

def x_chain(orbs, ctx):
    if len(orbs) < 3: return "SKIP", "3 台そろっていない"
    a, b, c = list(orbs)
    fresh(orbs)
    print(f"  {a} → {b} → {c} と順に渡す。")
    go(f"{a} を裏返し、{b} の真上 10 cm で 7 秒。表に戻す")
    watch(orbs, a, 12)
    go(f"{b} を裏返し、{c} の真上 10 cm で 7 秒。表に戻す")
    after, _ = watch(orbs, b, 12)
    for n in orbs: print("  " + show(n, after[n]))
    col = rgb(after[c])
    if not col: return "NG", "読めない"
    has = [n for n, base in BASE.items() if col[base.index(255)] >= 128]
    return ("OK" if len(has) == 3 else "NG"), f"{c} rgb={after[c].get('rgb')}：{'＋'.join(has)} が入っている（3 色そろうと白に近い）"

STEPS = [
    ("つながっている球と設定", x_check),
    ("受け渡し（10 cm、最後まで）", x_pair),
    ("途中で離す", x_partial),
    ("届く距離（10/30/60/100 cm）", x_distance),
    ("IR の強さをそろえる", x_tune),
    ("3 台で順に回す", x_chain),
]


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(); ap.add_argument("--only", default=""); ap.add_argument("--list", action="store_true")
    ap.add_argument("--pair", default="", help="送り手,受け手（例 red,blue）")
    a = ap.parse_args()
    if a.list:
        for i, (t, _) in enumerate(STEPS, 1): print(f"{i}. {t}")
        return
    orbs = connect()
    print(f"つながっている球：{', '.join(orbs) or 'なし'}")
    if len(orbs) < 2: print("2 台以上を USB につなぎ、SW1 を RUN にする"); return
    picks = [int(x) for x in re.split(r"[,\s]+", a.only) if x] or list(range(1, len(STEPS) + 1))
    rows, ctx = [], {}
    if a.pair:
        pair = [x for x in re.split(r"[,\s]+", a.pair) if x]
        if len(pair) != 2 or any(x not in orbs for x in pair): print(f"--pair は つながっている 2 台（{', '.join(orbs)}）"); return
        ctx["pair"] = pair
    try:
        for i in picks:
            title, fn = STEPS[i - 1]
            print(f"\n[{i}/{len(STEPS)}] {title}")
            try: result, note = fn(orbs, ctx)
            except Exception as e: result, note = "NG", f"スクリプトの例外：{e!r}"
            rows.append((i, title, result, note))
            print(f"  {'✔' if result == 'OK' else '－' if result == 'SKIP' else '✘'} {result}：{note}")
            if result == "NG" and not yes("続ける？"): break
    except KeyboardInterrupt:
        print("\n中止した")
    finally:
        for o in orbs.values(): o.close()
    if rows:
        RESULTS.mkdir(parents=True, exist_ok=True)
        path = RESULTS / "exchange.md"
        head = "" if path.exists() else "# 2〜3 台の受け渡し\n\n`tools/orb_exchange.py` の記録。新しい結果が下に追記される。\n"
        text = [head, f"\n## {datetime.datetime.now():%Y-%m-%d %H:%M}　{', '.join(orbs)}\n", "|番号|項目|結果|内容|", "|---|---|---|---|"]
        text += [f"|{i}|{t}|{r}|{n.replace('|', '/')}|" for i, t, r, n in rows]
        with open(path, "a", encoding="utf-8") as f: f.write("\n".join(text) + "\n")
        print(f"\n結果 → {path}")

if __name__ == "__main__":
    main()
