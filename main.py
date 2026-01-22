import csv
import time
from pathlib import Path

from config_loader import load_filter_config
from apollo_client.client import ApolloClient
from utils.csv_loader import load_domains_from_csv

# Debug helper: confirms which file PyCharm/CLI is executing.
# Useful when multiple entrypoints exist (tests vs main).
print("RUNNING FILE:", __file__)


# -----------------------------
# Pipeline Inputs / Outputs
# -----------------------------

# Input CSV containing domains (must include a 'domain' column).
# Domains change frequently, so they are treated as an external input
# rather than being stored in YAML or hardcoded in code.
CSV_IN_PATH = r"C:\\Users\\amir\\OneDrive\\Desktop\\sample_API.csv"

# Output CSV where aggregated results are saved.
# This is the primary artifact produced by this pipeline run.
CSV_OUT_PATH = r"C:\Users\amir\OneDrive\Desktop\apollo_api\apollo_engineer_counts_output.csv"

# Small delay between domains to reduce the chance of API throttling/timeouts
# during large batch runs (100+ domains).
SLEEP_SECONDS = 0.15


def people_payload(domain: str, titles: list[str], locations: list[str] | None = None) -> dict:
    # Build a People Search payload for a single company domain.
    # We use per_page=1 because we only need the estimated total count (total_entries),
    # not the full list of people. This keeps responses lightweight and faster.
    payload = {
        "q_organization_domains_list": [domain],
        "person_titles": titles,
        "include_similar_titles": True,
        "page": 1,
        "per_page": 1,
    }

    # When locations are provided, Apollo returns counts only for that region bucket.
    if locations:
        payload["person_locations"] = locations

    return payload


def get_count(client: ApolloClient, payload: dict) -> int:
    # Executes a People Search request and extracts the estimated count.
    # Apollo returns counts via the "total_entries" field.
    resp = client.search_people(payload)
    return int(resp.get("total_entries", 0))


def safe_region(regions: dict, key: str) -> list[str]:
    # Defensive helper: returns a list of locations for a region key, or an empty list.
    # This prevents KeyError if a region bucket is missing from filters.yaml.
    value = regions.get(key)
    return value if isinstance(value, list) else []


def main():
    # Load filter definitions from YAML so that business logic is data-driven:
    # - engineer title matching list
    # - region buckets (UK/EU/ME/US/SEA)
    filters = load_filter_config()

    # ApolloClient reads API key from environment + base_url from auth.yaml
    client = ApolloClient()

    titles = filters["engineer_titles"]["titles"]
    regions = filters.get("regions", {})

    # Load domains dynamically from CSV so every run can operate on a fresh domain list
    domains = load_domains_from_csv(CSV_IN_PATH)
    print(f"Loaded {len(domains)} domains from: {CSV_IN_PATH}")

    # Collect results for all domains in memory, then write once at the end.
    # This makes the CSV output consistent and avoids partial writes.
    rows: list[dict] = []

    for i, domain in enumerate(domains, start=1):
        try:
            # Total engineers for this domain across all locations (no location filter).
            # Used as the base to calculate "other_locations".
            total_all = get_count(client, people_payload(domain, titles))

            # Region-bucket counts based on person location.
            uk = get_count(client, people_payload(domain, titles, safe_region(regions, "uk")))
            eu = get_count(client, people_payload(domain, titles, safe_region(regions, "europe")))
            me = get_count(client, people_payload(domain, titles, safe_region(regions, "middle_east")))
            us = get_count(client, people_payload(domain, titles, safe_region(regions, "us")))
            sea = get_count(client, people_payload(domain, titles, safe_region(regions, "sea_presence")))

            # "Other" is derived by subtracting known buckets from the global total.
            # Note: Apollo counts are estimates, so small inconsistencies can occur.
            other = max(0, total_all - (uk + eu + me + us + sea))

            row = {
                "domain": domain,
                "uk": uk,
                "europe": eu,
                "middle_east": me,
                "us": us,
                "sea": sea,
                "other_locations": other,
                "total_all_locations": total_all,  # kept for audit/debugging
            }
            rows.append(row)

            # Console progress output for monitoring long runs
            print(
                f"[{i}/{len(domains)}] {domain} | "
                f"UK={uk} EU={eu} ME={me} US={us} SEA={sea} OTHER={other} TOTAL={total_all}"
            )

            # Rate-limit friendly pacing between domains
            time.sleep(SLEEP_SECONDS)

        except Exception as e:
            # If one domain fails (timeout, bad domain, API hiccup),
            # we log the error and continue the batch run.
            rows.append({
                "domain": domain,
                "uk": "",
                "europe": "",
                "middle_east": "",
                "us": "",
                "sea": "",
                "other_locations": "",
                "total_all_locations": "",
                "error": str(e),
            })
            print(f"[{i}/{len(domains)}] {domain} | ERROR: {e}")

    # -----------------------------
    # Write results to output CSV
    # -----------------------------

    out_path = Path(CSV_OUT_PATH)

    # Ensure output folder exists (e.g. Desktop/apollo_api/)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    # Fixed schema for consistent CSV output
    fieldnames = [
        "domain",
        "uk",
        "europe",
        "middle_east",
        "us",
        "sea",
        "other_locations",
        "total_all_locations",
        "error",
    ]

    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            # Ensure all expected keys exist for every row
            for k in fieldnames:
                r.setdefault(k, "")
            writer.writerow(r)

    # Final confirmation (helps locate output during debugging)
    print(f"\n✅ CSV successfully saved at:\n{out_path.resolve()}")
    print(f"📂 File exists? {out_path.exists()}")


if __name__ == "__main__":
    # Entry point: allows running this file directly (python main.py)
    main()
