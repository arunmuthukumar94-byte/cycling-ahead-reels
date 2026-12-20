"""Upload a video to YouTube Data API v3 (supports scheduled publishAt or immediate public)."""

import argparse
from datetime import datetime, timedelta, timezone

from googleapiclient.http import MediaFileUpload
from sync_youtube_to_dashboard import get_youtube_service, main as sync_main
from telegram_notify import send_telegram

IST = timezone(timedelta(hours=5, minutes=30))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--video-file", required=True)
    parser.add_argument("--title", required=True)
    parser.add_argument("--description", default="")
    parser.add_argument("--publish-at-ist", default="", help="YYYY-MM-DDTHH:MM:SS+05:30 or empty for immediate")
    args = parser.parse_args()

    yt = get_youtube_service()
    status_body = {"privacyStatus": "public", "selfDeclaredMadeForKids": False}
    if args.publish_at_ist.strip():
        dt = datetime.fromisoformat(args.publish_at_ist.strip())
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=IST)
        dt_utc = dt.astimezone(timezone.utc)
        if dt_utc > datetime.now(timezone.utc):
            status_body["privacyStatus"] = "private"
            status_body["publishAt"] = dt_utc.strftime("%Y-%m-%dT%H:%M:%SZ")

    body = {
        "snippet": {
            "title": args.title[:100],
            "description": args.description,
            "categoryId": "17",  # Sports
        },
        "status": status_body,
    }
    media = MediaFileUpload(args.video_file, chunksize=-1, resumable=True)
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = req.execute()
    vid = resp["id"]
    print(f"Uploaded to YouTube! Video ID: {vid}")
    status_label = f"Scheduled ({args.publish_at_ist})" if "publishAt" in status_body else "Live Now"
    send_telegram(f"YouTube Video {status_label} (Tamil Infographic)\n{args.title[:100]}\nhttps://youtu.be/{vid}")
    sync_main()


if __name__ == "__main__":
    main()
