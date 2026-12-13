from pathlib import Path
import json
import xml.etree.ElementTree as ET
import csv

INPUT_PATH = Path("data/raw/members_of_parliament.json")
OUTPUT_DIR = Path("data/processed")


def clean_text(value: str | None) -> str | None:
    """Trim extra whitespace and turn empty strings into None."""
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned if cleaned != "" else None


def get_finnish_party(root: ET.Element) -> str | None:
    """Return the current Finnish parliamentary group, or most recent past one."""
    current = clean_text(root.findtext("Eduskuntaryhmat/NykyinenEduskuntaryhma/Nimi"))
    if current is not None:
        return current

    past_groups = []
    for item in root.findall("Eduskuntaryhmat/EdellisetEduskuntaryhmat/Eduskuntaryhma"):
        name = clean_text(item.findtext("Nimi"))
        if name is not None:
            past_groups.append(name)

    return past_groups[-1] if past_groups else None


def parse_mp_profile(mp: dict) -> dict:
    """Extract 1 clean profile row (dict) for a single MP."""
    root = ET.fromstring(mp["XmlDataFi"])
    return {
        "person_id": int(mp["personId"]),
        "first_name": clean_text(mp["firstname"]),
        "last_name": clean_text(mp["lastname"]),
        "party": get_finnish_party(root),
        "is_active": mp["party"] != "",
        "birth_year": clean_text(root.findtext("SyntymaPvm")),
        "gender": clean_text(root.findtext("SukuPuoliKoodi")),
        "profession": clean_text(root.findtext("Ammatti")),
        "birth_place": clean_text(root.findtext("SyntymaPaikka")),
    }


def parse_disclosures(mp: dict) -> list[dict]:
    """Extract all non-empty Sidonnaisuudet rows for a single MP."""
    root = ET.fromstring(mp["XmlDataFi"])
    rows = []

    for item in root.findall("Sidonnaisuudet/Sidonnaisuus"):
        detail = clean_text(item.findtext("Sidonta"))
        if detail is None:
            continue

        rows.append(
            {
                "person_id": int(mp["personId"]),
                "category": clean_text(item.findtext("RyhmaOtsikko")),
                "title": clean_text(item.findtext("Otsikko")),
                "detail": detail,
            }
        )

    return rows


def parse_ministers(mp: dict) -> list[dict]:

    root = ET.fromstring(mp["XmlDataFi"])
    rows = []

    for item in root.findall("ValtioneuvostonJasenyydet/Jasenyys"):
        role = clean_text(item.findtext("Nimi"))
        if role is None:
            continue

        rows.append(
            {
                "person_id": int(mp["personId"]),
                "role": role,
                "cabinet": clean_text(item.findtext("Hallitus")),
                "start_date": clean_text(item.findtext("AlkuPvm")),
                "end_date": clean_text(item.findtext("LoppuPvm")),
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


if __name__ == "__main__":
    with INPUT_PATH.open("r", encoding="utf-8") as f:
        raw_members = json.load(f)

    all_disclosures = []
    for mp in raw_members:
        all_disclosures.extend(parse_disclosures(mp))

    all_ministers = []
    for mp in raw_members:
        all_ministers.extend(parse_ministers(mp))

    mp_profiles = []
    for mp in raw_members:
        mp_profiles.append(parse_mp_profile(mp))

    save_csv(mp_profiles, OUTPUT_DIR / "mps.csv")
    save_csv(all_disclosures, OUTPUT_DIR / "disclosures.csv")
    save_csv(all_ministers, OUTPUT_DIR / "ministers.csv")
