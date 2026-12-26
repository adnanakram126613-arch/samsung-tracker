import os
import json
import hashlib
import datetime
import requests
import xml.etree.ElementTree as ET

DEVICES = [
    ("SM-S948B", "INS"), ("SM-S948B", "EUX"), ("SM-S948B", "PKD"),
    ("SM-S948B", "XSG"), ("SM-S948B", "BTE"), ("SM-S948B", "KSA"), ("SM-S948B", "TUR"),
    ("SM-S947B", "EUX"), ("SM-S947B", "INS"), ("SM-S942B", "EUX"), ("SM-S942B", "INS"),
    ("SM-S741B", "EUX"), ("SM-S741B", "INS"),
    ("SM-S938B", "INS"), ("SM-S938B", "EUX"), ("SM-S937B", "INS"), ("SM-S937B", "EUX"),
    ("SM-S936B", "EUX"), ("SM-S931B", "EUX"), ("SM-S731B", "EUX"),
    ("SM-S928B", "INS"), ("SM-S928B", "EUX"), ("SM-S926B", "EUX"),
    ("SM-S921B", "INS"), ("SM-S921B", "EUX"), ("SM-S721B", "EUX"),
    ("SM-S918B", "EUX"), ("SM-S911B", "EUX"), ("SM-S908B", "EUX"), ("SM-S901B", "EUX"),
    ("SM-F976B", "EUX"), ("SM-F776B", "EUX"), ("SM-F966B", "EUX"),
    ("SM-F766B", "EUX"), ("SM-F956B", "EUX"), ("SM-F741B", "EUX"),
    ("SM-F946B", "EUX"), ("SM-F731B", "EUX"),
    ("SM-A586B", "EUX"), ("SM-A586B", "INS"),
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

HEADERS = {"User-Agent": "Kies2.0_FUS"}
DISCORD_WEBHOOK = os.environ.get("DISCORD_WEBHOOK", "")
CACHE_FILE = "test_versions.json" if os.path.exists("test_versions.json") else "test_cache.json"

YEAR_CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
MONTH_CHARS = "ABCDEFGHIJKL"  # A=Jan ... L=Dec
MINOR_CHARS = "123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
ALPHANUM = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def next_chars(ch, steps=2):
    res = [ch]
    if ch in ALPHANUM:
        idx = ALPHANUM.index(ch)
        for s in range(1, steps + 1):
            if idx + s < len(ALPHANUM):
                res.append(ALPHANUM[idx + s])
    return res


def get_year_month_candidates():
    today = datetime.date.today()
    candidates = []
    for offset in (-1, 0, 1, 2, 3):
        m = today.month - 1 + offset
        y = today.year + m // 12
        m = m % 12 + 1
        y_idx = (y - 2024 + YEAR_CHARS.index("X")) % len(YEAR_CHARS)
        candidates.append((YEAR_CHARS[y_idx], MONTH_CHARS[m - 1]))
    return list(dict.fromkeys(candidates))


def get_live_build(model, csc):
    url = f"https://fota-cloud-dn.ospserver.net/firmware/{csc}/{model}/version.xml"
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        if r.status_code != 200:
            return None
        root = ET.fromstring(r.text)
        el = root.find("./firmware/version/latest")
        if el is not None and el.text:
            return el.text.strip()
    except Exception:
        pass
    return None


def get_test_hashes(model, csc):
    url = f"https://fota-cloud-dn.ospserver.net/firmware/{csc}/{model}/version.test.xml"
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        if r.status_code != 200:
            return [], r.status_code
        root = ET.fromstring(r.text)
        hashes = [el.text.strip() for el in root.findall("./firmware/version/upgrade/value") if el.text]
        return hashes, 200
    except Exception as e:
        return [], f"ERR:{e}"


def decode_hashes(model, csc, target_hashes):
    if not target_hashes:
        return {}
    live = get_live_build(model, csc)
    if not live or "/" not in live:
        return {}

    parts = live.split("/")
    if len(parts) < 3 or len(parts[0]) < 8:
        return {}

    cur_pda, cur_csc, cur_modem = parts[0], parts[1], parts[2]
    prefix = cur_pda[:-6]
    cur_bl = cur_pda[-5]
    cur_ui = cur_pda[-4]

    target_set = set(target_hashes)
    found = {}

    bl_list = next_chars(cur_bl, 2)
    ui_list = list(dict.fromkeys(next_chars(cur_ui, 2) + ["Z"]))
    ym_list = get_year_month_candidates()

    for t in ("S", "U"):
        for bl in bl_list:
            for ui in ui_list:
                for yr, mo in ym_list:
                    for mn in MINOR_CHARS:
                        cand_pda = f"{prefix}{t}{bl}{ui}{yr}{mo}{mn}"
                        tail4 = f"{ui}{yr}{mo}{mn}"
                        tail5 = f"{bl}{ui}{yr}{mo}{mn}"
                        tail5_cur_ui = f"{bl}{cur_ui}{yr}{mo}{mn}"

                        combos = [
                            f"{cand_pda}/{cur_csc}/{cur_modem}",
                            f"{cand_pda}/{cand_pda}/{cand_pda}",
                            cand_pda,
                        ]
                        if len(cur_csc) >= 5 and len(cur_modem) >= 5:
                            combos.extend([
                                f"{cand_pda}/{cur_csc[:-5]}{tail5}/{cur_modem}",
                                f"{cand_pda}/{cur_csc[:-5]}{tail5}/{cand_pda}",
                                f"{cand_pda}/{cur_csc[:-5]}{tail5}/{cur_modem[:-5]}{tail5_cur_ui}",
                                f"{cand_pda}/{cur_csc[:-4]}{tail4}/{cur_modem[:-4]}{tail4}",
                            ])

                        for combo in combos:
                            h = hashlib.md5(combo.encode("utf-8")).hexdigest()
                            if h in target_set and h not in found:
                                found[h] = cand_pda
                                if len(found) == len(target_set):
                                    return found
    return found


def send_discord(msg):
    if not DISCORD_WEBHOOK:
        print("DISCORD_WEBHOOK khali hai!")
        return
    try:
        r = requests.post(DISCORD_WEBHOOK, json={"content": msg}, timeout=15)
        print("Discord status:", r.status_code)
    except Exception as e:
        print("Discord error:", e)


def main():
    print("Webhook loaded:", bool(DISCORD_WEBHOOK), "| Cache:", CACHE_FILE)
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            cache = json.load(f)
    else:
        cache = {}

    updated = False
    ok_count = 0
    fail_list = []
    alerts_sent = 0

    for model, csc in DEVICES:
        key = f"{model}_{csc}"
        hashes, status = get_test_hashes(model, csc)
        if status != 200:
            fail_list.append(f"{key}({status})")
            continue
        ok_count += 1
        if not hashes:
            continue

        old_hashes = set(cache.get(key, []))
        new_hashes = [h for h in hashes if h not in old_hashes]

        if key in cache and new_hashes:
            decoded = decode_hashes(model, csc, new_hashes)
            lines = []
            for h in new_hashes:
                if h in decoded:
                    lines.append(f"• `{decoded[h]}`")
                else:
                    lines.append("• *(Build number decode nahi ho saka — encrypted)*")

            msg = (
                f"**NAYA TEST BUILD! {key}**\n"
                f"{len(new_hashes)} naya test/beta build spot hua! (Total: {len(hashes)})\n"
                + "\n".join(lines)
            )
            send_discord(msg)
            alerts_sent += 1

        if set(hashes) != old_hashes:
            cache[key] = hashes
            updated = True

    print(f"Summary -> OK: {ok_count}/{len(DEVICES)} | Alerts sent: {alerts_sent} | Updated: {updated}")
    if fail_list:
        print("Non-200 CSCs:", ", ".join(fail_list[:20]))

    if updated:
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(cache, f, indent=2)


if __name__ == "__main__":
    main()
