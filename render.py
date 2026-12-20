import json
import os
import subprocess
import urllib.request
from playwright.sync_api import sync_playwright

SONG_TITLE = os.getenv("SONG_TITLE", "Negoro Angin")
ARTIST = os.getenv("ARTIST", "Denny Caknan")
WATERMARK = os.getenv("WATERMARK", "_asmsyf")
LYRICS_RAW = os.getenv(
    "LYRICS",
    "Angin wengi teko nggowo cerito|"
    "Rasane wis ra mungkin bali|"
    "Wis bedo semenjak jarak teko|"
    "Aku kudu kuat njogo ati|"
    "Mung iso ndungo soko kene|"
    "Mugo kowe sehat lan bahagia|"
    "Senajan adoh ning kono|"
    "Roso iki tetep ora ilang"
)
AUDIO_URL = os.getenv("AUDIO_URL", "").strip()
FPS = int(os.getenv("FPS", "30"))
DEFAULT_DURATION = float(os.getenv("DURATION", "32"))
WIDTH, HEIGHT = 1080, 1080

os.makedirs("frames", exist_ok=True)

audio_path = None
if AUDIO_URL:
    ext = ".m4a" if ".m4a" in AUDIO_URL.lower() else ".ogg" if ".ogg" in AUDIO_URL.lower() else ".mp3"
    audio_path = f"input_audio{ext}"
    print("Mengunduh audio dari URL...")
    urllib.request.urlretrieve(AUDIO_URL, audio_path)
else:
    for candidate in ("lagu.mp3", "lagu.m4a", "lagu.wav", "lagu.ogg"):
        if os.path.exists(candidate):
            audio_path = candidate
            break

duration = DEFAULT_DURATION
if audio_path and os.path.exists(audio_path):
    try:
        out = subprocess.check_output([
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", audio_path
        ]).decode().strip()
        duration = max(8.0, float(out))
        print(f"Audio ditemukan: {audio_path} ({duration:.2f} detik)")
    except Exception as e:
        print(f"Gagal membaca durasi audio: {e}")

lines = [x.strip() for x in LYRICS_RAW.replace("\n", "|").split("|") if x.strip()]
if not lines:
    lines = ["Lirik belum diisi"]
while len(lines) < 8:
    lines.append(lines[-1])
lines = lines[:8]

