"""Sync YouTube Data API v3 videos & schedules into youtube_schedule.json for the dashboard."""

import json
import os
from datetime import datetime, timedelta, timezone

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from telegram_notify import send_telegram

SCOPES = ["https://www.googleapis.com/auth/youtube"]
OUTPUT_FILE = "youtube_schedule.json"
NOTIFIED_FILE = "telegram_notified_yt.json"
IST = timezone(timedelta(hours=5, minutes=30))


def get_youtube_service():
    """Authenticate headlessly using YOUTUBE_TOKEN_JSON env var or ../token.json."""
    raw = os.environ.get("YOUTUBE_TOKEN_JSON")
    if raw:
        info = json.loads(raw)
        creds = Credentials.from_authorized_user_info(info, SCOPES)
    else:
        token_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "token.json")
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())

    return build("youtube", "v3", credentials=creds)


def main() -> None:
    yt = get_youtube_service()
    ch = yt.channels().list(part="contentDetails,snippet", mine=True).execute()
    channel_item = ch["items"][0]
    uploads_pid = channel_item["contentDetails"]["relatedPlaylists"]["uploads"]

    video_ids = []
    next_tok = None
    # Fetch up to 100 latest uploads (covers all scheduled videos through Feb 10 + recent)
    while len(video_ids) < 100:
        pl = yt.playlistItems().list(
            part="contentDetails",
            playlistId=uploads_pid,
            maxResults=50,
            pageToken=next_tok,
        ).execute()
        video_ids.extend([i["contentDetails"]["videoId"] for i in pl.get("items", [])])
        next_tok = pl.get("nextPageToken")
        if not next_tok:
            break

    video_ids = list(dict.fromkeys(video_ids))
    items = []
    for i in range(0, len(video_ids), 50):
        resp = yt.videos().list(
            part="snippet,status", id=",".join(video_ids[i : i + 50])
        ).execute()
        for v in resp.get("items", []):
            sn, st = v["snippet"], v["status"]
            pub_utc = st.get("publishAt") or sn.get("publishedAt")
            dt_ist = datetime.fromisoformat(pub_utc.replace("Z", "+00:00")).astimezone(IST)
            items.append(
                {
                    "video_id": v["id"],
                    "title": sn.get("title", ""),
                    "description": sn.get("description", ""),
                    "privacy_status": st.get("privacyStatus", "private"),
                    "is_scheduled": bool(st.get("publishAt")),
                    "publish_at_ist": dt_ist.isoformat(),
                    "thumbnail": sn.get("thumbnails", {}).get("medium", {}).get("url", ""),
                }
            )

    items.sort(key=lambda x: x["publish_at_ist"], reverse=True)

    # Notify Telegram if a previously private/scheduled video just went public
    old_map = {}
    if os.path.exists(OUTPUT_FILE):
        with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
            old_map = {x["video_id"]: x for x in json.load(f)}
    notified = set()
    if os.path.exists(NOTIFIED_FILE):
        with open(NOTIFIED_FILE, "r", encoding="utf-8") as f:
            notified = set(json.load(f))

    for it in items:
        vid = it["video_id"]
        prev = old_map.get(vid)
        if it["privacy_status"] == "public" and prev and prev.get("privacy_status") != "public" and vid not in notified:
            if send_telegram(f"YouTube Video Live (Tamil Infographic)\n{it['title']}\nhttps://youtu.be/{vid}"):
                notified.add(vid)

    with open(NOTIFIED_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(notified), f, indent=2)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, indent=2, ensure_ascii=False)
    print(f"Synced {len(items)} YouTube videos to {OUTPUT_FILE}.")


if __name__ == "__main__":
    main()
