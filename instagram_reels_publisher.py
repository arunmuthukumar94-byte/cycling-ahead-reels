"""Instagram Graph API helper to publish and schedule Reels for @cycling_ahead."""

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime

TOKEN_FILE = "instagram_token.json"


def load_config(token_file: str = TOKEN_FILE) -> dict:
    """Load Instagram API credentials and configuration from JSON."""
    if not os.path.exists(token_file):
        raise FileNotFoundError(
            f"Missing {token_file}. Run Meta Developer setup first."
        )
    with open(token_file, "r", encoding="utf-8") as f:
        return json.load(f)


def api_request(url: str, method: str = "GET", params: dict | None = None,
                data: bytes | None = None, headers: dict | None = None) -> dict:
    """Execute an HTTP request and return parsed JSON."""
    if params and method == "GET":
        query = urllib.parse.urlencode(params)
        sep = "&" if "?" in url else "?"
        url = f"{url}{sep}{query}"

    req_headers = dict(headers or {})
    body = data
    if params and method == "POST" and data is None:
        body = urllib.parse.urlencode(params).encode("utf-8")
        req_headers.setdefault("Content-Type", "application/x-www-form-urlencoded")

    req = urllib.request.Request(url, data=body, headers=req_headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code} on {url}: {err_body}") from exc


def get_account_info(cfg: dict) -> dict:
    """Fetch basic profile info and current 24h publishing quota usage."""
    v = cfg.get("graph_api_version", "v22.0")
    uid = cfg["ig_user_id"]
    tok = cfg["access_token"]

    profile = api_request(
        f"https://graph.facebook.com/{v}/{uid}",
        params={"fields": "id,username,media_count", "access_token": tok},
    )
    quota = api_request(
        f"https://graph.facebook.com/{v}/{uid}/content_publishing_limit",
        params={"access_token": tok},
    )
    return {"profile": profile, "quota": quota}


def create_reel_container_from_url(
    cfg: dict, video_url: str, caption: str, share_to_feed: bool = True
) -> str:
    """Create a Reel media container from a publicly accessible video URL."""
    v = cfg.get("graph_api_version", "v22.0")
    uid = cfg["ig_user_id"]
    resp = api_request(
        f"https://graph.facebook.com/{v}/{uid}/media",
        method="POST",
        params={
            "media_type": "REELS",
            "video_url": video_url,
            "caption": caption,
            "share_to_feed": str(share_to_feed).lower(),
            "access_token": cfg["access_token"],
        },
    )
    return resp["id"]


def create_reel_container_from_file(
    cfg: dict, video_path: str, caption: str, share_to_feed: bool = True
) -> str:
    """Create a Reel media container and upload a local file via Resumable Upload."""
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Video file not found: {video_path}")

    file_size = os.path.getsize(video_path)
    v = cfg.get("graph_api_version", "v22.0")
    uid = cfg["ig_user_id"]
    tok = cfg["access_token"]

    init_resp = api_request(
        f"https://graph.facebook.com/{v}/{uid}/media",
        method="POST",
        params={
            "media_type": "REELS",
            "upload_type": "resumable",
            "caption": caption,
            "share_to_feed": str(share_to_feed).lower(),
            "access_token": tok,
        },
    )
    container_id = init_resp["id"]
    upload_uri = init_resp.get(
        "uri", f"https://rupload.facebook.com/ig-api-upload/{v}/{container_id}"
    )

    with open(video_path, "rb") as f:
        video_bytes = f.read()

    upload_resp = api_request(
        upload_uri,
        method="POST",
        data=video_bytes,
        headers={
            "Authorization": f"OAuth {tok}",
            "offset": "0",
            "file_size": str(file_size),
        },
    )
    if not upload_resp.get("success", True):
        raise RuntimeError(f"Resumable upload failed: {upload_resp}")

    return container_id


def wait_for_container(
    cfg: dict, container_id: str, poll_interval: int = 10, timeout_sec: int = 600
) -> None:
    """Poll container status_code until FINISHED or raise on ERROR/timeout."""
    v = cfg.get("graph_api_version", "v22.0")
    tok = cfg["access_token"]
    deadline = time.time() + timeout_sec

    while time.time() < deadline:
        resp = api_request(
            f"https://graph.facebook.com/{v}/{container_id}",
            params={"fields": "status_code,status", "access_token": tok},
        )
        code = resp.get("status_code")
        print(f"Container {container_id} status: {code}")
        if code == "FINISHED":
            return
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Container processing failed: {resp}")
        time.sleep(poll_interval)

    raise TimeoutError(f"Container {container_id} did not finish within {timeout_sec}s")


