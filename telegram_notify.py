"""Send Instagram & YouTube post links to Telegram via Bot API (no-ops if secrets unset)."""

import json
import os
import urllib.error
import urllib.parse
import urllib.request


def send_telegram(text: str) -> bool:
    """Send a message to Telegram if TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID are set."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        return False

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = urllib.parse.urlencode(
        {
            "chat_id": chat_id,
            "text": text,
            "disable_web_page_preview": "false",
        }
    ).encode("utf-8")
    req = urllib.request.Request(url, data=payload, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return bool(data.get("ok"))
    except Exception as exc:
        print(f"Telegram notification warning: {exc}")
        return False


def get_ig_permalink(cfg: dict, media_id: str, is_story: bool = False) -> str:
    """Fetch permalink for a published IG media_id, falling back to profile URL."""
    if is_story:
        return f"https://www.instagram.com/stories/cycling_ahead/{media_id}/"
    v = cfg.get("graph_api_version", "v22.0")
    tok = cfg["access_token"]
    url = f"https://graph.facebook.com/{v}/{media_id}?fields=permalink&access_token={tok}"
    try:
        with urllib.request.urlopen(url, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data.get("permalink") or "https://www.instagram.com/cycling_ahead/"
    except Exception:
        return "https://www.instagram.com/cycling_ahead/"
