import pandas as pd
import re
import os

# === SETUP ===
file_path = os.path.expanduser("~/Desktop/ICE_Analysis/output/ATD_FY25_YTD_2025-11-12.csv")
clean_path = os.path.join(os.path.dirname(file_path), "ATD_FY25_YTD_CLEAN.csv")

# === READ FILE ===
df = pd.read_csv(file_path, header=None)

# Drop completely empty rows
df.dropna(how='all', inplace=True)

# Find where the "Active ATD Participants..." table starts
start_idx = df[df[0].astype(str).str.contains("Active ATD Participants", case=False, na=False)].index
if len(start_idx) == 0:
    raise ValueError("Couldn't find the AOR/Technology section in the file")
start_idx = start_idx[0] + 1  # start just after that line

# Extract the main AOR/Technology table
aor_df = df.iloc[start_idx:].copy().reset_index(drop=True)
aor_df.columns = ["AOR/Technology", "Count", "Average Length in Program"]

# Clean weird headers or notes
aor_df = aor_df[aor_df["AOR/Technology"].notna()]
aor_df = aor_df[~aor_df["AOR/Technology"].astype(str).str.contains("Total|Data from", case=False)]

# === Fill down AOR names ===
aors = []
current_aor = None

for val in aor_df["AOR/Technology"]:
    # Detect new AOR names (usually not one of the known tech terms)
    if not re.search(r"SmartLINK|Ankle|Wrist|Voice|Dual|No Tech|Total", str(val), re.IGNORECASE):
        current_aor = val.strip()
        aors.append(current_aor)
    else:
        aors.append(current_aor)

aor_df["AOR"] = aors

# Keep only rows with tech types (not headers)
tech_mask = aor_df["AOR/Technology"].str.contains("SmartLINK|Ankle|Wrist|Voice|Dual|No Tech", case=False, na=False)
clean_df = aor_df[tech_mask].copy()

# Clean up whitespace and convert numbers
clean_df["AOR"] = clean_df["AOR"].str.strip()
clean_df["AOR/Technology"] = clean_df["AOR/Technology"].str.strip()
clean_df["Count"] = pd.to_numeric(clean_df["Count"], errors='coerce')
clean_df["Average Length in Program"] = pd.to_numeric(clean_df["Average Length in Program"], errors='coerce')

# === SAVE CLEANED CSV ===
clean_df.to_csv(clean_path, index=False)
print(f"✅ Cleaned file saved to:\n{clean_path}")
print(clean_df.head(10))
