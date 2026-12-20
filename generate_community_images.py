"""Generate 1080x1080 Community Image Posts & A/B Image Poll visuals (for YouTube & Instagram)."""

import json
import os
import re
import textwrap
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PLAN_FILE = os.path.join(BASE_DIR, "community_posts_plan.json")
OUT_DIR = os.path.join(BASE_DIR, "community_images")
FRAMES_DIR = os.path.join(BASE_DIR, "frames")
SIZE = 1080

BG_CLIMB = r"C:\Users\karun\.gemini\antigravity\brain\81a1f6a2-3704-4e20-b186-1f8b3e99510f\cycling_story_bg_1797736092981.jpg"
BG_TECH = r"C:\Users\karun\.gemini\antigravity\brain\81a1f6a2-3704-4e20-b186-1f8b3e99510f\cycling_ahead_story_bg_1797736098211.jpg"
BG_NIGHT = r"C:\Users\karun\.gemini\antigravity\brain\81a1f6a2-3704-4e20-b186-1f8b3e99510f\night_ride_story_bg_motion_1797736119395.jpg"


def load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    cands = (
        [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"]
        if bold
        else [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]
    )
    for p in cands:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def clean_text(text: str) -> str:
    cleaned = re.sub(r"[^\x20-\x7E\u2013\u2014\u2019\u201C\u201D]+", " ", text)
    return re.sub(r"\s+", " ", cleaned).strip()


def make_square_bg(path: str) -> Image.Image:
    im = Image.open(path).convert("RGB")
    w, h = im.size
    side = min(w, h)
    im = im.crop(((w - side) // 2, (h - side) // 2, (w + side) // 2, (h + side) // 2))
    return im.resize((SIZE, SIZE), Image.Resampling.LANCZOS)


def render_square_card(badge: str, headline: str, sub: str, bg_img: Image.Image, out_path: str, accent=(239, 68, 68)) -> None:
    img = bg_img.copy().convert("RGBA")
    overlay = Image.new("RGBA", (SIZE, SIZE), (10, 14, 22, 165))
    img = Image.alpha_composite(img, overlay)
    draw = ImageDraw.Draw(img)

    # Border frame
    draw.rounded_rectangle([(36, 36), (SIZE - 36, SIZE - 36)], radius=32, outline=(*accent, 230), width=5)

    # Top badge
    draw.rounded_rectangle([(80, 90), (540, 152)], radius=30, fill=(*accent, 255))
    draw.text((110, 104), badge, font=load_font(28, True), fill=(255, 255, 255, 255))

    # Main headline
    wrapped = textwrap.wrap(clean_text(headline), width=22)[:5]
    y = 230
    for ln in wrapped:
        draw.text((80, y), ln, font=load_font(58, True), fill=(255, 255, 255, 255))
        y += 74

    # Subtext
    if sub:
        sub_wrap = textwrap.wrap(clean_text(sub), width=38)[:4]
        y = max(y + 30, 620)
        for ln in sub_wrap:
            draw.text((80, y), ln, font=load_font(32, False), fill=(203, 213, 225, 255))
            y += 44

    # Footer
    draw.text((80, SIZE - 115), "TAMIL INFOGRAPHIC  |  @CYCLING_AHEAD", font=load_font(26, True), fill=(148, 163, 184, 255))
    img.convert("RGB").save(out_path, format="JPEG", quality=92, optimize=True)


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    bgs = [make_square_bg(BG_CLIMB), make_square_bg(BG_TECH), make_square_bg(BG_NIGHT)]
    plan = json.load(open(PLAN_FILE, encoding="utf-8"))

    count = 0
    for item in plan:
        bg = bgs[item["day"] % 3]
        if item["type"] == "image":
            lines = [ln.strip() for ln in item["text"].splitlines() if ln.strip()]
            head = lines[0]
            sub = lines[1] if len(lines) > 1 else ""
            out = os.path.join(OUT_DIR, item["image_files"][0])
            render_square_card(f"CYCLING TECH  |  DAY {item['day']}", head, sub, bg, out)
            count += 1
        elif item["type"] == "image_poll":
            for idx, (fname, opt) in enumerate(zip(item["image_files"], item["options"])):
                label = "OPTION A" if idx == 0 else "OPTION B"
                accent = (239, 68, 68) if idx == 0 else (59, 130, 246)
                out = os.path.join(OUT_DIR, fname)
                render_square_card(label, opt, item["text"], bgs[(item["day"] + idx) % 3], out, accent=accent)
                count += 1
        elif item["type"] in ("text_poll", "quiz"):
            # Also generate a clean 1080x1080 visual card so Instagram can auto-post it too!
            card_name = f"yt_comm_card_{item['day']:02d}.jpg"
            opts_text = "   •   ".join(item["options"][:4])
            badge = "COMMUNITY POLL" if item["type"] == "text_poll" else "CYCLING QUIZ"
            render_square_card(badge, item["text"], opts_text, bg, os.path.join(OUT_DIR, card_name))
            item["ig_card_filename"] = card_name
            count += 1

    with open(PLAN_FILE, "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=2, ensure_ascii=False)
    print(f"Generated {count} 1080x1080 Community & Instagram engagement images in community_images/!")


if __name__ == "__main__":
    main()
