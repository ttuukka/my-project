from pathlib import Path
import json
import time
import requests

URL = "https://avoindata.eduskunta.fi/api/v1/tables/MemberOfParliament/rows"
OUTPUT_PATH = Path("data/raw/members_of_parliament.json")
HEADERS = {
    "Accept": "application/json",
    "User-Agent": "eduskunta-elt-pipeline/1.0 (+https://github.com/ttuukka/my-project)",
}


def fetch_page(session: requests.Session, page: int, per_page: int = 100) -> dict:
    """Fetch a single page from the Eduskunta MemberOfParliament API."""
    try:
        response = session.get(
            URL, params={"perPage": per_page, "page": page}, timeout=30
        )
        response.raise_for_status()
        return response.json()
    except requests.RequestException as err:
        print(f"Error fetching page {page}: {err}")
        raise


def fetch_all_members(per_page: int = 100, max_pages: int | None = None) -> list[dict]:
    """Fetch all MP records across paginated API responses."""
    all_records = []
    page = 0

    with requests.Session() as session:
        session.headers.update(HEADERS)
        while True:
            payload = fetch_page(session, page=page, per_page=per_page)

            columns = payload["columnNames"]
            rows = payload["rowData"]
            page_records = [dict(zip(columns, row)) for row in rows]
            all_records.extend(page_records)

            print(
                f"Page {page}: fetched {len(page_records)} rows (total: {len(all_records)})"
            )

            if not payload.get("hasMore"):
                break

            page += 1
            if max_pages is not None and page >= max_pages:
                print(f"Reached test cap of {max_pages} pages, stopping.")
                break

            time.sleep(0.2)

    return all_records


def save_raw_json(records: list[dict], output_path: Path) -> None:
    """Save extracted records to a UTF-8 JSON file."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)
    print(f"Saved {len(records)} total records to {output_path}")


if __name__ == "__main__":
    members = fetch_all_members(per_page=100, max_pages=None)
    save_raw_json(members, OUTPUT_PATH)
