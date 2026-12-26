import requests, json, os, time
import xml.etree.ElementTree as ET

DEVICES = [
    # --- Galaxy S26 Series (Global + US + Major Markets) ---
    ("SM-S948B", "EUX"), ("SM-S948B", "INS"), ("SM-S948B", "BTE"),
    ("SM-S948B", "XSA"), ("SM-S948B", "XSP"), ("SM-S948B", "XSG"),
    ("SM-S948B", "KSA"), ("SM-S948B", "TUR"),
    ("SM-S948U1", "XAA"),  # S26 Ultra US Unlocked
    ("SM-S947B", "EUX"), ("SM-S947B", "INS"),
    ("SM-S942B", "EUX"), ("SM-S942B", "INS"),
    ("SM-S741B", "EUX"), ("SM-S741B", "INS"),

    # --- Galaxy S25 Series ---
    ("SM-S938B", "EUX"), ("SM-S938B", "INS"), ("SM-S938B", "XSG"),
    ("SM-S938U1", "XAA"),  # S25 Ultra US Unlocked
    ("SM-S937B", "EUX"), ("SM-S937B", "INS"),
    ("SM-S936B", "EUX"), ("SM-S931B", "EUX"), ("SM-S731B", "EUX"),

    # --- Galaxy S24 / S23 / S22 Series ---
    ("SM-S928B", "EUX"), ("SM-S928B", "INS"),
    ("SM-S928U1", "XAA"),  # S24 Ultra US Unlocked
    ("SM-S926B", "EUX"), ("SM-S921B", "EUX"), ("SM-S921B", "INS"),
    ("SM-S721B", "EUX"),
    ("SM-S918B", "EUX"), ("SM-S911B", "EUX"),
    ("SM-S908B", "EUX"), ("SM-S901B", "EUX"),

    # --- Galaxy Z Fold / Flip Series ---
    ("SM-F976B", "EUX"), ("SM-F776B", "EUX"),
    ("SM-F966B", "EUX"), ("SM-F766B", "EUX"),
    ("SM-F956B", "EUX"), ("SM-F741B", "EUX"),
    ("SM-F946B", "EUX"), ("SM-F731B", "EUX"),

    # --- Galaxy A Series (Including A58) ---
    ("SM-A586B", "EUX"), ("SM-A586B", "INS"),
    ("SM-A576B", "EUX"), ("SM-A576B", "INS"),
    ("SM-A376B", "EUX"), ("SM-A276B", "EUX"), ("SM-A176B", "EUX"),
    ("SM-A085F", "INS"),
    ("SM-A566B", "EUX"), ("SM-A366B", "EUX"), ("SM-A266B", "EUX"),
    ("SM-A166B", "EUX"), ("SM-A556B", "EUX"), ("SM-A356B", "EUX"), ("SM-A546B", "EUX"),

    # --- South Korea (KOO - Often First Rollout) ---
    ("SM-S948N", "KOO"), ("SM-S947N", "KOO"), ("SM-S942N", "KOO"),
    ("SM-S938N", "KOO"), ("SM-S937N", "KOO"), ("SM-S936N", "KOO"), ("SM-S931N", "KOO"),
    ("SM-S928N", "KOO"), ("SM-S926N", "KOO"), ("SM-S921N", "KOO"),
    ("SM-F976N", "KOO"), ("SM-F971N", "KOO"), ("SM-F776N", "KOO"),
    ("SM-F966N", "KOO"), ("SM-F766N", "KOO"), ("SM-F956N", "KOO"), ("SM-F741N", "KOO"),
    ("SM-A376N", "KOO"), ("SM-A366N", "KOO"), ("SM-A356N", "KOO"), ("SM-A346N", "KOO"),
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
