import os
import json
import requests
import xml.etree.ElementTree as ET

RSS_URL = "https://developer.apple.com/news/releases/rss/releases.rss"
DISCORD_WEBHOOK = os.environ.get("DISCORD_WEBHOOK", "")
CACHE_FILE = "ios_cache.json"


def send_discord(msg):
    if not DISCORD_WEBHOOK:
        print(msg)
        return
    try:
        requests.post(DISCORD_WEBHOOK, json={"content": msg}, timeout=15)
    except Exception as e:
        print("Discord error:", e)


def fetch_ios_releases():
    r = requests.get(RSS_URL, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
    r.raise_for_status()
    root = ET.fromstring(r.text)
    items = []
    for item in root.findall("./channel/item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        guid = (item.findtext("guid") or link or title).strip()
        if title.lower().startswith("ios "):
            items.append({"id": guid, "title": title, "link": link})
    return items


def main():
    first_run = not os.path.exists(CACHE_FILE)
    if not first_run:
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            seen = json.load(f)
    else:
        seen = []

    seen_set = set(seen)
    releases = fetch_ios_releases()
    new_items = [x for x in releases if x["id"] not in seen_set]

    if not first_run and new_items:
        for item in reversed(new_items):
            msg = f"**NAYA iOS UPDATE!**\n• **{item['title']}**\n{item['link']}"
            send_discord(msg)

    if new_items or first_run:
        updated_seen = list(dict.fromkeys([x["id"] for x in releases] + seen))[:200]
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(updated_seen, f, indent=2)


if __name__ == "__main__":
    main()
