import requests
from datetime import datetime
import time
import json
import os

# API endpoint and headers
api = "https://sportsapicdn-desktop.betking.com/api/feeds/live"
headers = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/133.0.0.0 Safari/537.36 Edg/133.0.0.0',
    'Accept-Language': 'en-GB,en;q=0.9,en-US;q=0.8',
    'Referer': 'https://www.betking.com/sports/s',
    'DNT': '1'
}

# Bronze layer directory, change if needed
output_dir = "C:\\Scraped_Jsonlines"
os.makedirs(output_dir, exist_ok=True)

# Initialize output file for today
current_date = datetime.utcnow().strftime("%Y%m%d")
output_file = os.path.join(output_dir, f"bronze_layer_bk_live_events_{current_date}.jsonl")

print("BetKing scraper started. Running every minute, aligned to the clock...")

while True:
    cycle_start = datetime.utcnow()
    print(f"\nCycle started at {cycle_start.isoformat()}")

    # Check if a new date has started
    new_date = datetime.utcnow().strftime("%Y%m%d")
    if new_date != current_date:
        current_date = new_date
        output_file = os.path.join(output_dir, f"bronze_layer_bk_live_events_{current_date}.jsonl")
        print(f"New day detected. Switched to new output file: {output_file}")

    try:
        # Fetch live feed
        r = requests.get(api, headers=headers, timeout=10)
        r.raise_for_status()
        data = r.json()

        # Extract current Football event IDs
        current_event_ids = []
        for item in data:
            if item.get('Name') == 'Football':
                for tournament in item.get('Tournaments', []):
                    for event in tournament.get('Events', []):
                        event_name = event.get('Name')
                        if 'SRL' not in event_name:
                            event_id = event.get('Id')
                            current_event_ids.append(event_id)

        if not current_event_ids:
            print("No football games found.")

        else:
            print(f"Found {len(current_event_ids)} active football events")

            # Fetch each event’s detailed data
            with open(output_file, 'a', encoding='utf-8') as f:
                processed_count = 0
                for event_id in current_event_ids:
                    try:
                        event_api = f"https://sportsapicdn-desktop.betking.com/api/feeds/live/{event_id}/en"
                        r = requests.get(event_api, headers=headers, timeout=10)
                        r.raise_for_status()
                        event_data = r.json()

                        # Attach timestamp for tracking freshness
                        event_data["_scraped_at"] = datetime.utcnow().isoformat()

                        # Write to JSON Lines file
                        f.write(json.dumps(event_data) + "\n")

                        processed_count += 1
                        print(f"Stored event {event_id}")

                        time.sleep(0.3)  # Avoid hammering the API

                    except Exception as e:
                        print(f"Failed to fetch event {event_id}: {e}")

            print(f"Processed {processed_count} events this cycle.")

    except Exception as e:
        print(f"Error during scraping cycle: {e}. Retrying next minute...")

    # Align to the next full minute
    elapsed = (datetime.utcnow() - cycle_start).total_seconds()
    
    if elapsed < 60:
        sleep_time = 60 - elapsed
        print(f"Cycle took {elapsed:.2f}s. Sleeping for {sleep_time:.2f}s until next cycle...\n")
        time.sleep(sleep_time)
    else:
        print(f"Cycle took {elapsed:.2f}s (longer than 60s). Starting next cycle immediately...\n")