payload = {
    "title": SONG_TITLE,
    "artist": ARTIST,
    "watermark": WATERMARK,
    "duration": duration,
    "lines": lines,
}

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8">
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 1080px; height: 1080px; overflow: hidden;
    background: #05070b; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    color: #fff; position: relative;
  }
  .scene {
    position: absolute; inset: 0; width: 1080px; height: 1080px;
    opacity: 0; transform-origin: center center; will-change: transform, opacity, filter;
    overflow: hidden;
  }
  .word { display: inline-block; white-space: nowrap; margin-right: 0.28em; }
  .char { display: inline-block; opacity: 0; }
  .fade-black {
    position: absolute; inset: 0; background: #000; opacity: 0; pointer-events: none; z-index: 99;
  }

  .s1 { background: radial-gradient(circle at 60% 45%, #162436 0%, #0d1520 65%, #090e16 100%); }
  .s1-grid {
    position: absolute; inset: -100px;
    background-image:
      linear-gradient(rgba(255,255,255,0.04) 2px, transparent 2px),
      linear-gradient(90deg, rgba(255,255,255,0.04) 2px, transparent 2px);
    background-size: 90px 90px; transform: rotate(-14deg);
  }
  .s1-search {
    position: absolute; top: 150px; left: 76px; right: 76px;
    background: #1f242d; border: 1px solid #323947; border-radius: 56px;
    padding: 30px 42px; font-size: 40px; font-weight: 600;
    box-shadow: 0 24px 60px rgba(0,0,0,0.55); display: flex; align-items: center; gap: 22px;
  }
  .s1-pill {
    position: absolute; top: 295px; left: 76px;
    background: #1a212b; border: 1px solid #2e3848; border-radius: 30px;
    padding: 14px 28px; font-size: 26px; color: #9ec5fe; font-weight: 600;
  }
  .s1-sheet {
    position: absolute; left: 0; right: 0; bottom: 0; height: 270px;
    background: #151921; border-top-left-radius: 42px; border-top-right-radius: 42px;
    padding: 38px 72px; border-top: 1px solid #2b3342;
  }

  .s2 { background: linear-gradient(180deg, #1b3a2b 0%, #121212 48%, #0a0a0a 100%); padding: 110px 80px; }
  .s2-head { display: flex; align-items: center; gap: 28px; margin-bottom: 64px; }
  .s2-art {
    width: 116px; height: 116px; border-radius: 18px;
    background: linear-gradient(135deg, #1db954, #0f5f2b);
    display: flex; align-items: center; justify-content: center; font-size: 52px; font-weight: 800;
  }
  .s2-card {
    background: #1e4b34; border-radius: 34px; padding: 64px 56px;
    box-shadow: 0 30px 70px rgba(0,0,0,0.5);
  }
  .s2-lyric { font-size: 62px; font-weight: 800; line-height: 1.28; letter-spacing: -0.02em; }

  .s3 { background: #000; padding: 120px 64px; }
  .s3-title { font-size: 72px; font-weight: 800; margin-bottom: 36px; }
  .s3-group { background: #1c1c1e; border-radius: 28px; overflow: hidden; margin-bottom: 34px; }
  .s3-row {
    padding: 34px 36px; display: flex; align-items: center; justify-content: space-between;
    border-bottom: 1px solid #2c2c2e; font-size: 36px;
  }
  .s3-row:last-child { border-bottom: none; }
  .s3-toggle {
    width: 96px; height: 56px; border-radius: 30px; background: #34c759;
    position: relative; flex-shrink: 0;
  }
  .s3-knob {
    width: 48px; height: 48px; border-radius: 50%; background: #fff;
    position: absolute; top: 4px; left: 4px; box-shadow: 0 4px 10px rgba(0,0,0,0.3);
  }

  .s4 { background: #0b141a; padding: 90px 64px; }
  .s4-top {
    display: flex; align-items: center; gap: 24px; padding-bottom: 32px;
    border-bottom: 1px solid #202c33; margin-bottom: 120px;
  }
  .s4-avatar {
    width: 78px; height: 78px; border-radius: 50%; background: linear-gradient(135deg,#00a884,#005c4b);
    display: flex; align-items: center; justify-content: center; font-size: 32px; font-weight: 800;
  }
  .s4-bubble-in {
    background: #202c33; border-radius: 28px 28px 28px 6px; padding: 34px 42px;
    max-width: 820px; font-size: 40px; line-height: 1.35; margin-bottom: 36px;
  }
  .s4-bubble-out {
    background: #005c4b; border-radius: 28px 28px 6px 28px; padding: 36px 44px;
    max-width: 860px; margin-left: auto; font-size: 44px; font-weight: 600;
    line-height: 1.35; position: relative;
  }
  .s4-heart {
    position: absolute; right: 24px; bottom: -26px; background: #202c33;
    border-radius: 30px; padding: 6px 18px; font-size: 34px; border: 2px solid #0b141a;
  }

  .s5 { background: #000; padding: 110px 70px; }
  .s5-search {
    background: #16181c; border-radius: 50px; padding: 26px 38px;
    font-size: 34px; color: #71767b; margin-bottom: 48px;
  }
  .s5-box { background: #16181c; border-radius: 32px; padding: 42px 46px; border: 1px solid #2f3336; }
  .s5-trend-title { font-size: 46px; font-weight: 800; margin-bottom: 34px; }
  .s5-item { padding: 28px 0; border-top: 1px solid #2f3336; }
  .s5-active { font-size: 46px; font-weight: 800; color: #1d9bf0; line-height: 1.3; margin-top: 8px; }

  .s6 { background: #111317; padding: 80px 64px; }
  .s6-bar {
    display: flex; justify-content: space-between; font-size: 26px; color: #94a3b8;
    padding-bottom: 24px; border-bottom: 1px solid #272c36; margin-bottom: 36px;
  }
  .s6-preview {
    background: #07080a; border: 2px solid #2d3748; border-radius: 22px;
    height: 410px; display: flex; flex-direction: column; align-items: center;
    justify-content: center; padding: 40px 60px; text-align: center; margin-bottom: 36px;
  }
  .s6-graph {
    background: #181b21; border: 1px solid #2c3340; border-radius: 22px;
    height: 300px; position: relative; padding: 28px; overflow: hidden;
  }
  .s6-playhead {
    position: absolute; top: 0; bottom: 0; width: 4px; background: #ef4444; left: 0;
  }

  .s7 {
    background: linear-gradient(135deg, #647dee 0%, #7f53ac 50%, #3b4b75 100%);
    display: flex; align-items: center; justify-content: center; padding: 80px;
  }
  .s7-win {
    width: 900px; background: #c0c0c0; border: 4px solid #dfdfdf;
    border-right-color: #404040; border-bottom-color: #404040;
    box-shadow: 0 36px 80px rgba(0,0,0,0.45);
  }
  .s7-titlebar {
    background: linear-gradient(90deg, #000080, #1084d0); color: #fff;
    padding: 16px 24px; font-size: 28px; font-weight: 700; display: flex; justify-content: space-between;
  }
  .s7-ruler {
    background: #e5e5e5; color: #333; padding: 10px 26px; font-size: 20px;
    border-bottom: 2px solid #808080; letter-spacing: 14px; font-family: monospace;
  }
  .s7-page {
    background: #fff; color: #111; min-height: 460px; padding: 64px 56px;
    font-family: "Courier New", monospace; font-size: 50px; font-weight: 700; line-height: 1.45;
  }

  .s8 {
    background: radial-gradient(circle at 25% 20%, #b91c1c 0%, #6b0f1a 52%, #240509 100%);
    padding: 120px 82px; display: flex; flex-direction: column; justify-content: center;
  }
  .s8-lyric { font-size: 68px; font-weight: 800; line-height: 1.24; letter-spacing: -0.025em; margin-bottom: 70px; }
  .s8-progress-bg { width: 100%; height: 10px; background: rgba(255,255,255,0.22); border-radius: 10px; overflow: hidden; }
  .s8-progress-fill { height: 100%; background: #fff; width: 0%; border-radius: 10px; }
  .s8-footer {
    position: absolute; bottom: 84px; left: 82px; right: 82px;
    display: flex; justify-content: space-between; font-size: 28px; color: rgba(255,255,255,0.72);
  }
</style>
</head>
<body>
  <div id="stage"></div>
  <div id="fadeBlack" class="fade-black"></div>
<script>
const DATA = __DATA__;
const stage = document.getElementById("stage");
const segLen = DATA.duration / 8;

function makeKineticWords(text, clsPrefix) {
  return text.split(" ").map((w, wi) => {
    const chars = w.split("").map((ch, ci) =>
      `<span class="char ${clsPrefix}-c" data-wi="${wi}" data-ci="${ci}">${ch}</span>`
    ).join("");
    return `<span class="word ${clsPrefix}-w" data-wi="${wi}">${chars}</span>`;
  }).join(" ");
}

stage.innerHTML = `
  <section class="scene s1" id="s0">
    <div class="s1-grid"></div>
    <div class="s1-search">
      <span style="color:#4285f4;font-size:44px">⌕</span>
      <div>${makeKineticWords(DATA.lines[0], "k0")}</div>
    </div>
    <div class="s1-pill">📍 ${DATA.watermark} · ${DATA.title}</div>
    <svg viewBox="0 0 1080 1080" style="position:absolute;inset:0;pointer-events:none">
      <path id="s1route" d="M 190 710 Q 480 420 820 560" fill="none" stroke="#4da3ff" stroke-width="14" stroke-linecap="round" stroke-dasharray="900" stroke-dashoffset="900"/>
      <circle cx="820" cy="560" r="24" fill="#ea4335"/>
      <circle cx="820" cy="560" r="10" fill="#fff"/>
    </svg>
    <div class="s1-sheet">
      <div style="font-size:42px;font-weight:700;margin-bottom:10px">${DATA.title}</div>
      <div style="font-size:28px;color:#9aa0a6">${DATA.artist} · Mode Gelap</div>
    </div>
  </section>

  <section class="scene s2" id="s1">
    <div class="s2-head">
      <div class="s2-art">♪</div>
      <div>
        <div style="font-size:42px;font-weight:800">${DATA.title}</div>
        <div style="font-size:28px;color:#b3b3b3">Lirik · ${DATA.watermark}</div>
      </div>
    </div>
    <div class="s2-card">
      <div style="font-size:26px;color:#9ff7bd;font-weight:700;margin-bottom:26px">LIRIK DISINKRONKAN</div>
      <div class="s2-lyric">${makeKineticWords(DATA.lines[1], "k1")}</div>
    </div>
  </section>

  <section class="scene s3" id="s2">
    <div class="s3-title">Pengaturan</div>
    <div class="s3-group">
      <div class="s3-row">
        <div>
          <div style="font-weight:700">${DATA.watermark}</div>
          <div style="font-size:26px;color:#8e8e93">${DATA.artist} · ${DATA.title}</div>
        </div>
        <span style="color:#636366">›</span>
      </div>
    </div>
    <div class="s3-group">
      <div class="s3-row" style="gap:24px;align-items:center">
        <div style="font-weight:600;line-height:1.3">${makeKineticWords(DATA.lines[2], "k2")}</div>
        <div class="s3-toggle"><div class="s3-knob" id="s3knob"></div></div>
      </div>
      <div class="s3-row">
        <span>Status</span><span style="color:#34c759;font-weight:600">Terhubung</span>
      </div>
    </div>
  </section>

  <section class="scene s4" id="s3">
    <div class="s4-top">
      <div class="s4-avatar">A</div>
      <div>
        <div style="font-size:36px;font-weight:700">${DATA.watermark}</div>
        <div style="font-size:24px;color:#00a884">online</div>
      </div>
    </div>
    <div class="s4-bubble-in">lagi dengerin ${DATA.title} ya?</div>
    <div class="s4-bubble-out">
      ${makeKineticWords(DATA.lines[3], "k3")}
      <div class="s4-heart" id="s4heart">❤️</div>
    </div>
  </section>

  <section class="scene s5" id="s4">
    <div class="s5-search">Cari di X · ${DATA.watermark}</div>
    <div class="s5-box">
      <div class="s5-trend-title">Sedang hangat</div>
      <div class="s5-item" style="border-top:none">
        <div style="font-size:24px;color:#71767b">Musik · Tren di Indonesia</div>
        <div class="s5-active">${makeKineticWords(DATA.lines[4], "k4")}</div>
        <div style="font-size:24px;color:#71767b;margin-top:12px">12,4 rb postingan</div>
      </div>
      <div class="s5-item">
        <div style="font-size:24px;color:#71767b">Sedang tren · ${DATA.watermark}</div>
        <div style="font-size:34px;font-weight:700;margin-top:6px">${DATA.title} - ${DATA.artist}</div>
      </div>
    </div>
  </section>

  <section class="scene s6" id="s5">
    <div class="s6-bar">
      <span>${DATA.watermark}_ui_edit.drp</span>
      <span id="s6tc">00:00:00:00</span>
    </div>
    <div class="s6-preview">
      <div style="font-size:22px;color:#38bdf8;margin-bottom:20px;font-family:monospace">MediaOut1 · 1080×1080</div>
      <div style="font-size:52px;font-weight:800;line-height:1.25">${makeKineticWords(DATA.lines[5], "k5")}</div>
    </div>
    <div class="s6-graph">
      <svg viewBox="0 0 900 240" style="width:100%;height:100%">
        <path d="M 0 210 C 260 210, 320 35, 900 35" fill="none" stroke="#22d3ee" stroke-width="8"/>
        <circle cx="260" cy="195" r="10" fill="#fff"/>
        <circle cx="380" cy="52" r="10" fill="#fff"/>
      </svg>
      <div class="s6-playhead" id="s6play"></div>
    </div>
  </section>

  <section class="scene s7" id="s6">
    <div class="s7-win">
      <div class="s7-titlebar">
        <span>📝 ${DATA.watermark}_lirik.rtf - WordPad</span>
        <span>_ □ ×</span>
      </div>
      <div class="s7-ruler">1 2 3 4 5 6 7 8 9</div>
      <div class="s7-page">${makeKineticWords(DATA.lines[6], "k6")}</div>
    </div>
  </section>

  <section class="scene s8" id="s7">
    <div style="font-size:30px;opacity:0.78;margin-bottom:28px;font-weight:600">${DATA.title} — ${DATA.artist}</div>
    <div class="s8-lyric">${makeKineticWords(DATA.lines[7], "k7")}</div>
    <div class="s8-progress-bg"><div class="s8-progress-fill" id="s8prog"></div></div>
    <div class="s8-footer">
      <span>Apple Music</span>
      <span>${DATA.watermark}</span>
    </div>
  </section>
`;

const scenes = Array.from({length: 8}, (_, i) => document.getElementById(`s${i}`));
const fadeBlack = document.getElementById("fadeBlack");

function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
function smootherstep(x) { x = clamp(x, 0, 1); return x*x*x*(x*(x*6 - 15) + 10); }
function easeOutCubic(x) { x = clamp(x, 0, 1); return 1 - Math.pow(1 - x, 3); }
function easeOutBack(x) {
  x = clamp(x, 0, 1);
  const c1 = 1.70158, c3 = c1 + 1;
  return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2);
}

window.setTime = function(t) {
  const overlap = 0.36;
  scenes.forEach((el, i) => {
    const start = i * segLen;
    const end = (i + 1) * segLen;
    const inOp = i === 0 ? 1 : smootherstep((t - (start - overlap)) / overlap);
    const outOp = i === 7 ? 1 : smootherstep(((end + overlap) - t) / overlap);
    const op = clamp(Math.min(inOp, outOp), 0, 1);
    el.style.opacity = op;

    if (op > 0.001) {
      const p = clamp((t - start) / segLen, 0, 1);
      const sp = smootherstep(p);
      const sc = 1.04 + Math.sin(p * Math.PI) * 0.14;
      const tx = (i % 2 === 0 ? 1 : -1) * (1 - sp) * 26;
      const ty = (sp - 0.5) * -28;
      const rz = (i % 2 === 0 ? 1 : -1) * Math.sin(p * Math.PI) * 0.9;
      const blur = op < 0.99 ? (1 - op) * 6 : 0;
      el.style.transform = `translate3d(${tx}px, ${ty}px, 0) scale(${sc}) rotateZ(${rz}deg)`;
      el.style.filter = blur > 0.1 ? `blur(${blur.toFixed(2)}px)` : "none";

      const chars = el.querySelectorAll(`.k${i}-c`);
      const span = Math.max(0.9, segLen * 0.62);
      chars.forEach((c, idx) => {
        const delay = (idx / Math.max(1, chars.length)) * span;
        const cp = easeOutCubic((t - start - delay) / 0.32);
        c.style.opacity = cp;
        c.style.transform = `translateY(${(1 - cp) * 14}px) scale(${0.9 + 0.1 * cp})`;
      });

      if (i === 0) {
        document.getElementById("s1route").style.strokeDashoffset = 900 * (1 - easeOutCubic(p * 1.15));
      } else if (i === 2) {
        document.getElementById("s3knob").style.transform = `translateX(${40 * easeOutBack((t - start - 0.4) / 0.45)}px)`;
      } else if (i === 3) {
        document.getElementById("s4heart").style.transform = `scale(${easeOutBack((t - start - 0.7) / 0.45)})`;
      } else if (i === 5) {
        document.getElementById("s6play").style.left = `${p * 100}%`;
        const fr = Math.floor((t % 1) * 60);
        const sec = Math.floor(t) % 60;
        const mn = Math.floor(t / 60);
        document.getElementById("s6tc").textContent =
          `00:${String(mn).padStart(2,"0")}:${String(sec).padStart(2,"0")}:${String(fr).padStart(2,"0")}`;
      } else if (i === 7) {
        document.getElementById("s8prog").style.width = `${p * 100}%`;
      }
    }
  });

  const fadeStart = Math.max(0, DATA.duration - 1.5);
  fadeBlack.style.opacity = smootherstep((t - fadeStart) / 1.5);
};
</script>
</body>
</html>
"""

with open("scene.html", "w", encoding="utf-8") as f:
    f.write(HTML_TEMPLATE.replace("__DATA__", json.dumps(payload, ensure_ascii=False)))

total_frames = int(round(duration * FPS))
print(f"Render {total_frames} frame ({WIDTH}x{HEIGHT} @ {FPS}fps, durasi {duration:.2f}s)...")

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT})
    page.goto(f"file://{os.path.abspath('scene.html')}")

    for i in range(total_frames):
        t = i / FPS
        page.evaluate(f"window.setTime({t:.6f})")
        page.screenshot(path=f"frames/frame_{i:05d}.jpg", type="jpeg", quality=92)
        if i % (FPS * 5) == 0:
            print(f"Progress: {i}/{total_frames} frame")

    browser.close()

if audio_path and os.path.exists(audio_path):
    fade_start = max(0.0, duration - 1.5)
    subprocess.run([
        "ffmpeg", "-y",
        "-framerate", str(FPS),
        "-i", "frames/frame_%05d.jpg",
        "-i", audio_path,
        "-filter_complex", f"[1:a]afade=t=out:st={fade_start:.2f}:d=1.5[a]",
        "-map", "0:v", "-map", "[a]",
        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart",
        "hasil.mp4"
    ], check=True)
else:
    subprocess.run([
        "ffmpeg", "-y",
        "-framerate", str(FPS),
        "-i", "frames/frame_%05d.jpg",
        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "hasil.mp4"
    ], check=True)

print("SELESAI! hasil.mp4 siap.")
