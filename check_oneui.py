import os
import re
import html
import json
import requests

COMMUNITY_URL = "https://us.community.samsung.com/t5/One-UI-Beta-Program/ct-p/us-bp"
BASE_URL = "https://us.community.samsung.com"
DISCORD_WEBHOOK = os.environ.get("DISCORD_WEBHOOK_ONEUI") or os.environ.get("DISCORD_WEBHOOK", "")
CACHE_FILE = "oneui_cache.json"

BETA_KEYWORDS = (
    "beta 1", "beta 2", "beta 3", "beta 4", "beta 5", "beta 6",
    "beta is out", "beta is live", "beta update", "software update",
    "now open", "rolling out", "released", "changelog", "stable",
)


def send_discord(msg):
    if not DISCORD_WEBHOOK:
        print("Webhook khali hai:", msg)
        return
    r = requests.post(DISCORD_WEBHOOK, json={"content": msg}, timeout=15)
    print("Discord status:", r.status_code)


def fetch_community_beta_posts():
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9",
    }
    r = requests.get(COMMUNITY_URL, headers=headers, timeout=20)
    print("Community status:", r.status_code)
    if r.status_code != 200:
        return []

    matches = re.findall(r'<a[^>]+href="(/t5/[^"]+/(?:td-p|m-p|ba-p)/\d+[^"]*)"[^>]*>(.*?)</a>', r.text, re.S)
    items = []
    seen_urls = set()

    for href, raw_title in matches:
        clean_title = html.unescape(re.sub(r"<[^>]+>", "", raw_title)).strip()
        clean_title = re.sub(r"\s+", " ", clean_title)
        if not clean_title or len(clean_title) < 6:
            continue
        full_url = BASE_URL + href.split("#")[0]
        if full_url in seen_urls:
            continue
        tl = clean_title.lower()
        if any(k in tl for k in BETA_KEYWORDS):
            seen_urls.add(full_url)
            items.append({"id": full_url, "title": clean_title, "link": full_url})
    return items


def main():
    first_run = not os.path.exists(CACHE_FILE)
    seen = []
    if not first_run:
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                # Purane blog URLs ko hata kar sirf community URLs rakhein
                if any("community.samsung.com" in str(x) for x in data):
                    seen = data
                else:
                    first_run = True
        except Exception:
            first_run = True

    seen_set = set(seen)
    items = fetch_community_beta_posts()
    print("Matching beta posts:", len(items))
    new_items = [x for x in items if x["id"] not in seen_set]
    print("New beta alerts:", len(new_items))

    if not first_run and new_items:
        for item in reversed(new_items):
            msg = f"**NAYA ONE UI BETA (Samsung Community)!**\n• **{item['title']}**\n{item['link']}"
            send_discord(msg)

    if new_items or first_run:
        updated_seen = list(dict.fromkeys([x["id"] for x in items] + seen))[:200]
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(updated_seen, f, indent=2)


if __name__ == "__main__":
    main()
