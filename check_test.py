import requests, json, os, time, hashlib, datetime
import xml.etree.ElementTree as ET

DEVICES = [
    ("SM-S948B", "INS"), ("SM-S948B", "EUX"), ("SM-S947B", "EUX"), ("SM-S942B", "EUX"),
    ("SM-S741B", "EUX"), ("SM-S741B", "INS"),
    ("SM-S938B", "INS"), ("SM-S938B", "EUX"), ("SM-S937B", "INS"), ("SM-S937B", "EUX"),
    ("SM-S936B", "EUX"), ("SM-S931B", "EUX"), ("SM-S731B", "EUX"),
    ("SM-S928B", "INS"), ("SM-S928B", "EUX"), ("SM-S926B", "EUX"),
    ("SM-S921B", "INS"), ("SM-S921B", "EUX"), ("SM-S721B", "EUX"),
    ("SM-S918B", "EUX"), ("SM-S911B", "EUX"), ("SM-S908B", "EUX"), ("SM-S901B", "EUX"),
    ("SM-F976B", "EUX"), ("SM-F776B", "EUX"), ("SM-F966B", "EUX"),
    ("SM-F766B", "EUX"), ("SM-F956B", "EUX"), ("SM-F741B", "EUX"),
    ("SM-F946B", "EUX"), ("SM-F731B", "EUX"),
    ("SM-A576B", "EUX"), ("SM-A576B", "INS"), ("SM-A376B", "EUX"),
    ("SM-A276B", "EUX"), ("SM-A176B", "EUX"), ("SM-A175F", "PAK"),
    ("SM-A185G", "PAK"), ("SM-A085F", "INS"),
    ("SM-A566B", "EUX"), ("SM-A366B", "EUX"), ("SM-A266B", "EUX"),
    ("SM-A166B", "EUX"), ("SM-A556B", "EUX"), ("SM-A356B", "EUX"), ("SM-A546B", "EUX"),
# --- Korea Models (S & Z Series) ---
    ("SM-S948N", "KOO"),   # S26 Ultra Korea
    ("SM-S947N", "KOO"),   # S26+ Korea
    ("SM-S942N", "KOO"),   # S26 Korea
    ("SM-S938N", "KOO"),   # S25 Ultra Korea
    ("SM-S937N", "KOO"),   # S25 Edge Korea
    ("SM-S936N", "KOO"),   # S25+ Korea
    ("SM-S931N", "KOO"),   # S25 Korea
    ("SM-S928N", "KOO"),   # S24 Ultra Korea
    ("SM-S926N", "KOO"),   # S24+ Korea
    ("SM-S921N", "KOO"),   # S24 Korea
    ("SM-F976N", "KOO"),   # Z Fold8 Ultra Korea
    ("SM-F971N", "KOO"),   # Z Fold8 Korea
    ("SM-F776N", "KOO"),   # Z Flip8 Korea
    ("SM-F966N", "KOO"),   # Z Fold7 Korea
    ("SM-F766N", "KOO"),   # Z Flip7 Korea
    ("SM-F956N", "KOO"),   # Z Fold6 Korea
    ("SM-F741N", "KOO"),   # Z Flip6 Korea
    # --- Korea Models (A Series) ---
    ("SM-A376N", "KOO"),   # A37 5G Korea
    ("SM-A366N", "KOO"),   # A36 5G Korea
    ("SM-A356N", "KOO"),   # A35 5G Korea
    ("SM-A346N", "KOO"),   # A34 5G Korea
]

FILE = "test_versions.json"
HEADERS = {"User-Agent": "Kies2.0_FUS"}
WEBHOOK = os.environ.get("DISCORD_WEBHOOK", "")
CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"

def send_discord(msg):
    if WEBHOOK:
        try:
            requests.post(WEBHOOK, json={"content": msg}, timeout=10)
        except Exception as e:
            print("Discord error:", e)

def get_official_full(model, csc):
    url = f"https://fota-cloud-dn.ospserver.net/firmware/{csc}/{model}/version.xml"
    r = requests.get(url, headers=HEADERS, timeout=15)
    r.raise_for_status()
    root = ET.fromstring(r.text)
    node = root.find("./firmware/version/latest")
    return node.text.strip() if node is not None and node.text else None

def get_test_builds(model, csc):
    url = f"https://fota-cloud-dn.ospserver.net/firmware/{csc}/{model}/version.test.xml"
    r = requests.get(url, headers=HEADERS, timeout=15)
    r.raise_for_status()
    root = ET.fromstring(r.text)
    nodes = root.findall("./firmware/version/upgrade/value")
    return [n.text.strip() for n in nodes if n.text and n.text.strip()]

def next_char(c):
    i = CHARS.find(c)
    return CHARS[i + 1] if 0 <= i < len(CHARS) - 1 else c

def get_ym_pairs():
    today = datetime.date.today()
    pairs = []
    for offset in (-1, 0, 1):
        m = today.month - 1 + offset
        y = today.year + m // 12
        m = (m % 12) + 1
        pairs.append((chr(65 + (y - 2001) % 26), chr(64 + m)))
    return pairs

def decode_hash(target_hash, official_full):
    parts = official_full.split("/")
    if len(parts) < 2 or len(parts[0]) < 7 or len(parts[1]) < 6:
        return None
    pda, csc_fw = parts[0], parts[1]
    modem = parts[2] if len(parts) > 2 and parts[2] else pda
    pda_pre, csc_pre = pda[:-6], csc_fw[:-5]
    cur_boot, cur_os = pda[-5], pda[-4]
    ym_pairs = get_ym_pairs()

    for su in ("S", "U"):
        for boot in (cur_boot, next_char(cur_boot)):
            for os_c in (cur_os, next_char(cur_os), "Z"):
                for yr, mo in ym_pairs:
                    for b in CHARS[1:]:
                        tail = f"{boot}{os_c}{yr}{mo}{b}"
                        cpda = f"{pda_pre}{su}{tail}"
                        ccsc = f"{csc_pre}{tail}"
                        for s in (f"{cpda}/{ccsc}/{modem}", f"{cpda}/{ccsc}/{cpda}", cpda):
                            if hashlib.md5(s.encode()).hexdigest() == target_hash:
                                return cpda
    return None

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
            decoded = []
            try:
                off = get_official_full(model, csc)
                if off:
                    for h in added[:3]:
                        res = decode_hash(h, off)
                        if res:
                            decoded.append(res)
            except Exception:
                pass
            detail = f"\nBuild: `{', '.join(decoded)}`" if decoded else "\n(Build number decode nahi ho saka — encrypted)"
            msg = f"🧪 **NAYA TEST BUILD!** `{key}`\n{len(added)} naya test/beta build spot hua! (Total: {len(hashes)}){detail}"
            print(msg)
            send_discord(msg)
        else:
            print(f"{key}: koi naya test build nahi ({len(hashes)})")
    new[key] = hashes
    time.sleep(0.4)

json.dump(new, open(FILE, "w"), indent=2)
