"""RGBな関係：1 台ずつ、書き込みから実機確認までを順番に行う（2026-10-24）。

  python tools/orb_bringup.py red            # 最初から（red / green / blue）
  python tools/orb_bringup.py green --from 6 # 6 番から
  python tools/orb_bringup.py blue --only 12 # 12 番だけ
  python tools/orb_bringup.py red --list     # 手順の一覧

PlatformIO の Python（pyserial 入り）で動かす：tools/bringup.ps1 が呼び出す。
結果は Firmware_v2/validation/bringup/<色>.md に追記する。手順の説明は Firmware_v2/BRINGUP_JA.md。
"""
import argparse, datetime, hashlib, os, pathlib, re, subprocess, sys, time

import serial
import serial.tools.list_ports as list_ports

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
WORK = pathlib.Path(__file__).resolve().parents[1]          # Firmware_v2/work
RESULTS = WORK.parent / "validation" / "bringup"
BUILD = pathlib.Path(os.environ.get("LOCALAPPDATA", str(pathlib.Path.home()))) / "rgb-orb-build" / "work"
PIO = pathlib.Path.home() / ".platformio" / "penv" / "Scripts" / "pio.exe"
IDS = {"red": 0, "green": 1, "blue": 2}
STATUS = re.compile(
    r"^(?:FAULT\((?P<fault>[^)]*)\) )?(?P<name>red|green|blue) (?P<state>[A-Z]+) BAT=(?P<bat>\d+)mV (?P<pct>\d+)% "
    r"USB=(?P<usb>\d+)mV light=\d+% z=(?P<z>-?[\d.]+) IR=(?P<duty>\d+)%/(?P<hz>\d+)Hz "
    r"TX=(?P<tx>\d+) RX=(?P<rx>\d+) MIX=(?P<mix>\d+) SELF=(?P<self>\d+) BAD=(?P<bad>\d+)(?: rgb=(?P<rgb>[0-9A-F]{6}))?")


# ---------------------------------------------------------------- talking to the orb
def esp_ports():
    return [p for p in list_ports.comports() if "303A" in (p.hwid or "").upper()]   # Espressif USB-Serial/JTAG

def probe_name(device):
    """Which orb is on this port (red/green/blue), from its status line; None if silent."""
    try:
        s = serial.Serial(); s.port = device; s.baudrate = 115200; s.timeout = 0.1
        s.dtr = True; s.rts = False; s.open()
    except serial.SerialException:
        return None
    try:
        s.reset_input_buffer(); s.write(b"status\n"); buf, end = b"", time.time() + 2.5
        while time.time() < end:
            buf += s.read(512)
            for line in buf.decode(errors="replace").splitlines():
                m = STATUS.match(line.strip())
                if m: return m["name"]
    except serial.SerialException:
        pass
    finally:
        s.close()
    return None

def find_port(name=None, serial_no=None):
    """The port of this orb. With several XIAOs on USB, ask each one its name."""
    ports = esp_ports()
    if serial_no:
        ports = [p for p in ports if p.serial_number == serial_no]
        return ports[0] if ports else None
    if len(ports) <= 1 or not name: return ports[0] if ports else None
    for p in ports:
        if probe_name(p.device) == name: return p
    return None


