import requests, json, os, time
import xml.etree.ElementTree as ET

DEVICES = [
    # --- S Series (Latest + Edge + Plus + FE) ---
    ("SM-S948B", "INS"),   # S26 Ultra India
    ("SM-S948B", "EUX"),   # S26 Ultra Europe
    ("SM-S947B", "EUX"),   # S26+ Europe
    ("SM-S942B", "EUX"),   # S26 Europe
    ("SM-S741B", "EUX"),   # S26 FE Europe
    ("SM-S741B", "INS"),   # S26 FE India
    ("SM-S938B", "INS"),   # S25 Ultra India
    ("SM-S938B", "EUX"),   # S25 Ultra Europe
    ("SM-S937B", "INS"),   # S25 Edge India
    ("SM-S937B", "EUX"),   # S25 Edge Europe
    ("SM-S936B", "EUX"),   # S25+ Europe
    ("SM-S931B", "EUX"),   # S25 Europe
    ("SM-S731B", "EUX"),   # S25 FE Europe
    ("SM-S928B", "INS"),   # S24 Ultra India
    ("SM-S928B", "EUX"),   # S24 Ultra Europe
    ("SM-S926B", "EUX"),   # S24+ Europe
    ("SM-S921B", "INS"),   # S24 India
    ("SM-S921B", "EUX"),   # S24 Europe
    ("SM-S721B", "EUX"),   # S24 FE Europe
    ("SM-S918B", "EUX"),   # S23 Ultra Europe
    ("SM-S911B", "EUX"),   # S23 Europe
    ("SM-S908B", "EUX"),   # S22 Ultra Europe
    ("SM-S901B", "EUX"),   # S22 Europe

    # --- Z Series ---
    ("SM-F976B", "EUX"),   # Z Fold8 Ultra Europe
    ("SM-F776B", "EUX"),   # Z Flip8 Europe
    ("SM-F966B", "EUX"),   # Z Fold7 Europe
    ("SM-F766B", "EUX"),   # Z Flip7 Europe
    ("SM-F956B", "EUX"),   # Z Fold6 Europe
    ("SM-F741B", "EUX"),   # Z Flip6 Europe
    ("SM-F946B", "EUX"),   # Z Fold5 Europe
    ("SM-F731B", "EUX"),   # Z Flip5 Europe

    # --- A Series (Latest + Pichli Series) ---
    ("SM-A576B", "EUX"),   # A57 5G Europe
    ("SM-A576B", "INS"),   # A57 5G India
    ("SM-A376B", "EUX"),   # A37 5G Europe
    ("SM-A276B", "EUX"),   # A27 5G Europe
    ("SM-A176B", "EUX"),   # A17 5G Europe
    ("SM-A175F", "PAK"),   # A17 4G Pakistan
    ("SM-A185G", "PAK"),   # A18 Pakistan
    ("SM-A085F", "INS"),   # A08 4G India
    ("SM-A566B", "EUX"),   # A56 Europe
    ("SM-A366B", "EUX"),   # A36 Europe
    ("SM-A266B", "EUX"),   # A26 Europe
    ("SM-A166B", "EUX"),   # A16 5G Europe
    ("SM-A556B", "EUX"),   # A55 Europe
    ("SM-A356B", "EUX"),   # A35 Europe
    ("SM-A546B", "EUX"),   # A54 Europe
]
FILE = "versions.json"
HEADERS = {"User-Agent": "Kies2.0_FUS"}
WEBHOOK = os.environ.get("DISCORD_WEBHOOK", "")

def send_discord(msg):
    if WEBHOOK:
        try:
            requests.post(WEBHOOK, json={"content": msg}, timeout=10)
        except Exception as e:
            print("Discord error:", e)

def get_version(model, csc):
    url = f"https://fota-cloud-dn.ospserver.net/firmware/{csc}/{model}/version.xml"
    r = requests.get(url, headers=HEADERS, timeout=15)
    r.raise_for_status()
    root = ET.fromstring(r.text)
    node = root.find("./firmware/version/latest")
    if node is None or not node.text:
        return None
    return node.text.split("/")[0]

old = json.load(open(FILE)) if os.path.exists(FILE) else {}
new = dict(old)

for model, csc in DEVICES:
    key = f"{model}_{csc}"
    try:
        v = get_version(model, csc)
    except Exception as e:
        print(key, "error:", e)
        time.sleep(0.4)
        continue
    if v is None:
        print(key, "no data")
        time.sleep(0.4)
        continue
    if key not in old:
        print(f"{key}: pehli baar check, version = {v}")
    elif old[key] != v:
        msg = f"🚨 **NAYA UPDATE!** `{key}`\nPurana: `{old[key]}`\nNaya: `{v}`"
        print(msg)
        send_discord(msg)
    else:
        print(f"{key}: koi change nahi ({v})")
    new[key] = v
    time.sleep(0.4)

json.dump(new, open(FILE, "w"), indent=2)
