"""TSOP 試験器の出力を表示する（Ctrl+C で終わり）。

  python monitor.py          # "TSOP tester" と名乗る XIAO を探す
  python monitor.py COM4     # ポートを指定
"""
import sys, time

import serial
import serial.tools.list_ports as list_ports

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def open_port(device):
    s = serial.Serial(); s.port = device; s.baudrate = 115200; s.timeout = 0.2
    s.dtr = True; s.rts = False; s.open(); return s   # USB-Serial/JTAG needs DTR


def find():
    for p in list_ports.comports():
        if "303A" not in (p.hwid or "").upper(): continue
        try:
            s = open_port(p.device)
        except serial.SerialException:
            continue
        buf, end = b"", time.time() + 3.5          # the tester prints "待機" every 3 s
        while time.time() < end: buf += s.read(512)
        if "待機".encode() in buf or b"TSOP tester" in buf: return s
        s.close()
    return None


def main():
    s = open_port(sys.argv[1]) if len(sys.argv) > 1 else find()
    if not s: print("TSOP 試験器が見つからない（USB を確かめる）"); return
    print(f"{s.port} を表示中。リモコンを TSOP に向けて押す。終わりは Ctrl+C\n")
    buf = b""
    try:
        while True:
            buf += s.read(512)
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                text = line.decode(errors="replace").strip()
                if text: print(f"{time.strftime('%H:%M:%S')}  {text}", flush=True)
    except KeyboardInterrupt:
        pass
    finally:
        s.close()


if __name__ == "__main__":
    main()
