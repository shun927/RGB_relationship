"""Record the RGB Orb panel (demo mode) for the portfolio: screenshots + a scripted demo video.
The app file is not modified; a timeline is injected into the page only during recording."""
import sys, time, subprocess, shutil
from pathlib import Path
from playwright.sync_api import sync_playwright

APP = Path(r"C:\Users\popco\project\2026\RGB_relationship\Firmware_v2\panel\index.html").as_uri()
OUT = Path(r"C:\Users\popco\project\2026\RGB_relationship\portfolio\cosense\images")
VID = Path(r"C:\Users\popco\project\2026\RGB_relationship\portfolio\cosense\videos")
TMP = Path(sys.argv[1])
VID.mkdir(exist_ok=True)

CAPTION_CSS = """
#cap{position:fixed;left:50%;bottom:22px;transform:translateX(-50%);z-index:50;max-width:92%;
 background:rgba(244,244,246,.94);color:#0b0b0c;font:600 14px/1.4 'Hiragino Sans','Yu Gothic UI','Meiryo',sans-serif;
 padding:10px 16px;border-radius:999px;box-shadow:0 8px 30px rgba(0,0,0,.5);transition:opacity .35s;white-space:nowrap}
#cap.off{opacity:0}
"""

TIMELINE = r"""
(() => {
  const cap = document.createElement('div'); cap.id='cap'; cap.className='off'; document.body.appendChild(cap);
  const say = t => { if(!t){cap.className='off';return;} cap.textContent=t; cap.className=''; };
  const pick = k => { const b=[...document.querySelectorAll('#seg button')].find(x=>x.dataset.k===k); b && b.click(); window.scrollTo(0,0); };
  const S = k => orbs[k].s;
  const hex = (r,g,b) => [r,g,b].map(v=>Math.max(0,Math.min(255,Math.round(v))).toString(16).padStart(2,'0')).join('').toUpperCase();
  const fade = (k, from, to, ms, done) => { const n=Math.max(1,Math.round(ms/120)); let i=0;
    const id=setInterval(()=>{ i++; const f=i/n; S(k).rgb=hex(...from.map((v,j)=>v+(to[j]-v)*f)); renderAll(); if(i>=n){clearInterval(id); done&&done();} },120); };
  const T = [];
  const at = (ms, fn) => T.push([ms, fn]);
  // base: three orbs in their own colour, on battery
  const base = {red:[4105,72,'FF0000'], green:[3980,61,'00FF00'], blue:[4150,80,'0000FF']};
  for (const [k,[bat,pct,rgb]] of Object.entries(base))
    orbs[k] = {demo:true, slot:k, connected:true, t:Date.now(), s:{fault:null,name:k,state:'NORMAL',bat,pct,usb:410,z:9.8,duty:10,hz:38000,tx:0,rx:0,mix:0,self:0,bad:0,rgb,up:612,lv:39,dim:100}};
  selected='red'; document.querySelector('#main').dataset.slot=''; renderAll();
  at(300,  () => say('3つの球が、Bluetooth でつながっている'));
  at(2600, () => { pick('green'); });
  at(3800, () => { pick('blue'); });
  at(5000, () => { pick('red'); say('① 赤の球を逆さにすると、色を「あげる」'); });
  at(6200, () => { Object.assign(S('red'),{state:'GIVING', z:-9.6}); renderAll();
                   let n=0; const id=setInterval(()=>{ S('red').tx++; renderAll(); if(++n>=11) clearInterval(id); },450);
                   fade('red',[255,0,0],[0,0,0],5000,()=>{ S('red').state='EMPTY'; renderAll(); }); });
  at(8600, () => { pick('green'); say('② 近くの緑が受け取って、色が混ざっていく'); S('green').state='MIXED'; renderAll();
                   let n=0; const id=setInterval(()=>{ S('green').rx++; S('green').mix++; renderAll(); if(++n>=9) clearInterval(id); },420);
                   fade('green',[0,255,0],[255,255,0],3800); });
  at(13200, () => say('赤 ＋ 緑 → 黄。離れたあとも色は残る'));
  at(15600, () => { pick('red'); say('③ 空っぽになった赤を振ると…'); S('red').z=9.8; renderAll(); });
  at(17600, () => { S('red').state='RESETTING'; renderAll(); say('3 秒かけて、生まれた色へ戻る');
                    fade('red',[0,0,0],[255,0,0],3000,()=>{ S('red').state='NORMAL'; renderAll(); }); });
  at(21800, () => { say('明るさや IR の強さも、アプリから変えられる'); window.scrollTo({top:330,behavior:'smooth'}); });
  at(23000, () => { const r=document.querySelector('#lvs'); let v=39; const id=setInterval(()=>{ v+=3; r.value=v; r.dispatchEvent(new Event('input')); if(v>=75){clearInterval(id); r.dispatchEvent(new Event('change'));} },90); });
  at(25600, () => { window.scrollTo({top:0,behavior:'smooth'}); say(''); });
  at(26600, () => { pick('green'); });
  for (const [ms,fn] of T) setTimeout(fn, ms);
  return 28500;
})()
"""

