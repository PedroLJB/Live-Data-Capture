import httpx
from datetime import datetime, timedelta
import time
import json
import os

# API endpoint and headers
api = "https://sports.bet9ja.com/desktop/feapi/PalimpsestLiveAjax/GetLiveEventsV3?v_cache_version=1.273.1.18"
headers = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/133.0.0.0 Safari/537.36 Edg/133.0.0.0',
    'Accept-Language': 'en-GB,en;q=0.9,en-US;q=0.8',
    'Referer': 'https://sports.bet9ja.com/',
    'DNT': '1'
}

# output directory, can be changed as needed
output_dir = "C:\\Scraped_Jsonlines"
os.makedirs(output_dir, exist_ok=True)

# Initialize date and output file
current_date = datetime.utcnow().strftime("%Y%m%d")
output_file = os.path.join(output_dir, f"bronze_layer_9ja_live_events_{current_date}.jsonl")

print("Scraper started. Running every minute, aligned to the clock...")
print("Output will be saved to:", os.path.abspath(output_file))

while True:
    cycle_start = datetime.utcnow()
    print(f"\nCycle started at {cycle_start.isoformat()}")

    # Check for date rollover and rotate log file
    new_date = datetime.utcnow().strftime("%Y%m%d")
    if new_date != current_date:
        current_date = new_date
        output_file = os.path.join(output_dir, f"bronze_layer_9ja_live_events_{current_date}.jsonl")
        print(f"New day detected. Switched to new output file: {output_file}")

    try:
        with httpx.Client(verify=False) as client:
            r = client.get(api, headers=headers, timeout=10)
            r.raise_for_status()
            data = r.json()

            event_ids = []
            event_data = data['D']['E']

            for eid, event_details in event_data.items():
                ds_value = event_details.get("DS", "")
                if "Z." in ds_value or "SRL" in ds_value or "( )" in ds_value:
                    continue

                event_ids.append(eid)

            if not event_ids:
                print("No football games found.")
            else:
                print(f"Collected {len(event_ids)} active event IDs this cycle.")

                with open(output_file, 'a', encoding='utf-8') as f:
                    processed_count = 0
                    for event_id in event_ids:
                        try:
                            event_api = f"https://sports.bet9ja.com/desktop/feapi/PalimpsestLiveAjax/GetLiveEventV2?EVENTID={event_id}"
                            r = client.get(event_api, headers=headers, timeout=10)
                            r.raise_for_status()
                            event_details = r.json()

                            event_details["_scraped_at"] = datetime.utcnow().isoformat()

                            f.write(json.dumps(event_details) + "\n")

                            processed_count += 1
                            print(f"Stored event {event_id}")

                            time.sleep(0.3)

                        except httpx.RequestError as e:
                            print(f"Error fetching details for event {event_id}: {e}")

                print(f"Processed {processed_count} events this cycle.")

    except Exception as e:
        print(f"Error during scraping cycle for Bet9ja: {e}. Continuing...")

    # After scrape, calculate how long it took (for scraping cycle timing)
    elapsed = (datetime.utcnow() - cycle_start).total_seconds()

    if elapsed < 60:
        sleep_time = 60 - elapsed
        print(f"Cycle took {elapsed:.2f}s. Sleeping for {sleep_time:.2f}s until next cycle...\n")
        time.sleep(sleep_time)
    else:
        print(f"Cycle took {elapsed:.2f}s (longer than 60s). Starting next cycle immediately...\n")
