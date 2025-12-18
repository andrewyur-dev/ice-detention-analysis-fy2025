import os
import re
import requests
import pandas as pd
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from datetime import datetime

# === SETUP ===
base_dir = os.path.expanduser("~/Desktop/ICE_Analysis")
data_dir = os.path.join(base_dir, "data")
output_dir = os.path.join(base_dir, "output")
os.makedirs(data_dir, exist_ok=True)
os.makedirs(output_dir, exist_ok=True)

page_url = "https://www.ice.gov/detain/detention-management"

# === SCRAPE ICE SITE FOR LATEST XLSX ===
print("Fetching ICE detention management page...")
resp = requests.get(page_url)
resp.raise_for_status()
soup = BeautifulSoup(resp.text, "html.parser")

link = None
for a in soup.find_all("a", href=True):
    if re.search(r"\.xlsx$", a["href"]):
        link = urljoin(page_url, a["href"])
        break

if not link:
    raise Exception("Could not find a .xlsx link on ICE page")

# Add timestamp to filename
timestamp = datetime.now().strftime("%Y-%m-%d")
filename = os.path.basename(link)
name, ext = os.path.splitext(filename)
timestamped_filename = f"{name}_{timestamp}{ext}"
local_path = os.path.join(data_dir, timestamped_filename)

print(f"Downloading: {link}")
with requests.get(link, stream=True) as r:
    r.raise_for_status()
    with open(local_path, "wb") as f:
        for chunk in r.iter_content(chunk_size=8192):
            f.write(chunk)

print(f"Saved Excel file → {local_path}")

# === EXTRACT ALL SHEETS ===
print("\nExtracting sheets to timestamped CSVs...")

xls = pd.ExcelFile(local_path)
print("Sheets found:")
for sheet_name in xls.sheet_names:
    print(" -", sheet_name)

for sheet_name in xls.sheet_names:
    if sheet_name.strip().lower() == "header":
        continue  # skip the header sheet

    try:
        df = pd.read_excel(xls, sheet_name=sheet_name, header=None)
        print(f"\nSheet: {sheet_name}")

        # Special handling for ICLOS and Detainees sheet
        if "ICLOS" in sheet_name and "Detainee" in sheet_name:
            print("Special handling for ICLOS and Detainees sheet...")

            # find section headers
            section_starts = df[df[0].astype(str).str.contains(
                "Adult Facility|FSC Facility|Single Adults|Family Units|Total",
                case=False, na=False
            )].index.tolist()
            section_starts.append(len(df))  # sentinel for last section

            combined_sections = []

            for i in range(len(section_starts) - 1):
                start = section_starts[i]
                end = section_starts[i + 1]
                section_title = str(df.iloc[start, 0]).strip()

                chunk = df.iloc[start+1:end].dropna(how="all").reset_index(drop=True)
                chunk.insert(0, "Category", section_title)  # add category column

                combined_sections.append(chunk)

            clean_df = pd.concat(combined_sections, ignore_index=True)

            csv_name = f"ICLOS_and_Detainees_Clean_{timestamp}.csv"
            csv_path = os.path.join(output_dir, csv_name)
            clean_df.to_csv(csv_path, index=False)
            print(f"Saved merged clean sheet → {csv_path}")

        else:
            # regular sheet, just save it
            safe_name = re.sub(r"[^\w\-]+", "_", sheet_name)
            csv_name = f"{safe_name}_{timestamp}.csv"
            csv_path = os.path.join(output_dir, csv_name)
            df.to_csv(csv_path, index=False)
            print(f"Saved → {csv_path}")

    except Exception as e:
        print(f"Error reading {sheet_name}: {e}")

print("\n✅ Pipeline complete — timestamped data saved in /output.")
