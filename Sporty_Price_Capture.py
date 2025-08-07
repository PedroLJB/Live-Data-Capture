import requests
from datetime import datetime, timedelta
import time
import json
import os

# API endpoint and headers
api = "https://www.sportybet.com/api/ng/factsCenter/liveOrPrematchEvents?sportId=sr%3Asport%3A1"
headers = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/133.0.0.0 Safari/537.36 Edg/133.0.0.0",
    "Accept-Language": "en-GB,en;q=0.9,en-US;q=0.8",
    "Referer": "https://www.sportybet.com/ng/sport/",
    "DNT": "1"
}

# output directory, can be changed as needed
output_dir = "C:\\Scraped_Jsonlines"
os.makedirs(output_dir, exist_ok=True)

# Initialize date and output file
current_date = datetime.utcnow().strftime("%Y%m%d")
output_file = os.path.join(output_dir, f"bronze_layer_sporty_live_events_{current_date}.jsonl")

print("Scraper started. Running every minute, aligned to the clock...")
print("Output will be saved to:", os.path.abspath(output_file))

while True:
    cycle_start = datetime.utcnow()
    print(f"\nCycle started at {cycle_start.isoformat()}")

    # Check for date rollover and rotate log file
    new_date = datetime.utcnow().strftime("%Y%m%d")
    if new_date != current_date:
        current_date = new_date
        output_file = os.path.join(output_dir, f"bronze_layer_sporty_live_events_{current_date}.jsonl")
        print(f"New day detected. Switched to new output file: {output_file}")

    try:
        # Fetch live feed
        r = requests.get(api, headers=headers, timeout=10)
        r.raise_for_status()
        data = r.json()

        # Extract current Football event IDs
        event_ids = []
        for tournament in data.get("data", []):
            tournament_name = tournament.get("name", "")
            if "SRL" not in tournament_name:
                for event in tournament.get("events", []):
                    full_event_id = event.get("eventId", "")
                    if full_event_id:
                        numeric_event_id = full_event_id.split(":")[-1]
                        event_ids.append(numeric_event_id)

        if not event_ids:
            print("No football games found.")
        else:
            print(f"Found {len(event_ids)} active football events")

            try:
                with open(output_file, 'a', encoding='utf-8') as f:
                    processed_count = 0
                    for event_id in event_ids:
                        try:
                            event_api = f"https://www.sportybet.com/api/ng/factsCenter/event?eventId=sr%3Amatch%3A{event_id}"
                            r = requests.get(event_api, headers=headers, timeout=10)
                            r.raise_for_status()
                            event_data = r.json()

                            # Attach timestamp for tracking freshness
                            event_data["_scraped_at"] = datetime.utcnow().isoformat()

                            # Write to JSON Lines file
                            f.write(json.dumps(event_data) + "\n")

                            processed_count += 1
                            print(f"Stored event {event_id}")

                            time.sleep(0.3)

                        except requests.RequestException as e:
                            print(f"Error fetching data for event {event_id}: {e}")

                print(f"Processed {processed_count} events this cycle.")

            except (OSError, IOError) as file_error:
                print(f"Error opening or writing to file: {file_error}")

    except Exception as e:
        print(f"Error during scraping cycle for Sportybet: {e}. Continuing...")

    # After scrape, calculate how long it took (for scraping cycle timing)
    elapsed = (datetime.utcnow() - cycle_start).total_seconds()

    if elapsed < 60:
        sleep_time = 60 - elapsed
        print(f"Cycle took {elapsed:.2f}s. Sleeping for {sleep_time:.2f}s until next cycle...\n")
        time.sleep(sleep_time)
    else:
        print(f"Cycle took {elapsed:.2f}s (longer than 60s). Starting next cycle immediately...\n")
