import glob
import os
import re
from datetime import date, datetime

BEDS_DIR = "garden/beds"
STATUS_FILE = "garden/STATUS.md"


def parse_frontmatter(text):
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", text, re.DOTALL)
    if not match:
        return None, text
    raw_yaml, body = match.group(1), match.group(2)
    data = {}
    for line in raw_yaml.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            v = v.split("#")[0].strip().strip('"').strip("'")
            data[k.strip()] = v
    return data, body


def in_mmdd_window(today, window_str):
    if not window_str or window_str.lower() == "none" or "to" not in window_str:
        return False
    try:
        start_s, end_s = [x.strip() for x in window_str.split("to")]
        sm, sd = map(int, start_s.split("-"))
        em, ed = map(int, end_s.split("-"))
        start_d = date(today.year, sm, sd)
        end_d = date(today.year, em, ed)
        if start_d <= end_d:
            return start_d <= today <= end_d
        return today >= start_d or today <= end_d
    except Exception:
        return False


def update_garden():
    today = date.today()
    bed_files = sorted(glob.glob(os.path.join(BEDS_DIR, "*.md")))
    bulletins = []

    for path in bed_files:
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()

        data, body = parse_frontmatter(content)
        if not data:
            continue

        name = data.get("name", os.path.basename(path))
        planted_str = data.get("planted_on", str(today))
        germ_days = int(data.get("germination_days", 14))
        perennial = data.get("perennial", "true").lower() == "true"
        bloom_win = data.get("bloom_window", "none")
        harvest_win = data.get("harvest_window", "none")
        last_watered_str = data.get("last_watered_on", planted_str)

        try:
            planted_date = datetime.strptime(planted_str, "%Y-%m-%d").date()
        except ValueError:
            planted_date = today

        try:
            watered_date = datetime.strptime(last_watered_str, "%Y-%m-%d").date()
        except ValueError:
            watered_date = planted_date

        age_days = (today - planted_date).days
        dry_days = (today - watered_date).days

        # Lebenszyklus bestimmen
        if age_days < germ_days:
            new_status = "seed"
        elif in_mmdd_window(today, harvest_win):
            new_status = "harvest_ready"
        elif in_mmdd_window(today, bloom_win):
            new_status = "blooming"
        elif not perennial and age_days > 365:
            new_status = "withered"
        else:
            new_status = "sprout" if age_days < germ_days + 30 else "growing"

        # Status im Datei-Kopf aktualisieren
        updated_content = re.sub(
            r'(^status:\s*["\']?).*?(["\']?\s*(?:#.*)?$)',
            rf'\g<1>{new_status}\g<2>',
            content,
            count=1,
            flags=re.MULTILINE,
        )
        if updated_content != content:
            with open(path, "w", encoding="utf-8") as f:
                f.write(updated_content)

        # Letzten Log-Eintrag auslesen (falls vorhanden)
        log_lines = [
            l.strip() for l in body.splitlines() if l.strip().startswith("- **")
        ]
        last_note = f" — *Latest log:* {log_lines[-1][2:]}" if log_lines else ""

        moisture = (
            f"soil is very dry ({dry_days}d since last watering)"
            if dry_days >= 10
            else f"watered {dry_days}d ago"
        )
        rel_path = path.replace("\\", "/")
        bulletins.append(
            f"- **{name}** ([`{os.path.basename(path)}`](../{rel_path})): "
            f"currently **{new_status}** ({moisture}){last_note}"
        )

    lines = [
        "# Daily Garden Bulletin",
        "",
        f"> *Updated automatically by the Park Keeper's calendar on **{today.isoformat()}**.*",
        "",
    ]
    if bulletins:
        lines.extend(bulletins)
    else:
        lines.append("*(The garden beds are freshly tilled. No seeds have been planted yet.)*")

    with open(STATUS_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    update_garden()
