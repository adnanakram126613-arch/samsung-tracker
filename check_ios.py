import os
import json
import requests
import xml.etree.ElementTree as ET

DEV_RSS_URL = "https://developer.apple.com/news/releases/rss/releases.rss"
STABLE_API_URL = "https://gdmf.apple.com/v2/pmv"
PUBLIC_BETA_FEEDS = [
    "https://feeds.macrumors.com/MacRumors-All",
    "https://9to5mac.com/feed/",
]
BETA_ACTION_WORDS = ("releases", "released", "now available", "out now", "rolling out", "rolls out", "download")

DISCORD_WEBHOOK = os.environ.get("DISCORD_WEBHOOK_IOS", "")
CACHE_FILE = "ios_cache.json"
HEADERS = {"User-Agent": "Mozilla/5.0"}


def send_discord(msg):
    if not DISCORD_WEBHOOK:
        print("ERROR: DISCORD_WEBHOOK_IOS khali hai!")
        return
    try:
        r = requests.post(DISCORD_WEBHOOK, json={"content": msg}, timeout=15)
        print("Discord status:", r.status_code)
    except Exception as e:
        print("Discord error:", e)


def fetch_dev_releases():
    items = []
    try:
        r = requests.get(DEV_RSS_URL, headers=HEADERS, timeout=15)
        r.raise_for_status()
        root = ET.fromstring(r.text)
        for item in root.findall("./channel/item"):
            title = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").strip()
            guid = (item.findtext("guid") or link or title).strip()
            if "ios" in title.lower() and "ipados" not in title.lower():
                items.append({
                    "id": guid,
                    "label": "NAYA iOS DEVELOPER / RC UPDATE!",
                    "title": title,
                    "link": link,
                })
    except Exception as e:
        print("Dev RSS error:", e)
    return items


def fetch_stable_releases():
    items = []
    try:
        r = requests.get(STABLE_API_URL, headers=HEADERS, timeout=15)
        r.raise_for_status()
        data = r.json()
        ios_list = data.get("PublicAssetSets", {}).get("iOS", [])
        seen_versions = set()
        for entry in ios_list:
            ver = str(entry.get("ProductVersion", "")).strip()
            post_date = str(entry.get("PostingDate", "")).strip()
            if not ver or ver in seen_versions:
                continue
            seen_versions.add(ver)
            items.append({
                "id": f"stable:{ver}:{post_date}",
                "label": "NAYA iOS STABLE RELEASE!",
                "title": f"iOS {ver} (Apple Official Stable — {post_date})",
                "link": "https://support.apple.com/en-us/100100",
            })
    except Exception as e:
        print("Stable API error:", e)
    return items


def fetch_public_beta_news():
    items = []
    for url in PUBLIC_BETA_FEEDS:
        try:
            r = requests.get(url, headers=HEADERS, timeout=15)
            if r.status_code != 200:
                continue
            root = ET.fromstring(r.text)
            for item in root.findall("./channel/item"):
                title = (item.findtext("title") or "").strip()
                link = (item.findtext("link") or "").strip()
                guid = (item.findtext("guid") or link or title).strip()
                tl = title.lower()
                if "ios" in tl and "public beta" in tl and any(w in tl for w in BETA_ACTION_WORDS):
                    items.append({
                        "id": f"pub:{guid}",
                        "label": "NAYA iOS PUBLIC BETA!",
                        "title": title,
                        "link": link,
                    })
        except Exception as e:
            print("Public beta feed error:", url, e)
    return items


def main():
    print("Webhook loaded:", bool(DISCORD_WEBHOOK))
    first_run = not os.path.exists(CACHE_FILE)
    seen = []
    if not first_run:
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                seen = json.load(f)
        except Exception:
            first_run = True

    seen_set = set(seen)
    has_stable_baseline = any(str(x).startswith("stable:") for x in seen)
    has_pub_baseline = any(str(x).startswith("pub:") for x in seen)

    dev_items = fetch_dev_releases()
    stable_items = fetch_stable_releases()
    pub_items = fetch_public_beta_news()

    print(f"Dev: {len(dev_items)} | Stable: {len(stable_items)} | Public Beta: {len(pub_items)}")

    to_notify = []
    if not first_run:
        to_notify.extend([x for x in dev_items if x["id"] not in seen_set])
        if has_stable_baseline:
            to_notify.extend([x for x in stable_items if x["id"] not in seen_set])
        if has_pub_baseline:
            to_notify.extend([x for x in pub_items if x["id"] not in seen_set])

    print("New alerts to send:", len(to_notify))
    for item in reversed(to_notify):
        msg = f"**{item['label']}**\n• **{item['title']}**\n{item['link']}"
        send_discord(msg)

    all_ids = [x["id"] for x in (dev_items + stable_items + pub_items)]
    new_ids = [i for i in all_ids if i not in seen_set]
    if new_ids or first_run:
        updated_seen = list(dict.fromkeys(all_ids + seen))[:400]
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(updated_seen, f, indent=2)


if __name__ == "__main__":
    main()
