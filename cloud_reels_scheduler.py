"""Cloud-ready Instagram Reels batch scheduler (runs headless via cron/Cloud Scheduler/GitHub Actions)."""

import argparse
import json
import os
from datetime import datetime, timedelta, timezone

from instagram_reels_publisher import (
    create_reel_container_from_url,
    load_config,
    publish_container,
    wait_for_container,
)

SCHEDULE_FILE = "reels_schedule.json"
IST = timezone(timedelta(hours=5, minutes=30))


def get_runtime_config() -> dict:
    """Load IG credentials from environment variables or local instagram_token.json."""
    token = os.environ.get("IG_ACCESS_TOKEN")
    user_id = os.environ.get("IG_USER_ID")
    version = os.environ.get("IG_GRAPH_VERSION", "v22.0")
    if token and user_id:
        return {
            "access_token": token,
            "ig_user_id": user_id,
            "graph_api_version": version,
        }
    return load_config()


def run_due_reels(
    schedule_file: str,
    base_video_url: str,
    dry_run: bool = False,
    max_per_run: int = 3,
) -> int:
    """Publish any scheduled reels whose timestamp has arrived."""
    with open(schedule_file, "r", encoding="utf-8") as f:
        entries = json.load(f)

    now_ist = datetime.now(IST)
    cfg = None if dry_run else get_runtime_config()
    base_url = base_video_url.rstrip("/")

    published_count = 0
    for entry in entries:
        if entry.get("published"):
            continue
        sched_dt = datetime.fromisoformat(entry["scheduled_ist"])
        if sched_dt > now_ist:
            continue
        if published_count >= max_per_run:
            print(f"Reached max_per_run={max_per_run}; remaining due reels will run next cycle.")
            break

        video_url = f"{base_url}/{entry['filename']}"
        print(
            f"[{'DRY-RUN' if dry_run else 'PUBLISH'}] #{entry['number']} "
            f"{entry['filename']} (scheduled {entry['scheduled_ist']}) -> {video_url}"
        )
        if not dry_run:
            container_id = create_reel_container_from_url(
                cfg, video_url=video_url, caption=entry["caption"], share_to_feed=True
            )
            wait_for_container(cfg, container_id)
            media_id = publish_container(cfg, container_id)
            entry["published"] = True
            entry["ig_media_id"] = media_id
            entry["published_at_ist"] = datetime.now(IST).isoformat()
            print(f"  -> Published! Media ID: {media_id}")
        published_count += 1

    if not dry_run and published_count > 0:
        with open(schedule_file, "w", encoding="utf-8") as f:
            json.dump(entries, f, indent=2, ensure_ascii=False)

    if published_count == 0:
        next_pending = next((e for e in entries if not e.get("published")), None)
        if next_pending:
            print(
                f"No reels due at {now_ist.isoformat()}. "
                f"Next: #{next_pending['number']} {next_pending['filename']} @ {next_pending['scheduled_ist']}"
            )
        else:
            print("All reels in schedule have been published.")

    return published_count


def main() -> None:
    parser = argparse.ArgumentParser(description="Run due Instagram Reels from schedule JSON.")
    parser.add_argument("--schedule-file", default=SCHEDULE_FILE)
    parser.add_argument(
        "--base-video-url",
        default=os.environ.get("BASE_VIDEO_URL", "https://storage.googleapis.com/cycling-ahead-reels/videos"),
        help="Public HTTPS base URL where video MP4 files are hosted",
    )
    parser.add_argument("--dry-run", action="store_true", help="Preview without publishing")
    parser.add_argument("--max-per-run", type=int, default=3)
    args = parser.parse_args()

    run_due_reels(
        schedule_file=args.schedule_file,
        base_video_url=args.base_video_url,
        dry_run=args.dry_run,
        max_per_run=args.max_per_run,
    )


if __name__ == "__main__":
    main()