class Orb:
    """USB-Serial/JTAG: the PC must assert DTR, or the XIAO sends nothing."""
    def __init__(self, name):
        self.name, self.s, self.lines = name, None, []
        self.serial_no = None   # USB serial number of this XIAO, fixed once found

    def port(self, ask_user=False):
        p = find_port(self.name, self.serial_no)
        if not p and ask_user and not self.serial_no and len(esp_ports()) > 1:
            # Several XIAOs and none answers with this name (not flashed yet): ask which one.
            ports = esp_ports()
            print(f"  XIAO が {len(ports)} 台つながっていて、{self.name} と名乗るものがない。")
            for i, q in enumerate(ports, 1): print(f"   {i}. {q.device}（シリアル {q.serial_number}、名前 {probe_name(q.device) or '不明'}）")
            pick = ask("書き込む XIAO の番号：")
            if pick.isdigit() and 1 <= int(pick) <= len(ports): p = ports[int(pick) - 1]
        if p and not self.serial_no: self.serial_no = p.serial_number
        return p.device if p else None

    def open(self, wait=20.0):
        end = time.time() + wait
        while time.time() < end:
            port = self.port()
            if port:
                try:
                    s = serial.Serial(); s.port = port; s.baudrate = 115200; s.timeout = 0.1
                    s.dtr = True; s.rts = False; s.open(); self.s = s; return True
                except serial.SerialException:
                    pass
            time.sleep(0.3)
        return False

    def close(self):
        if self.s:
            try: self.s.close()
            except Exception: pass
        self.s = None

    def readlines(self, secs):
        """Read for secs; returns the lines (also kept in self.lines). None if the port was lost."""
        out, buf, end = [], b"", time.time() + secs
        while time.time() < end:
            try:
                buf += self.s.read(512)
            except (serial.SerialException, AttributeError, TypeError):
                self.close(); return None
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                text = line.decode(errors="replace").strip()
                if text: out.append(text); self.lines.append(text)
        return out

    def drain(self):
        """Drop what piled up while waiting for the user (status lines every 2 s)."""
        try: self.s.reset_input_buffer()
        except (serial.SerialException, AttributeError): self.close()
        self.readlines(0.05)

    def send(self, text):
        try:
            self.s.write((text + "\n").encode()); return True
        except (serial.SerialException, AttributeError):
            self.close(); return False

    def command(self, text, secs=1.5):
        """Reply line to a command; reconnects once if USB dropped (None if it stays lost)."""
        r = self._command(text, secs)
        if r is None or r == "":
            if self.reconnect(): r = self._command(text, secs)
        return r

    def reconnect(self):
        """USB dropped or went silent: reopen the port (the XIAO may be rebooting)."""
        print("  （USB の返事がない。つなぎ直している…）")
        self.close(); time.sleep(1.0)
        if not self.open(15): print("  USB に戻らない。USB を挿し直す"); return False
        time.sleep(0.5); return True

    def _command(self, text, secs):
        if not self.s and not self.open(): return None
        self.drain()
        if not self.send(text): return None
        end = time.time() + secs
        while time.time() < end:
            lines = self.readlines(0.2)
            if lines is None: return None
            for l in lines:
                if not STATUS.match(l) and not l.startswith("STEP "): return l
        return ""

    def status(self):
        st = self._status()
        if st is None and self.reconnect(): st = self._status()
        return st

    def _status(self):
        if not self.s and not self.open(5): return None
        self.drain()
        if not self.send("status"): return None
        for _ in range(8):
            lines = self.readlines(0.2)
            if lines is None: return None
            for l in lines:
                m = STATUS.match(l)
                if m:
                    d = m.groupdict()
                    for k in ("bat", "pct", "usb", "duty", "hz", "tx", "rx", "mix", "self", "bad"): d[k] = int(d[k])
                    up = re.search(r" up=(\d+)s", l); d["up"] = int(up[1]) if up else None
                    d["z"] = float(d["z"]); return d
        return None

    def wait(self, pred, secs, note=None):
        """Poll the status until pred(status) or timeout; returns (ok, last status)."""
        end, last = time.time() + secs, None
        while time.time() < end:
            st = self.status()
            if st:
                last = st
                if note: print(f"\r  {st['state']:<9} z={st['z']:5.1f} TX={st['tx']:<4}", end="", flush=True)
                if pred(st):
                    if note: print()
                    return True, st
            else:
                time.sleep(0.3)
        if note: print()
        return False, last

    def reset_and_capture(self, secs=8.0):
        """Hard reset through RTS (EN) and return the boot lines."""
        port = self.port()
        if not port: return None
        self.close()
        s = serial.Serial(port, 115200); s.dtr = False; s.rts = True; time.sleep(0.1); s.rts = False; s.close()
        time.sleep(0.5)
        if not self.open(15): return None
        return self.readlines(secs)


# ---------------------------------------------------------------- prompts
def ask(text):
    return input(f"  {text} ").strip()

def yes(text):
    return ask(f"{text} [y/n]").lower().startswith("y")

def do(text):
    """The user does it first, then presses Enter."""
    ask(f"→ {text}（できたら Enter）")

def go(text):
    """The user presses Enter first, then does it while the script watches."""
    ask(f"→ Enter を押してから：{text}")

def show(st):
    if not st: return "（状態を読めない）"
    f = f"FAULT({st['fault']}) " if st["fault"] else ""
    return (f"{f}{st['state']} BAT={st['bat']}mV {st['pct']}% USB={st['usb']}mV z={st['z']:.1f} "
            f"IR={st['duty']}%/{st['hz']}Hz TX={st['tx']} RX={st['rx']} MIX={st['mix']} SELF={st['self']} BAD={st['bad']}")