def frames_to_mp4(frames, out):
    lst = TMP / "frames.txt"
    with open(lst, "w", encoding="utf-8") as f:
        for i, (p, t) in enumerate(frames):
            d = (frames[i+1][1] - t) if i + 1 < len(frames) else 0.1
            f.write(f"file '{p.as_posix()}'\nduration {d:.4f}\n")
        f.write(f"file '{frames[-1][0].as_posix()}'\n")
    subprocess.run(["ffmpeg","-loglevel","error","-y","-f","concat","-safe","0","-i",str(lst),
                    "-vf","fps=30,scale=trunc(iw/2)*2:trunc(ih/2)*2,format=yuv420p","-c:v","libx264","-crf","20",
                    "-movflags","+faststart",str(out)], check=True)

with sync_playwright() as p:
    br = p.chromium.launch(channel="msedge", headless=True)
    ctx = br.new_context(viewport={"width":390,"height":844}, device_scale_factor=2, color_scheme="dark", locale="ja-JP")
    pg = ctx.new_page()
    pg.goto(APP); pg.wait_for_load_state("networkidle"); time.sleep(0.8)
    # --- screenshots
    pg.screenshot(path=str(OUT/"app_00_not_connected.png"))
    pg.click("#demo"); time.sleep(3.2)          # wait for the toast to fade
    pg.screenshot(path=str(OUT/"app_02_red_mixed.png"))
    pg.screenshot(path=str(OUT/"app_01_overview.png"), full_page=True)
    pg.click("#seg button[data-k=green]"); time.sleep(0.9); pg.screenshot(path=str(OUT/"app_03_green_low_battery.png"))
    pg.click("#seg button[data-k=blue]"); time.sleep(0.9); pg.screenshot(path=str(OUT/"app_05_blue_usb.png"))
    pg.click("#seg button[data-k=red]"); time.sleep(0.5)
    pg.click("details summary"); time.sleep(0.4)
    pg.evaluate("document.querySelector('details').scrollIntoView({block:'start'})"); time.sleep(0.5)
    pg.screenshot(path=str(OUT/"app_04_settings.png"))
    # desktop-width view
    pg.set_viewport_size({"width":1280,"height":900}); pg.evaluate("window.scrollTo(0,0)"); time.sleep(0.6)
    pg.screenshot(path=str(OUT/"app_06_desktop.png"))
    # --- video
    pg.set_viewport_size({"width":390,"height":844})
    pg.goto(APP); pg.wait_for_load_state("networkidle"); time.sleep(0.6)
    pg.add_style_tag(content=CAPTION_CSS)
    fdir = TMP / "frames"; shutil.rmtree(fdir, ignore_errors=True); fdir.mkdir()
    total = pg.evaluate(TIMELINE) / 1000 + 0.3
    t0 = time.perf_counter(); frames = []; i = 0
    while (t := time.perf_counter() - t0) < total:
        fp = fdir / f"f{i:05d}.jpg"
        pg.screenshot(path=str(fp), type="jpeg", quality=90)
        frames.append((fp, t)); i += 1
    br.close()
print("frames", len(frames), "avg fps", round(len(frames)/total, 1))
frames_to_mp4(frames, VID/"app_demo.mp4")
print("ok")
