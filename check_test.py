import requests, json, os, time
import xml.etree.ElementTree as ET

DEVICES = [
    ("SM-S948B", "INS"), ("SM-S948B", "EUX"), ("SM-S942B", "EUX"),
    ("SM-S938B", "INS"), ("SM-S938B", "EUX"), ("SM-S931B", "EUX"),
    ("SM-S928B", "INS"), ("SM-S928B", "EUX"), ("SM-S921B", "INS"), ("SM-S921B", "EUX"),
    ("SM-F976B", "EUX"), ("SM-F776B", "EUX"), ("SM-F966B", "EUX"),
    ("SM-F766B", "EUX"), ("SM-F956B", "EUX"), ("SM-F741B", "EUX"),
    ("SM-A576B", "EUX"), ("SM-A576B", "INS"), ("SM-A376B", "EUX"),
    ("SM-A276B", "EUX"), ("SM-A176B", "EUX"), ("SM-A175F", "PAK"),
    ("SM-A185G", "PAK"), ("SM-A085F", "INS"),
]

FILE = "test_versions.json"
HEADERS = {"User-Agent": "Kies2.0_FUS"}
WEBHOOK = os.environ.get("DISCORD_WEBHOOK", "")

def send_discord(msg):
    if WEBHOOK:
        try:
            requests.post(WEBHOOK, json={"content": msg}, timeout=10)
        except Exception as e:
            print("Discord error:", e)

def get_test_builds(model, csc):
    url = f"https://fota-cloud-dn.ospserver.net/firmware/{csc}/{model}/version.test.xml"
    r = requests.get(url, headers=HEADERS, timeout=15)
    r.raise_for_status()
    root = ET.fromstring(r.text)
    nodes = root.findall("./firmware/version/upgrade/value")
    return [n.text.strip() for n in nodes if n.text and n.text.strip()]

old = json.load(open(FILE)) if os.path.exists(FILE) else {}
new = dict(old)

for model, csc in DEVICES:
    key = f"{model}_{csc}"
    try:
        hashes = get_test_builds(model, csc)
    except Exception as e:
        print(key, "error:", e)
        time.sleep(0.4)
        continue
    if not hashes:
        print(key, "no test data")
        time.sleep(0.4)
        continue
    if key not in old:
        print(f"{key}: pehli baar check, {len(hashes)} test builds mile")
    else:
        added = [h for h in hashes if h not in old[key]]
        if added:
            msg = f"🧪 **NAYA TEST BUILD!** `{key}`\n{len(added)} naya test/beta build spot hua! (Total: {len(hashes)})"
            print(msg)
            send_discord(msg)
        else:
            print(f"{key}: koi naya test build nahi ({len(hashes)})")
    new[key] = hashes
    time.sleep(0.4)

json.dump(new, open(FILE, "w"), indent=2)