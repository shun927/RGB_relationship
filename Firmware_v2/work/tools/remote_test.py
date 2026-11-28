"""テレビなどのリモコンで、各球の IR 受光部（TSOP38238）が反応するかを 1 台ずつ確かめる（2026-10-24）。

  python tools/remote_test.py          # USB につながっている球を 1 台ずつ

リモコンも 38 kHz なので、受光部が生きていれば BAD（読めない信号）として必ず数が増える。
"""
import re, sys, time

from orb_bringup import go
from orb_exchange import connect

IRBAD = re.compile(r"IRBAD n=(\d+) .*?\[(\d+),(\d+)\]")


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    orbs = connect()
    print(f"つながっている球：{', '.join(orbs) or 'なし'}")
    for name, o in orbs.items():
        o.command("ir log on")
        print(f"\n■ {name}：ほかの球の IR は止めておく（裏返さない）")
        go(f"{name} の IR 基板の受光部（黒い部品）に、リモコンのボタンを押しながら 20 秒、正面・裏・横から向ける")
        a = o.status(); lines, end = [], time.time() + 20
        while time.time() < end:
            got = o.readlines(0.2) or []
            lines += [l for l in got if l.startswith("IRBAD")]
            print(f"\r  残り {max(end - time.time(), 0):4.1f} 秒　反応 {len(lines)} 回", end="", flush=True)
        b = o.status(); print()
        o.command("ir log off")
        starts = [m for m in (IRBAD.search(l) for l in lines) if m and 3000 <= int(m[2]) <= 10000]
        if a and b: print(f"  BAD +{b['bad'] - a['bad']}、RX +{b['rx'] - a['rx']}")
        if starts: print(f"  リモコンの信号の頭（NEC 9000 µs／家電協 3400 µs）を {len(starts)} 回受けた → 受光部は生きている")
        elif lines: print("  反応はあるが、リモコンらしい形ではない → 受光部の電源・向き・故障を疑う。例：" + lines[0][:80])
        else: print("  まったく反応しない → 受光部が向いていないか、壊れている")
    for o in orbs.values(): o.close()

if __name__ == "__main__":
    main()
