import pandas as pd
import os

# --- Paths ---
base_dir = os.path.expanduser("~/Desktop/ICE_Analysis")
data_path = os.path.join(base_dir, "data", "FY25_detentionStats09252025.xlsx")
output_dir = os.path.join(base_dir, "output")

# Make sure output folder exists
os.makedirs(output_dir, exist_ok=True)

# --- Load all sheets ---
excel_file = pd.ExcelFile(data_path)

print("Sheets found:")
for sheet in excel_file.sheet_names:
    print(f" - {sheet}")

# --- Loop through sheets and export each to CSV ---
for sheet_name in excel_file.sheet_names:
    df = pd.read_excel(data_path, sheet_name=sheet_name, header=None)
    
    # preview first few rows to understand structure
    print(f"\nSheet: {sheet_name}")
    print(df.head(5))

    # Save full sheet as CSV for now
    output_path = os.path.join(output_dir, f"{sheet_name}.csv")
    df.to_csv(output_path, index=False, header=False)
    print(f"Saved → {output_path}")
