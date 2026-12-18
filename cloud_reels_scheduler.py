"""Cloud-ready Instagram Reels & pre-Reel Hook Stories scheduler."""

import argparse
import json
import os
from datetime import datetime, timedelta, timezone

from instagram_reels_publisher import (
    create_reel_container_from_url,
    create_story_container_from_url,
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


def run_due_items(
    schedule_file: str,
    base_video_url: str,
    base_story_url: str,
    dry_run: bool = False,
    max_per_run: int = 3,
) -> int:
    """Publish any due pre-Reel Hook Stories and Reels whose timestamp has arrived."""
    with open(schedule_file, "r", encoding="utf-8") as f:
        entries = json.load(f)

    now_ist = datetime.now(IST)
    cfg = None if dry_run else get_runtime_config()
    v_base = base_video_url.rstrip("/")
    s_base = base_story_url.rstrip("/")

    actions_count = 0

    # 1. Check due Hook Stories (scheduled 10 min before each Reel)
    for entry in entries:
        if entry.get("story_published") or not entry.get("story_scheduled_ist"):
            continue
        # Skip posting a pre-Reel hook story if the Reel itself is already published
        if entry.get("published"):
            continue
        story_dt = datetime.fromisoformat(entry["story_scheduled_ist"])
        if story_dt > now_ist:
            continue
        if actions_count >= max_per_run:
            break

        story_url = f"{s_base}/{entry['story_filename']}"
        print(
            f"[{'DRY-RUN' if dry_run else 'STORY'}] #{entry['number']} "
            f"{entry['story_filename']} (scheduled {entry['story_scheduled_ist']}) -> {story_url}"
        )
        if not dry_run:
            cid = create_story_container_from_url(cfg, image_url=story_url)
            wait_for_container(cfg, cid, poll_interval=5, timeout_sec=180)
            mid = publish_container(cfg, cid)
            entry["story_published"] = True
            entry["ig_story_media_id"] = mid
            entry["story_published_at_ist"] = datetime.now(IST).isoformat()
            print(f"  -> Published Story! Media ID: {mid}")
        actions_count += 1

    # 2. Check due Reels
    for entry in entries:
        if entry.get("published"):
            continue
        sched_dt = datetime.fromisoformat(entry["scheduled_ist"])
        if sched_dt > now_ist:
            continue
        if actions_count >= max_per_run:
            break

        video_url = f"{v_base}/{entry['filename']}"
        print(
            f"[{'DRY-RUN' if dry_run else 'REEL'}] #{entry['number']} "
            f"{entry['filename']} (scheduled {entry['scheduled_ist']}) -> {video_url}"
        )
        if not dry_run:
            cid = create_reel_container_from_url(
                cfg, video_url=video_url, caption=entry["caption"], share_to_feed=True
            )
            wait_for_container(cfg, cid)
            mid = publish_container(cfg, cid)
            entry["published"] = True
            entry["ig_media_id"] = mid
            entry["published_at_ist"] = datetime.now(IST).isoformat()
            print(f"  -> Published Reel! Media ID: {mid}")
        actions_count += 1

    if not dry_run and actions_count > 0:
        with open(schedule_file, "w", encoding="utf-8") as f:
            json.dump(entries, f, indent=2, ensure_ascii=False)

    if actions_count == 0:
        next_story = next(
            (e for e in entries if not e.get("story_published") and not e.get("published")),
            None,
        )
        next_reel = next((e for e in entries if not e.get("published")), None)
        print(f"No stories or reels due at {now_ist.isoformat()}.")
        if next_story:
            print(f"Next Story: #{next_story['number']} {next_story['story_filename']} @ {next_story['story_scheduled_ist']}")
        if next_reel:
            print(f"Next Reel:  #{next_reel['number']} {next_reel['filename']} @ {next_reel['scheduled_ist']}")

    return actions_count


def main() -> None:
    parser = argparse.ArgumentParser(description="Run due Instagram Stories & Reels.")
    parser.add_argument("--schedule-file", default=SCHEDULE_FILE)
    parser.add_argument(
        "--base-video-url",
        default=os.environ.get(
            "BASE_VIDEO_URL",
            "https://github.com/arunmuthukumar94-byte/cycling-ahead-reels/releases/download/videos-v1",
        ),
    )
    parser.add_argument(
        "--base-story-url",
        default=os.environ.get(
            "BASE_STORY_URL",
            "https://github.com/arunmuthukumar94-byte/cycling-ahead-reels/releases/download/stories-v1",
        ),
    )
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--max-per-run", type=int, default=4)
    args = parser.parse_args()

    run_due_items(
        schedule_file=args.schedule_file,
        base_video_url=args.base_video_url,
        base_story_url=args.base_story_url,
        dry_run=args.dry_run,
        max_per_run=args.max_per_run,
    )


if __name__ == "__main__":
    main()
