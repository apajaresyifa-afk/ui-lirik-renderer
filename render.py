import os
import subprocess
import time
from playwright.sync_api import sync_playwright

# Teks yang bisa diubah lewat GitHub Actions atau Bot WA nanti
JUDUL = os.getenv("SONG_TITLE", "Lagu Test")
LIRIK = os.getenv("LYRIC_TEXT", "Aku ingin membuat video lirik otomatis...")
DURASI = int(os.getenv("DURATION", "5"))  # detik (tes cepat 5 detik)
FPS = 30
WIDTH, HEIGHT = 1080, 1080

os.makedirs("frames", exist_ok=True)

html = f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<style>
  body {{
    margin: 0; width: {WIDTH}px; height: {HEIGHT}px;
    background: linear-gradient(135deg, #0f172a, #1e293b);
    color: white; font-family: sans-serif;
    display: flex; flex-direction: column;
    justify-content: center; align-items: center;
    text-align: center; overflow: hidden;
  }}
  h1 {{ font-size: 56px; margin: 0 0 24px 0; color: #38bdf8; }}
  p {{ font-size: 40px; padding: 0 80px; line-height: 1.4; opacity: 0; transition: none; }}
</style>
</head>
<body>
  <h1 id="title">{JUDUL}</h1>
  <p id="lyric">{LIRIK}</p>
  <script>
    window.setTime = function(t) {{
      const progress = Math.min(1, t / 1.5);
      const el = document.getElementById('lyric');
      el.style.opacity = progress;
      el.style.transform = `translateY(${{(1 - progress) * 40}}px)`;
    }};
  </script>
</body>
</html>
"""

with open("scene.html", "w", encoding="utf-8") as f:
    f.write(html)

total_frames = DURASI * FPS
print(f"Mulai render {total_frames} frame ({WIDTH}x{HEIGHT} @ {FPS}fps)...")

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT})
    page.goto(f"file://{os.path.abspath('scene.html')}")

    for i in range(total_frames):
        t = i / FPS
        page.evaluate(f"window.setTime({t})")
        page.screenshot(path=f"frames/frame_{i:04d}.png")

    browser.close()

print("Menggabungkan frame jadi MP4 dengan FFmpeg...")
subprocess.run([
    "ffmpeg", "-y",
    "-framerate", str(FPS),
    "-i", "frames/frame_%04d.png",
    "-c:v", "libx264",
    "-pix_fmt", "yuv420p",
    "hasil.mp4"
], check=True)

print("SELESAI! File tersimpan di hasil.mp4")
