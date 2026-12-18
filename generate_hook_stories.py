"""Generate 50 bespoke 1080x1920 Instagram Story hook images for Reels 29-78."""

import json
import os
import re
import textwrap
from datetime import datetime, timedelta
from PIL import Image, ImageDraw, ImageFont

SCHEDULE_FILE = "reels_schedule.json"
STORIES_DIR = "stories"
WIDTH, HEIGHT = 1080, 1920


def load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    """Load a clean Windows sans-serif font, falling back to default."""
    candidates = (
        [
            r"C:\Windows\Fonts\segoeuib.ttf",
            r"C:\Windows\Fonts\arialbd.ttf",
            r"C:\Windows\Fonts\calibrib.ttf",
        ]
        if bold
        else [
            r"C:\Windows\Fonts\segoeui.ttf",
            r"C:\Windows\Fonts\arial.ttf",
            r"C:\Windows\Fonts\calibri.ttf",
        ]
    )
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def clean_text_for_font(text: str) -> str:
    """Strip emojis/non-BMP symbols that standard TTF fonts cannot render."""
    cleaned = re.sub(r"[^\x20-\x7E\u2013\u2014\u2019\u201C\u201D]+", " ", text)
    return re.sub(r"\s+", " ", cleaned).strip()


def pick_category(number: int, title: str) -> str:
    """Return a short category badge label for the Reel."""
    t = title.lower()
    if any(k in t for k in ("carbon", "torque", "crack", "steerer", "clamp", "paste")):
        return "CARBON BIKE SAFETY"
    if any(k in t for k in ("creak", "crank", "derailleur", "truing", "psi", "tire", "headset")):
        return "PRO MECHANIC TIP"
    if number >= 35 and number <= 62:
        return "CYCLIST REALITY"
    return "CYCLING SCIENCE"


def render_story_image(entry: dict, out_path: str) -> None:
    """Render a 1080x1920 dark-carbon + racing-red hook Story image."""
    img = Image.new("RGB", (WIDTH, HEIGHT), (11, 14, 20))
    draw = ImageDraw.Draw(img)

    # Subtle vertical gradient
    for y in range(0, HEIGHT, 4):
        ratio = y / HEIGHT
        r = int(11 + 8 * ratio)
        g = int(14 + 6 * ratio)
        b = int(20 + 10 * ratio)
        draw.rectangle([(0, y), (WIDTH, y + 4)], fill=(r, g, b))

    # Technical blueprint grid
    grid_color = (24, 32, 48)
    for x in range(0, WIDTH, 90):
        draw.line([(x, 0), (x, HEIGHT)], fill=grid_color, width=1)
    for y in range(0, HEIGHT, 90):
        draw.line([(0, y), (WIDTH, y)], fill=grid_color, width=1)

    # Diagonal racing red accent stripes (top-right & bottom-left)
    draw.polygon([(780, 0), (1080, 0), (1080, 220), (960, 220)], fill=(239, 68, 68))
    draw.polygon([(0, 1740), (140, 1740), (260, 1920), (0, 1920)], fill=(220, 38, 38))

    font_badge = load_font(30, bold=True)
    font_brand = load_font(34, bold=True)
    font_title = load_font(68, bold=True)
    font_sub = load_font(36, bold=False)
    font_cta = load_font(32, bold=True)

    # Top safe zone (y >= 260)
    draw.text((80, 260), "@CYCLING_AHEAD", font=font_brand, fill=(255, 255, 255))

    # Red "DROPPING IN 10 MIN" pill
    pill_box = [(80, 330), (540, 405)]
    draw.rounded_rectangle(pill_box, radius=36, fill=(239, 68, 68))
    draw.text((112, 348), "NEW REEL IN 10 MIN", font=font_badge, fill=(255, 255, 255))

    # Category tag
    cat = pick_category(entry["number"], entry["caption"])
    cat_box = [(80, 445), (500, 505)]
    draw.rounded_rectangle(cat_box, radius=14, outline=(239, 68, 68), width=3, fill=(20, 26, 38))
    draw.text((104, 458), f"#{entry['number']}  |  {cat}", font=load_font(26, bold=True), fill=(248, 113, 113))

    # Center Hero Card
    card_top, card_bottom = 560, 1340
    draw.rounded_rectangle(
        [(70, card_top), (1010, card_bottom)],
        radius=36,
        fill=(18, 22, 31),
        outline=(45, 55, 72),
        width=3,
    )
    # Left red accent bar inside card
    draw.rounded_rectangle(
        [(70, card_top), (92, card_bottom)],
        radius=10,
        fill=(239, 68, 68),
    )

    lines = [ln.strip() for ln in entry["caption"].splitlines() if ln.strip()]
    raw_title = clean_text_for_font(lines[0] if lines else entry["filename"])
    wrapped_title = textwrap.wrap(raw_title, width=20)[:5]

    y_cursor = card_top + 90
    for line in wrapped_title:
        draw.text((135, y_cursor), line, font=font_title, fill=(255, 255, 255))
        y_cursor += 90

    # Subtitle / teaser from 2nd paragraph of caption
    sub_raw = clean_text_for_font(lines[1] if len(lines) > 1 else "Watch the full breakdown in 10 minutes.")
    if len(sub_raw) > 120:
        sub_raw = sub_raw[:117].rsplit(" ", 1)[0] + "..."
    wrapped_sub = textwrap.wrap(sub_raw, width=38)[:4]

    y_cursor = max(y_cursor + 45, card_top + 480)
    for line in wrapped_sub:
        draw.text((135, y_cursor), line, font=font_sub, fill=(203, 213, 225))
        y_cursor += 50

    # Bottom safe-zone CTA (y = 1480..1580)
    sched_dt = datetime.fromisoformat(entry["scheduled_ist"])
    time_label = sched_dt.strftime("%I:%M %p IST  |  %d %b %Y").upper()
    draw.rounded_rectangle(
        [(80, 1450), (1000, 1560)],
        radius=28,
        fill=(239, 68, 68),
    )
    draw.text((130, 1484), f"GOES LIVE AT {time_label}", font=font_cta, fill=(255, 255, 255))

    draw.text(
        (210, 1610),
        "STAY TUNED ON @CYCLING_AHEAD",
        font=load_font(30, bold=True),
        fill=(148, 163, 184),
    )

    img.save(out_path, format="JPEG", quality=92, optimize=True)


def main() -> None:
    os.makedirs(STORIES_DIR, exist_ok=True)
    with open(SCHEDULE_FILE, "r", encoding="utf-8") as f:
        entries = json.load(f)

    for entry in entries:
        num = entry["number"]
        story_fname = f"story_{num:02d}.jpg"
        out_path = os.path.join(STORIES_DIR, story_fname)
        render_story_image(entry, out_path)

        reel_dt = datetime.fromisoformat(entry["scheduled_ist"])
        story_dt = reel_dt - timedelta(minutes=10)
        entry["story_filename"] = story_fname
        entry["story_scheduled_ist"] = story_dt.isoformat()
        entry.setdefault("story_published", False)
        entry.setdefault("ig_story_media_id", None)

    with open(SCHEDULE_FILE, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2, ensure_ascii=False)

    print(f"Generated {len(entries)} Story hook images in {STORIES_DIR}/ and updated {SCHEDULE_FILE}.")


if __name__ == "__main__":
    main()