# ---------------------------------------------------------------- steps: each returns (result, note)
def ready_to_give(orb):
    """EMPTY / RESETTING cannot give: go back to the base colour with forget."""
    st = orb.status()
    if st and st["state"] not in ("NORMAL", "MIXED"):
        print(f"  {st['state']} からは送れないので、forget で固有色に戻す")
        orb.command("forget"); st = orb.status()
    return st

def swings(lines):
    """(largest |a|, most swings counted in 1 s) from the SWING lines of the motion log."""
    peak, most = 0.0, 0
    for l in lines:
        m = re.match(r"SWING t=\d+ a=([\d.]+) \w+ n=(\d+)( SHAKE)?", l)
        if not m: continue
        peak = max(peak, float(m[1])); most = max(most, 4 if m[3] else int(m[2]))
    return peak, most

def s_prep(orb, ctx):
    print("  中央基板に次を付ける：XIAO（アンテナ付き）、GY521、電池（極性を確かめて J1 へ）、XIAO の BAT＋短線。")
    print("  LED 基板・IR 基板は、つないでいればその試験も行う（なければ飛ばす）。")
    ctx["battery"] = yes("電池の極性をテスターで確かめて、J1 につないだ？")
    ctx["led"] = yes("LED 基板（8 灯）はつないでいる？")
    ctx["ir"] = yes("IR 基板はつないでいる？")
    do("USB を PC につなぎ、SW1 を RUN にする")
    return "OK", f"電池={'あり' if ctx['battery'] else 'なし'} LED={'あり' if ctx['led'] else 'なし'} IR={'あり' if ctx['ir'] else 'なし'}"

