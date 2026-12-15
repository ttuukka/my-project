import argparse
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


def get_constituency(root: ET.Element) -> str | None:
    """Return the current constituency (vaalipiiri), or most recent past one."""
    current = get_text(root, "Vaalipiirit/NykyinenVaalipiiri/Nimi")
    if current is not None:
        return current

    past_constituencies = []
    for item in root.findall("Vaalipiirit/EdellisetVaalipiirit/VaaliPiiri"):
        name = get_text(item, "Nimi")
        if name is not None:
            past_constituencies.append(name)

    return past_constituencies[-1] if past_constituencies else None


def parse_mp_profile(mp: dict, root: ET.Element) -> dict:
    """Extract 1 clean profile row (dict) for a single MP."""
    return {
        "person_id": int(mp["personId"]),
        "first_name": clean_text(mp["firstname"]),
        "last_name": clean_text(mp["lastname"]),
        "party": get_finnish_party(root),
        "constituency": get_constituency(root),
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


def parse_committees(person_id: int, root: ET.Element) -> list[dict]:
    """Extract current and past committee/body membership rows for a single MP."""
    rows = []
    sections = [
        ("NykyisetToimielinjasenyydet/Toimielin", True),
        ("AiemmatToimielinjasenyydet/Toimielin", False),
    ]

    for path, is_current in sections:
        for body in root.findall(path):
            committee_name = get_text(body, "Nimi")
            if committee_name is None:
                continue

            committee_code = get_text(body, "Tunnus")
            is_committee = body.attrib.get("OnkoValiokunta") == "true"
            memberships = body.findall("Jasenyys")

            if not memberships:
                rows.append(
                    {
                        "person_id": person_id,
                        "committee_name": committee_name,
                        "committee_code": committee_code,
                        "is_committee": is_committee,
                        "role": None,
                        "start_date": None,
                        "end_date": None,
                        "period": None,
                        "is_current": is_current,
                    }
                )
                continue

            for membership in memberships:
                rows.append(
                    {
                        "person_id": person_id,
                        "committee_name": committee_name,
                        "committee_code": committee_code,
                        "is_committee": is_committee,
                        "role": get_text(membership, "Rooli"),
                        "start_date": get_text(membership, "AlkuPvm"),
                        "end_date": get_text(membership, "LoppuPvm"),
                        "period": get_text(membership, "AikaJakso"),
                        "is_current": is_current,
                    }
                )

    return rows


def parse_education(person_id: int, root: ET.Element) -> list[dict]:
    """Extract all education/degree rows (Koulutukset) for a single MP."""
    rows = []

    for item in root.findall("Koulutukset/Koulutus"):
        degree = get_text(item, "Nimi")
        school = get_text(item, "Oppilaitos")
        year = get_text(item, "Vuosi")
        if degree is None and school is None:
            continue

        rows.append(
            {
                "person_id": person_id,
                "degree": degree,
                "school": school,
                "year": year,
            }
        )

    return rows


def parse_terms(person_id: int, root: ET.Element) -> list[dict]:
    """Extract parliamentary term start/end dates (Edustajatoimet) for a single MP."""
    rows = []

    for item in root.findall("Edustajatoimet/Edustajatoimi"):
        start_date = get_text(item, "AlkuPvm")
        end_date = get_text(item, "LoppuPvm")
        if start_date is None and end_date is None:
            continue

        rows.append(
            {
                "person_id": person_id,
                "start_date": start_date,
                "end_date": end_date,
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


def main(input_path: Path = INPUT_PATH) -> None:
    """Load raw JSON, parse XML once per MP, and save processed CSV tables."""
    with input_path.open("r", encoding="utf-8") as f:
        raw_members = json.load(f)

    mp_profiles = []
    all_disclosures = []
    all_ministers = []
    all_committees = []
    all_education = []
    all_terms = []

    for mp in raw_members:
        person_id = int(mp["personId"])
        root = ET.fromstring(mp["XmlDataFi"])

        mp_profiles.append(parse_mp_profile(mp, root))
        all_disclosures.extend(parse_disclosures(person_id, root))
        all_ministers.extend(parse_ministers(person_id, root))
        all_committees.extend(parse_committees(person_id, root))
        all_education.extend(parse_education(person_id, root))
        all_terms.extend(parse_terms(person_id, root))

    save_csv(mp_profiles, OUTPUT_DIR / "mps.csv")
    save_csv(all_disclosures, OUTPUT_DIR / "disclosures.csv")
    save_csv(all_ministers, OUTPUT_DIR / "ministers.csv")
    save_csv(all_committees, OUTPUT_DIR / "committees.csv")
    save_csv(all_education, OUTPUT_DIR / "education.csv")
    save_csv(all_terms, OUTPUT_DIR / "terms.csv")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Parse Eduskunta MP XML into CSVs.")
    parser.add_argument(
        "--input",
        type=Path,
        default=INPUT_PATH,
        help="Path to raw members JSON file.",
    )
    args = parser.parse_args()
    main(args.input)
