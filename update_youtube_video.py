"""Update a YouTube video's title, description, or publishAt schedule via YouTube Data API v3."""

import argparse
from datetime import datetime, timedelta, timezone

from sync_youtube_to_dashboard import get_youtube_service, main as sync_main

IST = timezone(timedelta(hours=5, minutes=30))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--video-id", required=True)
    parser.add_argument("--title", default="")
    parser.add_argument("--description", default="")
    parser.add_argument("--publish-at-ist", default="", help="YYYY-MM-DD HH:MM")
    args = parser.parse_args()

    yt = get_youtube_service()
    resp = yt.videos().list(part="snippet,status", id=args.video_id).execute()
    if not resp.get("items"):
        raise RuntimeError(f"YouTube video not found: {args.video_id}")

    item = resp["items"][0]
    snippet = item["snippet"]
    status = item["status"]

    if args.title.strip():
        snippet["title"] = args.title.strip()
    if args.description.strip():
        snippet["description"] = args.description.strip()

    if args.publish_at_ist.strip():
        dt_naive = datetime.strptime(args.publish_at_ist.strip(), "%Y-%m-%d %H:%M")
        dt_utc = dt_naive.replace(tzinfo=IST).astimezone(timezone.utc)
        status["privacyStatus"] = "private"
        status["publishAt"] = dt_utc.strftime("%Y-%m-%dT%H:%M:%SZ")

    yt.videos().update(
        part="snippet,status",
        body={"id": args.video_id, "snippet": snippet, "status": status},
    ).execute()
    print(f"Updated YouTube video {args.video_id}.")
    sync_main()


if __name__ == "__main__":
    main()
