"""Burn a mobile-safe CTA pill overlay onto 1080x1920 vertical videos via ffmpeg."""

import argparse
import os
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageFont

IG_TEXT = "LIKE & FOLLOW @CYCLING_AHEAD  |  NEXT BIG TECH ON CYCLE"
YT_TEXT = "LIKE & SUBSCRIBE  |  NEXT BIG TECH ON CYCLE"


def load_font(size: int) -> ImageFont.FreeTypeFont:
    for p in (
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def make_overlay_png(text: str, width: int, height: int, out_png: str) -> None:
    """Create a transparent PNG with a high-contrast top-safe-zone CTA pill."""
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    scale = width / 1080.0
    font_size = max(18, int(25 * scale))
    font = load_font(font_size)

    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]

    pad_x = int(28 * scale)
    pad_y = int(16 * scale)
    pill_w = tw + pad_x * 2
    pill_h = th + pad_y * 2
    x0 = (width - pill_w) // 2
    y0 = int(225 * (height / 1920.0))

    draw.rounded_rectangle(
        [(x0, y0), (x0 + pill_w, y0 + pill_h)],
        radius=pill_h // 2,
        fill=(11, 14, 20, 215),
        outline=(239, 68, 68, 255),
        width=max(2, int(3 * scale)),
    )
    # Small red indicator dot on left
    dot_r = max(5, int(7 * scale))
    dx = x0 + int(18 * scale)
    dy = y0 + pill_h // 2
    draw.ellipse([(dx - dot_r, dy - dot_r), (dx + dot_r, dy + dot_r)], fill=(239, 68, 68, 255))

    draw.text(
        (x0 + pad_x + int(6 * scale), y0 + pad_y - int(2 * scale)),
        text,
        font=font,
        fill=(255, 255, 255, 255),
    )
    img.save(out_png, format="PNG")


def get_video_size(video_path: str) -> tuple[int, int]:
    cmd = [
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height", "-of", "csv=s=x:p=0", video_path,
    ]
    out = subprocess.check_output(cmd, text=True).strip()
    w, h = out.split("x")
    return int(w), int(h)


def apply_overlay(video_in: str, video_out: str, platform: str = "instagram") -> None:
    text = IG_TEXT if platform == "instagram" else YT_TEXT
    w, h = get_video_size(video_in)
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
        png_path = tf.name
    try:
        make_overlay_png(text, w, h, png_path)
        cmd = [
            "ffmpeg", "-y", "-i", video_in, "-i", png_path,
            "-filter_complex", "[0:v][1:v]overlay=0:0:format=auto",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", video_out,
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    finally:
        if os.path.exists(png_path):
            os.remove(png_path)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--platform", choices=["instagram", "youtube"], default="instagram")
    args = parser.parse_args()
    apply_overlay(args.input, args.output, args.platform)
    print(f"Overlaid ({args.platform}): {args.output}")


if __name__ == "__main__":
    main()
