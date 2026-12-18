"""Fetch YouTube videos scheduled Dec 18, 2026 - Jan 11, 2027 and generate 1080x1920 Story images."""

import json
import os
import sys
from datetime import datetime, timedelta, timezone

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(BASE_DIR, "..")))
from youtube_scheduler import get_youtube_service
from generate_hook_stories import render_story_image

IST = timezone(timedelta(hours=5, minutes=30))
START_IST = datetime(2026, 12, 18, 0, 0, tzinfo=IST)
END_IST = datetime(2027, 1, 11, 23, 59, tzinfo=IST)
STORIES_DIR = os.path.join(BASE_DIR, "stories")
OUTPUT_JSON = os.path.join(BASE_DIR, "stories_only_schedule.json")


def fetch_yt_window() -> list[dict]:
    """Fetch YouTube videos scheduled/published between Dec 18, 2026 and Jan 11, 2027."""
    yt = get_youtube_service()
    ch = yt.channels().list(part="contentDetails", mine=True).execute()
    pid = ch["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]

    vids, tok = [], None
    while True:
        pl = yt.playlistItems().list(
            part="contentDetails", playlistId=pid, maxResults=50, pageToken=tok
        ).execute()
        vids.extend([i["contentDetails"]["videoId"] for i in pl.get("items", [])])
        tok = pl.get("nextPageToken")
        if not tok:
            break

    items = []
    for i in range(0, len(vids), 50):
        resp = yt.videos().list(part="snippet,status", id=",".join(vids[i : i + 50])).execute()
        for v in resp.get("items", []):
            sn, st = v["snippet"], v["status"]
            pub = st.get("publishAt") or sn.get("publishedAt")
            dt_ist = datetime.fromisoformat(pub.replace("Z", "+00:00")).astimezone(IST)
            if START_IST <= dt_ist <= END_IST:
                items.append(
                    {
                        "youtube_id": v["id"],
                        "title": sn["title"].strip(),
                        "description": sn.get("description", "").strip(),
                        "video_scheduled_ist": dt_ist.isoformat(),
                    }
                )
    items.sort(key=lambda x: x["video_scheduled_ist"])
    return items


def main() -> None:
    os.makedirs(STORIES_DIR, exist_ok=True)
    yt_items = fetch_yt_window()
    entries = []

    for idx, item in enumerate(yt_items, start=1):
        fname = f"yt_story_{idx:02d}.jpg"
        out_path = os.path.join(STORIES_DIR, fname)
        video_dt = datetime.fromisoformat(item["video_scheduled_ist"])
        story_dt = video_dt - timedelta(minutes=10)

        caption = f"{item['title']}\n{item['description']}"
        render_entry = {
            "number": idx,
            "filename": fname,
            "caption": caption,
            "scheduled_ist": item["video_scheduled_ist"],
        }
        render_story_image(render_entry, out_path)

        entries.append(
            {
                "number": idx,
                "youtube_id": item["youtube_id"],
                "title": item["title"],
                "story_filename": fname,
                "video_scheduled_ist": item["video_scheduled_ist"],
                "story_scheduled_ist": story_dt.isoformat(),
                "story_published": False,
                "ig_story_media_id": None,
            }
        )

    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2, ensure_ascii=False)

    print(f"Generated {len(entries)} YouTube-synced Story images -> {OUTPUT_JSON}")
    if entries:
        print("First:", entries[0]["title"], "@", entries[0]["story_scheduled_ist"])
        print("Last: ", entries[-1]["title"], "@", entries[-1]["story_scheduled_ist"])


if __name__ == "__main__":
    main()
