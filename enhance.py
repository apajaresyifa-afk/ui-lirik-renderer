import os
import subprocess
import urllib.request

MEDIA_URL = os.getenv("VIDEO_URL", "").strip()
MEDIA_TYPE = os.getenv("MEDIA_TYPE", "video").strip().lower()
PRESET = os.getenv("PRESET", "cinematic").strip().lower()
if not MEDIA_URL:
    raise RuntimeError("VIDEO_URL kosong.")

is_image = MEDIA_TYPE == "image"
input_path = "input.jpg" if is_image else "input.mp4"
output_path = "hasil_foto.jpg" if is_image else "hasil_hd.mp4"
urllib.request.urlretrieve(MEDIA_URL, input_path)

probe = subprocess.check_output([
    "ffprobe", "-v", "error", "-select_streams", "v:0",
    "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x", input_path
]).decode().strip()
iw, ih = [int(x) for x in probe.split("x")]

target_short = 1440 if is_image else 1080
if iw < ih:
    tw = max(iw, target_short); th = int(round(ih * (tw / iw) / 2)) * 2
elif iw > ih:
    th = max(ih, target_short); tw = int(round(iw * (th / ih) / 2)) * 2
else:
    tw = th = max(iw, target_short)

presets = {
    "cinematic": "eq=contrast=1.08:saturation=1.18:brightness=0.01,colorbalance=rs=-0.02:gs=0.01:bs=0.04:rh=0.04:gh=0.02:bh=-0.03,unsharp=5:5:0.9:5:5:0.0",
    "warm":      "eq=contrast=1.06:saturation=1.22:brightness=0.02,colorbalance=rs=0.05:gs=0.02:bs=-0.04:rh=0.06:gh=0.03:bh=-0.04,unsharp=5:5:0.8:5:5:0.0",
    "moody":     "eq=contrast=1.14:saturation=0.92:brightness=-0.02,colorbalance=rs=-0.03:gs=0.0:bs=0.06:rh=0.02:gh=0.0:bh=-0.02,unsharp=5:5:1.0:5:5:0.0",
    "tajam":     "eq=contrast=1.05:saturation=1.08:brightness=0.0,unsharp=5:5:1.3:5:5:0.0",
    "bright":    "eq=contrast=1.04:saturation=1.12:brightness=0.06:gamma=1.08,unsharp=5:5:0.7:5:5:0.0",
    "bw":        "hue=s=0,eq=contrast=1.16:brightness=0.01,unsharp=5:5:0.9:5:5:0.0",
}
vf = f"scale={tw}:{th}:flags=lanczos,{presets.get(PRESET, presets['cinematic'])}"

if is_image:
    subprocess.run(["ffmpeg", "-y", "-i", input_path, "-vf", vf, "-q:v", "2", output_path], check=True)
else:
    subprocess.run([
        "ffmpeg", "-y", "-i", input_path, "-vf", vf,
        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
        "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", output_path
    ], check=True)
