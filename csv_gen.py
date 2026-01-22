from selenium import webdriver
from selenium.webdriver.common.by import By
import csv
import time
import random

# ---- Configuration ----
PAGES_TO_SCRAPE = 5
OUTPUT_CSV = "arrests_edge_full.csv"

# ---- Initialize Edge WebDriver ----
options = webdriver.EdgeOptions()
options.add_argument("--headless")
options.add_argument("--disable-gpu")
driver = webdriver.Edge(options=options)

all_records = []

for page in range(1, PAGES_TO_SCRAPE + 1):
    url = f"https://idaho.arrests.org/search.php?county=233&page={page}&results=14&fpartial=True&startdate=10%2F01%2F2025&enddate=10%2F31%2F2025"
    print(f"Fetching search page {page}")
    driver.get(url)
    time.sleep(random.uniform(1, 2))

    # Get all arrest blocks
    blocks = driver.find_elements(By.CSS_SELECTOR, "div.booking, div.record, div.listing")

    for b in blocks:
        try:
            a_tag = b.find_element(By.TAG_NAME, "a")
            profile_url = a_tag.get_attribute("href")
        except:
            continue

        # Visit profile page
        driver.get(profile_url)
        time.sleep(random.uniform(1, 2))

        rec = {"Profile URL": profile_url}

        # Get all text lines
        txt_lines = driver.find_element(By.TAG_NAME, "body").text.splitlines()

        current_section = None
        for line in txt_lines:
            line = line.strip()
            if not line:
                continue

            # Detect sections
            if line.lower() == "arrest information":
                current_section = "arrest"
                continue
            elif line.lower() == "personal information":
                current_section = "personal"
                continue
            elif line.lower() == "charges":
                current_section = "charges"
                rec["Charges"] = ""
                continue

            # Parse key:value
            if ":" in line and current_section != "charges":
                key, val = line.split(":", 1)
                rec[key.strip()] = val.strip()
            elif current_section == "charges":
                if "STATUTE:" in line:
                    rec["Statute"] = line.replace("STATUTE:", "").strip()
                elif "#" in line:
                    rec["Charge #"] = line.strip()
                else:
                    # Append to existing charge description
                    if "Charges" in rec:
                        rec["Charges"] += " " + line.strip()
                    else:
                        rec["Charges"] = line.strip()

        all_records.append(rec)

driver.quit()

# ---- Write CSV ----
if all_records:
    # Dynamic header for all keys
    all_keys = set()
    for r in all_records:
        all_keys.update(r.keys())
    header = sorted(all_keys)

    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=header)
        writer.writeheader()
        writer.writerows(all_records)

print(f"Scraped {len(all_records)} records and saved to {OUTPUT_CSV}")
