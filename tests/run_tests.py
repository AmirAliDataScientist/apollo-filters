from config_loader import load_filter_config
from apollo_client.client import ApolloClient
from utils.csv_loader import load_domains_from_csv

print("RUNNING FILE:", __file__)
CSV_PATH = r"C:\Users\amir\OneDrive\Desktop\sample_API.csv"


def people_payload(domains, titles, locations=None):
    payload = {
        "q_organization_domains_list": domains,
        "person_titles": titles,
        "include_similar_titles": True,
        "page": 1,
        "per_page": 1,
    }
    if locations:
        payload["person_locations"] = locations
    return payload


def get_count(client, payload) -> int:
    resp = client.search_people(payload)
    return int(resp.get("total_entries", 0))


def full_test():
    filters = load_filter_config()
    client = ApolloClient()

    titles = filters["engineer_titles"]["titles"]
    regions = filters["regions"]

    # 🔹 load domains dynamically from CSV
    domains = load_domains_from_csv(CSV_PATH)

    print(f"Loaded {len(domains)} domains from CSV")

    for domain in domains:
        # global total (no location filter)
        global_total = get_count(
            client,
            people_payload([domain], titles)
        )

        uk = get_count(client, people_payload([domain], titles, regions["uk"]))
        eu = get_count(client, people_payload([domain], titles, regions["europe"]))
        me = get_count(client, people_payload([domain], titles, regions["middle_east"]))
        us = get_count(client, people_payload([domain], titles, regions["us"]))
        sea = get_count(client, people_payload([domain], titles, regions["sea_presence"]))

        other = max(0, global_total - (uk + eu + me + us + sea))

        print(
            f"{domain} | "
            f"UK={uk} EU={eu} ME={me} US={us} OTHER={other} SEA={sea} GLOBAL={global_total}"
        )


if __name__ == "__main__":
    full_test()
