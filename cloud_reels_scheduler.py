"""Cloud-ready Instagram Reels & Stories scheduler."""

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
STORIES_ONLY_FILE = "stories_only_schedule.json"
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


def process_stories_only(
    stories_file: str,
    s_base: str,
    cfg: dict | None,
    now_ist: datetime,
    dry_run: bool,
    max_per_run: int,
) -> int:
    """Publish due Stories from stories_only_schedule.json (Dec 18 - Jan 11)."""
    if not os.path.exists(stories_file):
        return 0
    with open(stories_file, "r", encoding="utf-8") as f:
        entries = json.load(f)

    count = 0
    for entry in entries:
        if entry.get("story_published"):
            continue
        story_dt = datetime.fromisoformat(entry["story_scheduled_ist"])
        if story_dt > now_ist:
            continue
        if count >= max_per_run:
            break

        story_url = f"{s_base}/{entry['story_filename']}"
        print(
            f"[{'DRY-RUN' if dry_run else 'YT-STORY'}] #{entry['number']} "
            f"{entry['story_filename']} ({entry['title']}) @ {entry['story_scheduled_ist']} -> {story_url}"
        )
        if not dry_run:
            cid = create_story_container_from_url(cfg, image_url=story_url)
            wait_for_container(cfg, cid, poll_interval=5, timeout_sec=180)
            mid = publish_container(cfg, cid)
            entry["story_published"] = True
            entry["ig_story_media_id"] = mid
            entry["story_published_at_ist"] = datetime.now(IST).isoformat()
            print(f"  -> Published Story! Media ID: {mid}")
        count += 1

    if not dry_run and count > 0:
        with open(stories_file, "w", encoding="utf-8") as f:
            json.dump(entries, f, indent=2, ensure_ascii=False)

    if count == 0:
        nxt = next((e for e in entries if not e.get("story_published")), None)
        if nxt:
            print(f"Next Dec18-Jan11 Story: #{nxt['number']} {nxt['story_filename']} ({nxt['title']}) @ {nxt['story_scheduled_ist']}")
    return count


def run_due_items(
    schedule_file: str,
    stories_only_file: str,
    base_video_url: str,
    base_story_url: str,
    dry_run: bool = False,
    max_per_run: int = 4,
) -> int:
    """Publish any due Stories and Reels whose timestamp has arrived."""
    now_ist = datetime.now(IST)
    cfg = None if dry_run else get_runtime_config()
    v_base = base_video_url.rstrip("/")
    s_base = base_story_url.rstrip("/")

    actions_count = process_stories_only(
        stories_only_file, s_base, cfg, now_ist, dry_run, max_per_run
    )

    with open(schedule_file, "r", encoding="utf-8") as f:
        entries = json.load(f)

    reel_actions = 0

    # 1. Check due pre-Reel Hook Stories (Jan 12 - Jan 28)
    for entry in entries:
        if entry.get("story_published") or not entry.get("story_scheduled_ist"):
            continue
        if entry.get("published"):
            continue
        story_dt = datetime.fromisoformat(entry["story_scheduled_ist"])
        if story_dt > now_ist:
            continue
        if actions_count + reel_actions >= max_per_run:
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
        reel_actions += 1

    # 2. Check due Reels (Jan 12 - Jan 28)
    for entry in entries:
        if entry.get("published"):
            continue
        sched_dt = datetime.fromisoformat(entry["scheduled_ist"])
        if sched_dt > now_ist:
            continue
        if actions_count + reel_actions >= max_per_run:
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
        reel_actions += 1

    if not dry_run and reel_actions > 0:
        with open(schedule_file, "w", encoding="utf-8") as f:
            json.dump(entries, f, indent=2, ensure_ascii=False)

    if reel_actions == 0:
        next_story = next(
            (e for e in entries if not e.get("story_published") and not e.get("published")),
            None,
        )
        next_reel = next((e for e in entries if not e.get("published")), None)
        if next_story:
            print(f"Next Reel Story: #{next_story['number']} {next_story['story_filename']} @ {next_story['story_scheduled_ist']}")
        if next_reel:
            print(f"Next Reel:       #{next_reel['number']} {next_reel['filename']} @ {next_reel['scheduled_ist']}")

    return actions_count + reel_actions


def main() -> None:
    parser = argparse.ArgumentParser(description="Run due Instagram Stories & Reels.")
    parser.add_argument("--schedule-file", default=SCHEDULE_FILE)
    parser.add_argument("--stories-only-file", default=STORIES_ONLY_FILE)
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
        stories_only_file=args.stories_only_file,
        base_video_url=args.base_video_url,
        base_story_url=args.base_story_url,
        dry_run=args.dry_run,
        max_per_run=args.max_per_run,
    )


if __name__ == "__main__":
    main()