def s_flash(orb, ctx):
    if not yes(f"{orb.name}（ORB_ID={IDS[orb.name]}）を書き込む？ 書き込まない場合は n"):
        return "SKIP", "書き込みなし"
    port = orb.port(ask_user=True)
    if not port: return "NG", "XIAO が USB に見えない（SW1 OFF で休止中か、USB 未接続）"
    orb.close()
    BUILD.mkdir(parents=True, exist_ok=True)
    rc = subprocess.run(["robocopy", str(WORK), str(BUILD), "/MIR", "/XD", ".pio", ".git", "/NFL", "/NDL", "/NJH", "/NJS"],
                        capture_output=True).returncode
    if rc >= 8: return "NG", f"作業用コピーに失敗（robocopy {rc}）"
    ctx["source"] = source_hash()
    env = dict(os.environ, PLATFORMIO_OFFLINE="1")
    print(f"  ビルドと書き込み（{BUILD}、{port}）… 1 分ほどかかる")
    p = subprocess.run([str(PIO), "run", "-e", f"orb_{orb.name}", "-t", "upload", "--upload-port", port],
                       cwd=BUILD, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    tail = "\n".join(p.stdout.splitlines()[-4:])
    if p.returncode != 0 or "Hash of data verified" not in p.stdout:
        print(p.stdout[-2000:], p.stderr[-2000:]); return "NG", "書き込み失敗"
    print("  " + tail.replace("\n", "\n  "))
    return "OK", f"orb_{orb.name}、ソース {ctx['source']}、照合一致"

def s_boot(orb, ctx):
    lines = orb.reset_and_capture()
    if lines is None: return "NG", "再起動後に USB が戻らない（SW1 が OFF？）"
    for l in lines:
        if not l.startswith("STEP "): print(f"  | {l}")
    banner = next((l for l in lines if l.startswith("RGB working firmware")), "")
    ble = next((l for l in lines if l.startswith("BLE ")), "")
    st = orb.status()
    print(f"  状態：{show(st)}")
    problems = []
    if f"ID={IDS[orb.name]}," not in banner: problems.append("起動表示の ID が違う／出ない")
    if "protocol=A3" not in banner: problems.append("プロトコルが A3 でない")
    if f"advertising: RGB-Orb-{orb.name}" not in ble: problems.append("BLE が始まらない")
    if not st: problems.append("状態を読めない")
    elif st["fault"]: problems.append(f"FAULT({st['fault']})")
    elif st["name"] != orb.name: problems.append(f"色の名前が {st['name']}")
    return ("NG", "、".join(problems)) if problems else ("OK", banner.split(": ", 1)[-1])

def s_power(orb, ctx):
    st = orb.status()
    if not st: return "NG", "状態を読めない"
    print(f"  USB={st['usb']}mV BAT={st['bat']}mV {st['pct']}%")
    notes = []
    if not 4700 <= st["usb"] <= 5300: notes.append(f"USB の電圧が範囲外（{st['usb']}mV）")
    if ctx.get("battery") and not 3300 <= st["bat"] <= 4300: notes.append(f"電池の電圧が範囲外（{st['bat']}mV）")
    if ctx.get("battery") and 3990 <= st["bat"] <= 4080:
        print("  注意：約 4.04V は、電池が外れているときに出る充電回路の値と同じ。J1 と BAT＋短線を確かめる。")
    return ("NG", "、".join(notes)) if notes else ("OK", f"USB={st['usb']}mV BAT={st['bat']}mV")

def s_commands(orb, ctx):
    checks = [("ir", "IR duty="), ("ir 0", "IR unchanged"), ("cal 9999", "cal refused"), ("help", "Commands:")]
    bad = []
    for cmd, want in checks:
        r = orb.command(cmd) or ""
        print(f"  {cmd!r:<12} → {r}")
        if want not in r: bad.append(cmd)
    return ("NG", "返事が違う：" + ", ".join(bad)) if bad else ("OK", (orb.command("ir") or "").strip())

def s_upright(orb, ctx):
    r = orb.command("forget") or ""
    print(f"  forget → {r}")
    do("表を上にして、平らな机に置く")
    ok, st = orb.wait(lambda s: s["z"] > 8.0, 5)
    if ok: return "OK", f"z={st['z']:.1f}"
    if st and st["z"] < -8.0: return "NG", f"z={st['z']:.1f}：向きが逆。-DORB_IMU_Z_SIGN=-1 でビルドし直す"
    return "NG", f"z が +9.8 付近にならない（{show(st)}）"

def s_full_pour(orb, ctx):
    before = orb.status()
    if before and before["state"] not in ("NORMAL", "MIXED"):
        return "NG", f"{before['state']} からは送れない。6 番（forget）からやり直す"
    go("裏返して、そのまま 7 秒持つ")
    ok, st = orb.wait(lambda s: s["state"] == "GIVING", 6, note=True)
    if not ok: return "NG", f"GIVING にならない（{show(st)}）"
    ok, st = orb.wait(lambda s: s["state"] == "EMPTY", 9, note=True)
    if not ok: return "NG", f"EMPTY にならない（{show(st)}）"
    sent = st["tx"] - before["tx"] if before else -1
    do("表に戻して机に置く")
    return ("OK" if sent >= 11 else "NG"), f"GIVING → EMPTY、TX +{sent}（全部送ると 11）"

def s_bumps(orb, ctx):
    st = orb.status()
    if not st or st["state"] != "EMPTY": return "NG", f"EMPTY から始める（{show(st)}）"
    go("12 秒の間に、手や物に 3 回ぶつけ、机に強めに 1 回置く。振らない")
    ok, st = orb.wait(lambda s: s["state"] != "EMPTY", 12, note=True)
    if ok: return "NG", f"ぶつけただけで {st['state']} になった。kShakeSwings を上げる"
    return "OK", "EMPTY のまま（ぶつけてもリセットしない）"

def s_shake(orb, ctx):
    st = orb.status()
    if st and st["state"] == "RESETTING":
        orb.wait(lambda s: s["state"] == "NORMAL", 5); st = orb.status()
    if st and st["state"] == "NORMAL":   # a base-colour orb has nothing to reset
        go("裏返して 1〜2 秒で戻す（MIXED にする）")
        ok, st = orb.wait(lambda s: s["state"] == "MIXED", 8, note=True)
        if not ok: return "NG", f"MIXED にならない（{show(st)}）"
    orb.command("motion on")
    for attempt in range(1, 4):
        mark = len(orb.lines)
        go(f"{attempt}/3 回目：完成した球を振るつもりで、2 秒ほど振る")
        ok, st = orb.wait(lambda s: s["state"] == "RESETTING", 8, note=True)
        peak, hits = swings(orb.lines[mark:])
        print(f"  揺れ：|a| 最大 {peak:.1f}、1 秒間の振れ {hits} 回（4 回で判定）")
        if ok: break
        print("  判定されなかった。もう一度、往復させるように振る。")
    orb.command("motion off")
    if not ok: return "NG", f"3 回とも RESETTING にならない（最後：|a| 最大 {peak:.1f}、振れ {hits} 回）"
    ok, st = orb.wait(lambda s: s["state"] == "NORMAL", 6, note=True)
    if not ok: return "NG", f"NORMAL に戻らない（{show(st)}）"
    do("振るのをやめて、机に置く")
    return "OK", f"{attempt} 回目で判定（|a| 最大 {peak:.1f}）、RESETTING → NORMAL"

def s_abort(orb, ctx):
    ready_to_give(orb)
    tx = []
    for i in range(3):
        st0 = orb.status()
        go(f"{i+1}/3：裏返して 1〜2 秒で戻す")
        ok, st = orb.wait(lambda s: s["state"] in ("GIVING", "MIXED") and s["tx"] > st0["tx"], 6, note=True)
        if not ok: return "NG", f"{i+1} 回目：送らない（{show(st)}）"
        ok, st = orb.wait(lambda s: s["state"] == "MIXED", 8, note=True)
        if not ok: return "NG", f"{i+1} 回目：MIXED にならない（{show(st)}）"
        tx.append(st["tx"])
    return "OK", "途中で戻しても毎回送った（TX " + " → ".join(map(str, tx)) + "）"

def wait_reconnect(orb, secs=40):
    orb.close(); time.sleep(1.0)
    return orb.open(secs)

def s_memory(orb, ctx):
    st = ready_to_give(orb)
    if not st or st["state"] != "MIXED":
        go("裏返して 1〜2 秒で戻す（MIXED にする）")
        ok, st = orb.wait(lambda s: s["state"] == "MIXED", 8, note=True)
        if not ok: return "NG", f"MIXED にならない（{show(st)}）"
    do("机に置いたまま SW1 を OFF → 5 秒待って RUN")
    if not wait_reconnect(orb): return "NG", "RUN にしても USB に戻らない"
    ok, st = orb.wait(lambda s: s["tx"] == 0, 10)
    if not ok: return "NG", f"再起動していない（{show(st)}）"
    return ("OK", "OFF → RUN で MIXED（色を覚えていた）") if st["state"] == "MIXED" else ("NG", f"{st['state']} で起動（色を忘れた）")

def s_calibrate(orb, ctx):
    if not ctx.get("battery", True): return "SKIP", "電池なし"
    raws = []
    for _ in range(5):
        r = orb.command("cal") or ""
        m = re.search(r"raw=(\d+)mV offset=(-?\d+)mV", r)
        if m: raws.append(int(m[1]))
        time.sleep(0.4)
    if not raws: return "NG", "cal の返事がない"
    print(f"  球の読み取り：{min(raws)}〜{max(raws)} mV（補正前）")
    v = ask("テスターで J1 の 2 本の足を測り、値を mV で入力（例 4218、飛ばすなら空のまま Enter）：")
    if not v: return "SKIP", f"補正なし（raw {min(raws)}〜{max(raws)}mV）"
    r = orb.command(f"cal {v}") or ""
    print(f"  → {r}")
    m = re.search(r"offset=(-?\d+)mV", r)
    return ("OK", f"テスター {v}mV、raw {min(raws)}〜{max(raws)}mV、offset {m[1]}mV（保存）") if "calibrated" in r else ("NG", r)

def s_battery_only(orb, ctx):
    if not ctx.get("battery", True): return "SKIP", "電池なし"
    st0 = ready_to_give(orb)
    if not st0: return "NG", "状態を読めない"
    print("  A：電池だけで動き続けるか")
    do("USB を抜く → 裏返して 1〜2 秒で戻す → USB をつなぐ")
    if not wait_reconnect(orb): return "NG", "USB に戻らない"
    ok, a = orb.wait(lambda s: True, 5)
    if not a or a["tx"] <= st0["tx"]: return "NG", f"A：TX が増えていない／再起動した（{st0['tx']} → {a and a['tx']}）"
    print(f"  A：TX {st0['tx']} → {a['tx']}、{a['state']}（再起動なし）")
    print("  B：電池だけで OFF → RUN")
    do("USB を抜く → SW1 OFF → 5 秒 → RUN → 10 秒待つ → USB をつなぐ")
    if not wait_reconnect(orb): return "NG", "USB に戻らない"
    ok, b = orb.wait(lambda s: True, 5)
    if not b or b["tx"] != 0: return "NG", f"B：再起動していない（{show(b)}）"
    if b["state"] != a["state"]: return "NG", f"B：{a['state']} だったのに {b['state']} で起動"
    return "OK", f"電池だけで動き続け（TX {st0['tx']}→{a['tx']}）、OFF→RUN で起動し {b['state']} を覚えていた"

def s_ble(orb, ctx):
    print(f"  iPhone の nRF Connect で RGB-Orb-{orb.name} を探して Connect。≡ のタブを開く。")
    if not yes(f"RGB-Orb-{orb.name} に接続できた？"): return "NG", "接続できない（アンテナを確かめる）"
    rssi = ask("1 枚目のタブ（電波）の dBm の値（例 -52、わからなければ空）：")
    pct = ask("Battery Level（2A19）の ↓ で読んだ値（例 100）：")
    if not yes("Status（7D3C0002）の ↓ で、状態が文字で読めた？（数字の列なら ” で UTF-8 にする）"):
        return "NG", "Status が読めない"
    print("  Command（7D3C0003）の ↑ で、UTF-8 で ir を送る。30 秒待つ。")
    orb.readlines(0.1); end = time.time() + 30
    while time.time() < end:
        lines = orb.readlines(0.5)
        if lines is None: return "NG", "USB が切れた"
        if any(l.startswith('BLE command "ir"') for l in lines):
            print("  受信した：BLE command \"ir\"")
            st = orb.status()
            note = f"RSSI {rssi or '?'}dBm、Battery {pct or '?'}%（球の値 {st['pct'] if st else '?'}%）、Status・Command OK"
            return "OK", note
    return "NG", "30 秒以内に Command が届かない"

def s_led(orb, ctx):
    if not ctx.get("led"): return "SKIP", "LED 基板なし"
    ok1 = yes("USB をつないでいる今、8 灯は消えている？（USB 中は止める仕様）")
    do("USB を抜く")
    ok2 = yes("8 灯が固有色で点いている？")
    go("裏返して、そのまま 7 秒持つ")
    ok3 = yes("約 5 秒かけて消えた？")
    do("表に戻して振る")
    ok4 = yes("約 3 秒で固有色に戻った？")
    do("USB をつなぐ")
    wait_reconnect(orb)
    bad = [n for n, ok in (("USB 中に消える", ok1), ("電池で点く", ok2), ("あげると消える", ok3), ("振ると戻る", ok4)) if not ok]
    return ("NG", "、".join(bad)) if bad else ("OK", "USB 中は消灯、電池で固有色、あげると消え、振ると戻る")

def s_ir_idle(orb, ctx):
    if not ctx.get("ir"): return "SKIP", "IR 基板なし"
    do("IR の窓を上に向けて机に置き、手を離す")
    a = orb.status(); orb.readlines(10); b = orb.status()   # keep reading: an unread port stalls the USB output
    if not a or not b: return "NG", "状態を読めない"
    bad, rx = b["bad"] - a["bad"], b["rx"] - a["rx"]
    return ("OK" if bad == 0 and rx == 0 else "NG"), f"静かな 10 秒で BAD +{bad}、RX +{rx}（どちらも 0 がよい）"

def s_ir_loop(orb, ctx):
    """One orb hears its own frames reflected from the desk: counted as SELF, not mixed."""
    if not ctx.get("ir"): return "SKIP", "IR 基板なし"
    st0 = ready_to_give(orb)
    if not st0: return "NG", "状態を読めない"
    print("  IR の窓は球の上側。裏返すと窓が下を向くので、机から 2〜5 cm 浮かせて持つ（机で光を跳ね返す）。")
    go("裏返して、机の上 2〜5 cm で 2 秒持ってから戻す")
    ok, st = orb.wait(lambda s: s["state"] == "GIVING", 6, note=True)
    if not ok: return "NG", f"GIVING にならない（{show(st)}）"
    ok, st = orb.wait(lambda s: s["state"] != "GIVING", 9, note=True)
    if not st: return "NG", "状態を読めない"
    sent, self_, bad = st["tx"] - st0["tx"], st["self"] - st0["self"], st["bad"] - st0["bad"]
    note = f"TX +{sent}、自分の反射 SELF +{self_}、BAD +{bad}、MIX +{st['mix'] - st0['mix']}"
    if st["mix"] != st0["mix"]: return "NG", note + "（自分の色を混ぜた）"
    return ("OK" if self_ > 0 else "NG"), note + ("" if self_ > 0 else "（反射が届かない：近づける、白い紙を敷く）")

STEPS = [
    ("準備（つなぐ部品の確認）", s_prep),
    ("書き込み", s_flash),
    ("起動・ID・BLE 開始", s_boot),
    ("USB・電池の電圧", s_power),
    ("USB コマンド", s_commands),
    ("IMU の向き（正立）", s_upright),
    ("あげる（逆さで全部送る）", s_full_pour),
    ("ぶつけてもリセットしない", s_bumps),
    ("振ってリセット", s_shake),
    ("途中で戻す（A1）", s_abort),
    ("色を覚える（OFF → RUN）", s_memory),
    ("電池電圧の補正", s_calibrate),
    ("電池だけで動く・起動する", s_battery_only),
    ("BLE（iPhone）", s_ble),
    ("LED", s_led),
    ("IR の受信雑音（1 台）", s_ir_idle),
    ("IR の送受信（自分の反射、1 台）", s_ir_loop),
]


# ---------------------------------------------------------------- results
def source_hash():
    h = hashlib.sha256()
    for p in sorted(list((WORK / "src").rglob("*")) + list((WORK / "include").rglob("*")) + [WORK / "platformio.ini"]):
        if p.is_file(): h.update(p.name.encode()); h.update(p.read_bytes())
    return h.hexdigest()[:10]

def save(name, rows, ctx):
    RESULTS.mkdir(parents=True, exist_ok=True)
    path = RESULTS / f"{name}.md"
    head = "" if path.exists() else f"# {name}（ORB_ID={IDS[name]}）の実機確認\n\n`tools/orb_bringup.py` の記録。新しい結果が下に追記される。\n"
    when = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    text = [head, f"\n## {when}　ソース {ctx.get('source') or source_hash()}\n", "|番号|項目|結果|内容|", "|---|---|---|---|"]
    text += [f"|{i}|{t}|{r}|{n.replace('|', '/')}|" for i, t, r, n in rows]
    with open(path, "a", encoding="utf-8") as f: f.write("\n".join(text) + "\n")
    return path

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("orb", choices=list(IDS))
    ap.add_argument("--from", dest="start", type=int, default=1)
    ap.add_argument("--only", type=str, default="")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.list:
        for i, (t, _) in enumerate(STEPS, 1): print(f"{i:2}. {t}")
        return
    # PowerShell turns "9,10" into an array and passes it on as "9 10": accept both.
    picks = [int(x) for x in re.split(r"[,\s]+", a.only) if x] or list(range(a.start, len(STEPS) + 1))
    orb, ctx, rows = Orb(a.orb), {}, []
    if 1 not in picks:      # later steps still need to know what is connected
        ctx["battery"] = yes("電池はつないでいる？")
        ctx["led"] = yes("LED 基板はつないでいる？")
        ctx["ir"] = yes("IR 基板はつないでいる？")
    print(f"\n=== {a.orb}（ORB_ID={IDS[a.orb]}）：{len(picks)} 項目 ===  途中でやめるときは Ctrl+C")
    try:
        for i in picks:
            title, fn = STEPS[i - 1]
            print(f"\n[{i}/{len(STEPS)}] {title}")
            if i > 2 and not orb.s and not orb.open(10):
                rows.append((i, title, "NG", "XIAO が USB に見えない")); print("  NG：XIAO が USB に見えない"); break
            try:
                result, note = fn(orb, ctx)
            except Exception as e:      # keep the record of the steps already done
                result, note = "NG", f"スクリプトの例外：{e!r}"
            rows.append((i, title, result, note))
            print(f"  {'✔' if result == 'OK' else '－' if result == 'SKIP' else '✘'} {result}：{note}")
            if result == "NG" and not yes("続ける？"):
                break
    except KeyboardInterrupt:
        print("\n中止した")
    finally:
        orb.close()
    if rows:
        path = save(a.orb, rows, ctx)
        ng = [r for r in rows if r[2] == "NG"]
        print(f"\n結果：OK {sum(r[2]=='OK' for r in rows)}、NG {len(ng)}、SKIP {sum(r[2]=='SKIP' for r in rows)} → {path}")

if __name__ == "__main__":
    main()