def publish_container(cfg: dict, container_id: str) -> str:
    """Publish a processed Reel container and return the published media ID."""
    v = cfg.get("graph_api_version", "v22.0")
    uid = cfg["ig_user_id"]
    resp = api_request(
        f"https://graph.facebook.com/{v}/{uid}/media_publish",
        method="POST",
        params={"creation_id": container_id, "access_token": cfg["access_token"]},
    )
    return resp["id"]


def cmd_info(args: argparse.Namespace) -> None:
    cfg = load_config(args.token_file)
    info = get_account_info(cfg)
    print(json.dumps(info, indent=2))


def cmd_publish(args: argparse.Namespace) -> None:
    cfg = load_config(args.token_file)

    if args.at:
        target = datetime.strptime(args.at, "%Y-%m-%d %H:%M")
        now = datetime.now()
        delay = (target - now).total_seconds()
        if delay > 0:
            print(f"Waiting {delay:.0f}s until {args.at} to publish...")
            time.sleep(delay)

    if args.video_file:
        print(f"Uploading local file via resumable upload: {args.video_file}")
        container_id = create_reel_container_from_file(
            cfg, args.video_file, args.caption, share_to_feed=not args.no_feed
        )
    else:
        print(f"Creating Reel container from URL: {args.video_url}")
        container_id = create_reel_container_from_url(
            cfg, args.video_url, args.caption, share_to_feed=not args.no_feed
        )

    print(f"Created container: {container_id}")
    wait_for_container(cfg, container_id)
    media_id = publish_container(cfg, container_id)
    print(f"Published Reel! Media ID: {media_id}")


def create_story_container_from_url(cfg: dict, image_url: str) -> str:
    """Create a Story media container from a publicly accessible JPEG image URL."""
    v = cfg.get("graph_api_version", "v22.0")
    uid = cfg["ig_user_id"]
    resp = api_request(
        f"https://graph.facebook.com/{v}/{uid}/media",
        method="POST",
        params={
            "media_type": "STORIES",
            "image_url": image_url,
            "access_token": cfg["access_token"],
        },
    )
    return resp["id"]


def create_image_container_from_url(cfg: dict, image_url: str, caption: str) -> str:
    """Create a Feed Image post container from a publicly accessible JPEG URL."""
    v = cfg.get("graph_api_version", "v22.0")
    uid = cfg["ig_user_id"]
    resp = api_request(
        f"https://graph.facebook.com/{v}/{uid}/media",
        method="POST",
        params={
            "image_url": image_url,
            "caption": caption,
            "access_token": cfg["access_token"],
        },
    )
    return resp["id"]


def cmd_story(args: argparse.Namespace) -> None:
    cfg = load_config(args.token_file)
    print(f"Creating Story container from URL: {args.image_url}")
    container_id = create_story_container_from_url(cfg, args.image_url)
    print(f"Created Story container: {container_id}")
    wait_for_container(cfg, container_id, poll_interval=5, timeout_sec=180)
    media_id = publish_container(cfg, container_id)
    print(f"Published Story! Media ID: {media_id}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Publish or schedule Instagram Reels for @cycling_ahead."
    )
    parser.add_argument(
        "--token-file", default=TOKEN_FILE, help="Path to instagram_token.json"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("info", help="Check account status and 24h publishing quota")

    pub = sub.add_parser("publish", help="Publish (or wait-and-publish) a Reel")
    src = pub.add_mutually_exclusive_group(required=True)
    src.add_argument("--video-file", help="Path to local MP4/MOV video file")
    src.add_argument("--video-url", help="Publicly accessible HTTPS video URL")
    pub.add_argument("--caption", default="", help="Reel caption text")
    pub.add_argument(
        "--no-feed",
        action="store_true",
        help="Do not share to main profile grid (Reels tab only)",
    )
    pub.add_argument(
        "--at",
        help='Optional local publish time "YYYY-MM-DD HH:MM" (waits until target time)',
    )

    story = sub.add_parser("story", help="Publish an image Story from a public URL")
    story.add_argument("--image-url", required=True, help="Public HTTPS JPEG URL")

    args = parser.parse_args()
    if args.command == "info":
        cmd_info(args)
    elif args.command == "publish":
        cmd_publish(args)
    elif args.command == "story":
        cmd_story(args)


if __name__ == "__main__":
    main()
