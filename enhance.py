import sys
import subprocess

def get_filter(preset: str, is_image: bool) -> str:
    p = (preset or "tajam").lower().strip()

    # Upscale tajam (maks 1920px, tetap genap agar libx264 tidak error)
    base_scale = "scale='min(1920,trunc(iw*2/2)*2)':'min(1920,trunc(ih*2/2)*2)':flags=lanczos"

    presets = {
        "tajam": f"{base_scale},hqdn3d=1.5:1.5:6:6,unsharp=5:5:0.8:3:3:0.4,eq=contrast=1.06:saturation=1.08",
        "cinematic": f"{base_scale},eq=contrast=1.12:brightness=-0.02:saturation=0.92,colorbalance=rs=-0.03:bs=0.05:rm=0.04:bm=-0.03,unsharp=5:5:0.6:3:3:0.3",
        "warm": f"{base_scale},eq=contrast=1.05:saturation=1.12:brightness=0.02,colorbalance=rm=0.06:gm=0.02:bm=-0.05,unsharp=5:5:0.6:3:3:0.3",
        "moody": f"{base_scale},eq=contrast=1.16:brightness=-0.04:saturation=0.80,colorbalance=bs=0.06:gs=0.02:rs=-0.02,unsharp=5:5:0.6:3:3:0.3",
        "bright": f"{base_scale},eq=contrast=1.05:brightness=0.06:saturation=1.12,unsharp=5:5:0.7:3:3:0.3",
        "bw": f"{base_scale},hue=s=0,eq=contrast=1.18:brightness=-0.02,unsharp=5:5:0.7:3:3:0.3",
    }

    vf = presets.get(p, presets["tajam"])
    if not is_image:
        vf += ",scale=trunc(iw/2)*2:trunc(ih/2)*2"
    return vf


def main():
    if len(sys.argv) < 5:
        print("Usage: python3 enhance.py <image|video> <input> <output> <preset>")
        sys.exit(1)

    media_type = sys.argv[1].lower()
    src = sys.argv[2]
    dst = sys.argv[3]
    preset = sys.argv[4]

    is_image = media_type == "image"
    vf = get_filter(preset, is_image)

    if is_image:
        cmd = [
            "ffmpeg", "-y", "-i", src,
            "-vf", vf,
            "-q:v", "2",
            dst,
        ]
    else:
        cmd = [
            "ffmpeg", "-y", "-i", src,
            "-vf", vf,
            "-c:v", "libx264", "-preset", "fast", "-crf", "20",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k",
            "-movflags", "+faststart",
            dst,
        ]

    print("Menjalankan:", " ".join(cmd))
    subprocess.run(cmd, check=True)
    print("Selesai:", dst)


if __name__ == "__main__":
    main()
