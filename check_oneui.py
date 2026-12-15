import os
import json
import requests
import xml.etree.ElementTree as ET

FEEDS = [
    "https://www.sammobile.com/feed/",
    "https://www.sammyfans.com/feed/",
]
DISCORD_WEBHOOK = os.environ.get("DISCORD_WEBHOOK_ONEUI") or os.environ.get("DISCORD_WEBHOOK", "")
CACHE_FILE = "oneui_cache.json"
KEYWORDS = ("beta", "rollout", "rolling out", "update", "stable", "released", "lands on", "gets")


def send_discord(msg):
    if not DISCORD_WEBHOOK:
        print(msg)
        return
    try:
        requests.post(DISCORD_WEBHOOK, json={"content": msg}, timeout=15)
    except Exception as e:
        print("Discord error:", e)


def fetch_oneui_items():
    items = []
    for url in FEEDS:
        try:
            r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
            if r.status_code != 200:
                continue
            root = ET.fromstring(r.text)
            for item in root.findall("./channel/item"):
                title = (item.findtext("title") or "").strip()
                link = (item.findtext("link") or "").strip()
                guid = (item.findtext("guid") or link or title).strip()
                tl = title.lower()
                if "one ui" in tl and any(k in tl for k in KEYWORDS):
                    items.append({"id": guid, "title": title, "link": link})
        except Exception as e:
            print("Feed error:", url, e)
    return items


def main():
    first_run = not os.path.exists(CACHE_FILE)
    seen = []
    if not first_run:
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                seen = json.load(f)
        except Exception:
            first_run = True

    seen_set = set(seen)
    items = fetch_oneui_items()
    new_items = [x for x in items if x["id"] not in seen_set]

    if not first_run and new_items:
        for item in reversed(new_items):
            msg = f"**NAYA ONE UI ALERT!**\n• **{item['title']}**\n{item['link']}"
            send_discord(msg)

    if new_items or first_run:
        updated_seen = list(dict.fromkeys([x["id"] for x in items] + seen))[:300]
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(updated_seen, f, indent=2)


if __name__ == "__main__":
    main()
