"""Cloud-ready Instagram Reels & Stories scheduler."""

import argparse
import json
import os
from datetime import datetime, timedelta, timezone

from instagram_reels_publisher import (
    create_image_container_from_url,
    create_reel_container_from_url,
    create_story_container_from_url,
    load_config,
    publish_container,
    wait_for_container,
)
from telegram_notify import get_ig_permalink, send_telegram

SCHEDULE_FILE = "reels_schedule.json"
STORIES_ONLY_FILE = "stories_only_schedule.json"
COMMUNITY_FILE = "community_posts_plan.json"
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
            link = get_ig_permalink(cfg, mid, is_story=True)
            title = (entry.get("caption") or "").splitlines()[0] or entry["filename"]
            send_telegram(f"Instagram Pre-Reel Story Posted (@cycling_ahead)\n{title}\n{link}")
            link = get_ig_permalink(cfg, mid, is_story=True)
            send_telegram(f"Instagram Story Posted (@cycling_ahead)\n{entry['title']}\n{link}")
        count += 1

    if not dry_run and count > 0:
        with open(stories_file, "w", encoding="utf-8") as f:
            json.dump(entries, f, indent=2, ensure_ascii=False)

    if count == 0:
        nxt = next((e for e in entries if not e.get("story_published")), None)
        if nxt:
            print(f"Next Dec18-Jan11 Story: #{nxt['number']} {nxt['story_filename']} ({nxt['title']}) @ {nxt['story_scheduled_ist']}")
    return count


def format_ig_community_caption(item: dict) -> str:
    t = item["type"]
    if t == "image":
        return f"{item['text']}\n\n#cycling #roadbike #cyclinglife #bikemaintenance #cyclingtips"
    if t == "image_poll":
        opts = "\n".join(f"{chr(65+i)}) {o}" for i, o in enumerate(item["options"]))
        return f"POLL: {item['text']}\n\n{opts}\n\nComment A or B below! 👇\n#cycling #roadbike #cyclingpoll #cyclingahead"
    if t == "text_poll":
        opts = "\n".join(f"{i+1}. {o}" for i, o in enumerate(item["options"]))
        return f"POLL: {item['text']}\n\n{opts}\n\nDrop your vote in the comments! 👇\n#cycling #roadbike #cyclinglife #cyclingahead"
    opts = "\n".join(f"{chr(65+i)}) {o}" for i, o in enumerate(item["options"]))
    return f"QUIZ: {item['text']}\n\n{opts}\n\nComment your answer below! 👇\n#cycling #cyclingquiz #cyclingscience #cyclingahead"


def process_community_posts(
    comm_file: str,
    c_base: str,
    cfg: dict | None,
    now_ist: datetime,
    dry_run: bool,
    max_per_run: int,
) -> int:
    """Publish due daily engagement Image/Poll/Quiz posts to Instagram."""
    if not os.path.exists(comm_file):
        return 0
    with open(comm_file, "r", encoding="utf-8") as f:
        items = json.load(f)

    count = 0
    for item in items:
        if item.get("ig_published"):
            continue
        dt = datetime.fromisoformat(item["scheduled_ist"])
        if dt > now_ist:
            continue
        if count >= max_per_run:
            break

        img_name = item["image_files"][0] if item.get("image_files") else item.get("ig_card_filename")
        if not img_name:
            continue
        img_url = f"{c_base}/{img_name}"
        caption = format_ig_community_caption(item)
        print(f"[{'DRY-RUN' if dry_run else 'IG-COMM'}] Day {item['day']} ({item['type_label']}) @ {item['scheduled_ist']} -> {img_url}")
        if not dry_run:
            cid = create_image_container_from_url(cfg, image_url=img_url, caption=caption)
            wait_for_container(cfg, cid, poll_interval=5, timeout_sec=180)
            mid = publish_container(cfg, cid)
            item["ig_published"] = True
            item["ig_media_id"] = mid
            item["ig_published_at_ist"] = datetime.now(IST).isoformat()
            print(f"  -> Published IG Community Post! Media ID: {mid}")
            link = get_ig_permalink(cfg, mid)
            title = item["text"].splitlines()[0]
            send_telegram(f"Instagram {item['type_label']} Posted (@cycling_ahead)\n{title}\n{link}")
        count += 1

    if not dry_run and count > 0:
        with open(comm_file, "w", encoding="utf-8") as f:
            json.dump(items, f, indent=2, ensure_ascii=False)

    if count == 0:
        nxt = next((x for x in items if not x.get("ig_published")), None)
        if nxt:
            print(f"Next IG Community Post: Day {nxt['day']} ({nxt['type_label']}) @ {nxt['scheduled_ist']}")
    return count


def run_due_items(
    schedule_file: str,
    stories_only_file: str,
    community_file: str,
    base_video_url: str,
    base_story_url: str,
    base_community_url: str,
    dry_run: bool = False,
    max_per_run: int = 4,
) -> int:
    """Publish any due Stories, Community Posts, and Reels whose timestamp has arrived."""
    now_ist = datetime.now(IST)
    cfg = None if dry_run else get_runtime_config()
    v_base = base_video_url.rstrip("/")
    s_base = base_story_url.rstrip("/")
    c_base = base_community_url.rstrip("/")

    actions_count = process_stories_only(
        stories_only_file, s_base, cfg, now_ist, dry_run, max_per_run
    )
    actions_count += process_community_posts(
        community_file, c_base, cfg, now_ist, dry_run, max_per_run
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
            link = get_ig_permalink(cfg, mid, is_story=True)
            title = (entry.get("caption") or "").splitlines()[0] or entry["filename"]
            send_telegram(f"Instagram Pre-Reel Story Posted (@cycling_ahead)\n{title}\n{link}")
            link = get_ig_permalink(cfg, mid, is_story=True)
            send_telegram(f"Instagram Story Posted (@cycling_ahead)\n{entry['title']}\n{link}")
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
            link = get_ig_permalink(cfg, mid)
            title = (entry.get("caption") or "").splitlines()[0] or entry["filename"]
            send_telegram(f"Instagram Reel Live (@cycling_ahead)\n{title}\n{link}")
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
    parser.add_argument("--community-file", default=COMMUNITY_FILE)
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
    parser.add_argument(
        "--base-community-url",
        default=os.environ.get(
            "BASE_COMMUNITY_URL",
            "https://github.com/arunmuthukumar94-byte/cycling-ahead-reels/releases/download/community-v1",
        ),
    )
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--max-per-run", type=int, default=4)
    args = parser.parse_args()

    run_due_items(
        schedule_file=args.schedule_file,
        stories_only_file=args.stories_only_file,
        community_file=args.community_file,
        base_video_url=args.base_video_url,
        base_story_url=args.base_story_url,
        base_community_url=args.base_community_url,
        dry_run=args.dry_run,
        max_per_run=args.max_per_run,
    )


if __name__ == "__main__":
    main()
