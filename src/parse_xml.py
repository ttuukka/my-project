import csv
import json
from pathlib import Path
import xml.etree.ElementTree as ET

INPUT_PATH = Path("data/raw/members_of_parliament.json")
OUTPUT_DIR = Path("data/processed")


def clean_text(value: str | None) -> str | None:
    """Trim extra whitespace and turn empty strings into None."""
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned if cleaned != "" else None


def get_text(element: ET.Element, path: str) -> str | None:
    """Find an XML tag and return trimmed text, or None if empty/missing."""
    return clean_text(element.findtext(path))


def get_finnish_party(root: ET.Element) -> str | None:
    """Return the current Finnish parliamentary group, or most recent past one."""
    current = get_text(root, "Eduskuntaryhmat/NykyinenEduskuntaryhma/Nimi")
    if current is not None:
        return current

    past_groups = []
    for item in root.findall("Eduskuntaryhmat/EdellisetEduskuntaryhmat/Eduskuntaryhma"):
        name = get_text(item, "Nimi")
        if name is not None:
            past_groups.append(name)

    return past_groups[-1] if past_groups else None


def parse_mp_profile(mp: dict, root: ET.Element) -> dict:
    """Extract 1 clean profile row (dict) for a single MP."""
    return {
        "person_id": int(mp["personId"]),
        "first_name": clean_text(mp["firstname"]),
        "last_name": clean_text(mp["lastname"]),
        "party": get_finnish_party(root),
        "is_active": mp["party"] != "",
        "birth_year": get_text(root, "SyntymaPvm"),
        "gender": get_text(root, "SukuPuoliKoodi"),
        "profession": get_text(root, "Ammatti"),
        "birth_place": get_text(root, "SyntymaPaikka"),
    }


def parse_disclosures(person_id: int, root: ET.Element) -> list[dict]:
    """Extract all non-empty Sidonnaisuudet rows for a single MP."""
    rows = []

    for item in root.findall("Sidonnaisuudet/Sidonnaisuus"):
        detail = get_text(item, "Sidonta")
        if detail is None:
            continue

        rows.append(
            {
                "person_id": person_id,
                "category": get_text(item, "RyhmaOtsikko"),
                "title": get_text(item, "Otsikko"),
                "detail": detail,
            }
        )

    return rows


def parse_ministers(person_id: int, root: ET.Element) -> list[dict]:
    """Extract all cabinet minister appointment rows for a single MP."""
    rows = []

    for item in root.findall("ValtioneuvostonJasenyydet/Jasenyys"):
        role = get_text(item, "Nimi")
        if role is None:
            continue

        rows.append(
            {
                "person_id": person_id,
                "role": role,
                "cabinet": get_text(item, "Hallitus"),
                "start_date": get_text(item, "AlkuPvm"),
                "end_date": get_text(item, "LoppuPvm"),
            }
        )

    return rows


def save_csv(rows: list[dict], output_path: Path) -> None:
    """Save a list of dicts to a UTF-8 CSV file."""
    if not rows:
        print(f"No rows to save for {output_path}")
        return

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0].keys())

    with output_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Saved {len(rows)} rows to {output_path}")


def main() -> None:
    """Load raw JSON, parse XML once per MP, and save 3 processed CSV tables."""
    with INPUT_PATH.open("r", encoding="utf-8") as f:
        raw_members = json.load(f)

    mp_profiles = []
    all_disclosures = []
    all_ministers = []

    for mp in raw_members:
        person_id = int(mp["personId"])
        root = ET.fromstring(mp["XmlDataFi"])

        mp_profiles.append(parse_mp_profile(mp, root))
        all_disclosures.extend(parse_disclosures(person_id, root))
        all_ministers.extend(parse_ministers(person_id, root))

    save_csv(mp_profiles, OUTPUT_DIR / "mps.csv")
    save_csv(all_disclosures, OUTPUT_DIR / "disclosures.csv")
    save_csv(all_ministers, OUTPUT_DIR / "ministers.csv")


if __name__ == "__main__":
    main()
