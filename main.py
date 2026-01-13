
from datetime import datetime
from zoneinfo import ZoneInfo
import time
import csv
import requests
from bs4 import BeautifulSoup

USER_AGENT = "Michal Raczkiewicz (+contact: michal.raczkiewicz0@gmail.com)"
BASE_URL = "https://rozklad.pkp.pl/pl/sq"

OUTPUT_CSV = "uic_station_codes.csv"
RATE_LIMIT_SECONDS = 0.01

def build_url(code, date_str, time_str):
    params = {
        "boardType": "dep",
        "input": code,
        "disableEquivs": "yes",
        "date": date_str,
        "time": time_str,
        "maxJourneys": "5",
        "ld": "mobil",
        "start": "yes",
    }
    return BASE_URL, params

def parse_station(doc: BeautifulSoup, code: str):
    station_name = ""

    if not station_name:
        from_input = doc.select_one('form[name="sq_query"] input.station-autocomplete[placeholder]')
        if from_input and from_input.has_attr("placeholder"):
            station_name = from_input["placeholder"].strip()

    # Valid if results table exists or we found a station name
    has_results = bool(doc.select(".sq-results tbody tr"))
    valid = bool(station_name) or has_results
    return station_name, valid

def fetch_code(session: requests.Session, code: str, date_str: str, time_str: str, retries=2):
    url, params = build_url(code, date_str, time_str)
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml",
        "Accept-Language": "pl,en;q=0.8",
    }
    last_status = None
    for attempt in range(retries + 1):
        try:
            resp = session.get(url, params=params, headers=headers, timeout=20)
            last_status = resp.status_code
            if resp.status_code == 200:
                doc = BeautifulSoup(resp.text, "html.parser")
                station_name, valid = parse_station(doc, code)
                return station_name, valid, "200"
            elif resp.status_code in (429, 503):
                time.sleep(2.0 * (attempt + 1))
                continue
            else:
                return "", False, str(resp.status_code)
        except requests.RequestException as e:
            last_status = f"ERROR:{e.__class__.__name__}"
            time.sleep(1.0 * (attempt + 1))
    return "", False, str(last_status)

def main():
    tz = ZoneInfo("Europe/Warsaw")
    now = datetime.now(tz)
    date_str = now.strftime("%d.%m.%y")
    time_str = now.strftime("%H:%M")

    start_suffix = 0
    end_suffix = 99999

    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["uic_code", "station_name"])

        with requests.Session() as session:
            for suffix in range(start_suffix, end_suffix + 1):
                code = f"51{suffix:05d}"
                station_name, valid, status = fetch_code(session, code, date_str, time_str)
                if valid:
                    writer.writerow([code, station_name])
                    print(f"{code} {station_name}")
                time.sleep(RATE_LIMIT_SECONDS)

                if suffix % 10000 == 0:
                    print(suffix)

    print(f"Done. Results saved to {OUTPUT_CSV}")

if __name__ == "__main__":
    main()