# Run with: python manage.py import_fuel --file data/fuel_prices.csv
import csv
import time
import requests
from django.core.management.base import BaseCommand
from routes.models import FuelStation

class Command(BaseCommand):
    help = "Imports fuel station data from CSV and geocodes locations via Nominatim."

    def add_arguments(self, parser):
        parser.add_argument("--file", type=str, default="data/fuel_prices.csv", help="Path to the CSV file")
        parser.add_argument("--dry_run", action="store_true", help="Process data without saving to DB")

    def handle(self, *args, **options):
        file_path = options["file"]
        dry_run = options["dry_run"]

        stations_to_process = []
        unique_locations = set()

        # 1. Read CSV
        try:
            with open(file_path, mode="r", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    try:
                        price = float(row["Retail Price"])
                        location = (row["City"].strip(), row["State"].strip())
                        stations_to_process.append({
                            "name": row["Truckstop Name"].strip(),
                            "address": row["Address"].strip(),
                            "city": location[0],
                            "state": location[1],
                            "price": price
                        })
                        unique_locations.add(location)
                    except (ValueError, TypeError, KeyError):
                        continue
        except FileNotFoundError:
            self.stderr.write(self.style.ERROR(f"File not found: {file_path}"))
            return

        self.stdout.write(f"Found {len(stations_to_process)} rows with {len(unique_locations)} unique cities.")

        # 2. Geocode unique cities
        geocoded_cache = {}
        headers = {"User-Agent": "FuelRouteAPI/1.0"}
        skipped_cities = 0
        count = 0

        for city, state in unique_locations:
            query = f"{city},{state},USA"
            url = f"https://nominatim.openstreetmap.org/search?q={query}&format=json&limit=1"
            
            try:
                response = requests.get(url, headers=headers, timeout=10)
                data = response.json()
                
                if data:
                    geocoded_cache[(city, state)] = {
                        "lat": float(data[0]["lat"]),
                        "lon": float(data[0]["lon"])
                    }
                else:
                    skipped_cities += 1
            except Exception as e:
                self.stderr.write(f"Error geocoding {query}: {e}")
                skipped_cities += 1
            
            count += 1
            if count % 50 == 0:
                self.stdout.write(f"Geocoded {count}/{len(unique_locations)} cities...")
            
            # Respect Nominatim rate limit (1 request/sec)
            time.sleep(1.1)

        # 3. Create objects
        final_stations = []
        skipped_rows = 0

        for s in stations_to_process:
            loc = (s["city"], s["state"])
            if loc in geocoded_cache:
                final_stations.append(FuelStation(
                    name=s["name"],
                    address=s["address"],
                    city=s["city"],
                    state=s["state"],
                    price=s["price"],
                    lat=geocoded_cache[loc]["lat"],
                    lon=geocoded_cache[loc]["lon"]
                ))
            else:
                skipped_rows += 1

        # 4. Save to DB
        if not dry_run:
            FuelStation.objects.all().delete()
            FuelStation.objects.bulk_create(final_stations, batch_size=500)
            self.stdout.write(self.style.SUCCESS("Database updated."))
        else:
            self.stdout.write(self.style.WARNING("Dry run enabled. No changes made to DB."))

        # 5. Summary
        self.stdout.write(
            f"Geocoded: {len(geocoded_cache)} cities. "
            f"Imported: {len(final_stations)} stations. "
            f"Skipped: {skipped_rows} rows (due to geocoding failure or missing data)."
        )
