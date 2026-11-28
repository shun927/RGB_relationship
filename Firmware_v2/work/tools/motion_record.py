"""振る・ぶつけるなどの加速度を、操作ごとに区切って記録する（振りの判定の調整用、2026-10-24）。

  python tools/motion_record.py green        # Firmware_v2/validation/motion/green-<日時>.csv に保存

ファームの "motion raw"（20 ms ごとの x y z）を使う。各操作は Enter のあと 6 秒記録する。
"""
import csv, datetime, pathlib, sys, time

import serial
import serial.tools.list_ports as list_ports

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
OUT = pathlib.Path(__file__).resolve().parents[2] / "validation" / "motion"
SECS = 6.0
ACTIONS = [
    ("rest", "何もしない。表を上にして机に置いたまま"),
    ("shake_natural_1", "完成した球を振るつもりで、ふつうに振る（2〜3 秒）"),
    ("shake_natural_2", "もう一度、ふつうに振る"),
    ("shake_natural_3", "もう一度、ふつうに振る"),
    ("shake_small_fast", "小さく速く振る"),
    ("shake_large_slow", "大きくゆっくり振る"),
    ("bump_1", "手や物に 1 回ぶつける（球どうしが触れるくらい）"),
    ("bump_2", "もう一度 1 回ぶつける"),
    ("bump_3", "もう一度 1 回ぶつける"),
    ("set_down_1", "持ち上げて、机に強めに置く"),
    ("set_down_2", "もう一度、持ち上げて机に強めに置く"),
    ("tap_3", "机の上で、トントントンと 3 回たたく"),
    ("carry", "持ち上げて、歩くように運んで、置く"),
    ("flip_give", "ゆっくり裏返して 2 秒持ち、表に戻す（あげる動作）"),
]


def find_port():
    for p in list_ports.comports():
        if "303A" in (p.hwid or "").upper(): return p.device
    return None


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "orb"
    port = find_port()
    if not port: print("XIAO が USB に見えない（SW1 を RUN に）"); return
    s = serial.Serial(); s.port = port; s.baudrate = 115200; s.timeout = 0.05; s.dtr = True; s.rts = False; s.open()
    time.sleep(0.3)
    s.write(b"motion raw\n")
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}-{datetime.datetime.now():%Y%m%d-%H%M}.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["label", "t_ms", "x", "y", "z"])
        try:
            for i, (label, text) in enumerate(ACTIONS, 1):
                input(f"\n[{i}/{len(ACTIONS)}] {text}\n  → Enter を押したら 6 秒記録する ")
                s.reset_input_buffer(); buf, n, end = b"", 0, time.time() + SECS
                while time.time() < end:
                    buf += s.read(4096)
                    while b"\n" in buf:
                        line, buf = buf.split(b"\n", 1)
                        p = line.decode(errors="replace").split()
                        if len(p) == 5 and p[0] == "RAW":
                            w.writerow([label, p[1], p[2], p[3], p[4]]); n += 1
                    left = end - time.time()
                    print(f"\r  記録中… 残り {max(left, 0):3.1f} 秒（{n} 点）", end="", flush=True)
                print(f"\r  記録した：{n} 点（約 {n/SECS:.0f} 回/秒）          ")
                f.flush()
        except KeyboardInterrupt:
            print("\n中止した")
        finally:
            try: s.write(b"motion off\n"); time.sleep(0.2)
            except serial.SerialException: pass
            s.close()
    print(f"\n保存した：{path}")


if __name__ == "__main__":
    main()
