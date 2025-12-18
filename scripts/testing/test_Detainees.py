import pandas as pd
import numpy as np
import re
from pathlib import Path

# ==============================================================================
# 1. TABLE CONFIGURATION (ALL THREE SECTIONS)
# ==============================================================================

TABLE_DEFINITIONS = {
    'Detention FY25': [
        {
            'name': 'Ice_Currently_Detained_By_Processing_Disposition_And_Facility_Type',
            'start_row': 9,
            'header_row': 9,
            'end_row': 14,
            'cols': 'A:D',
            'parser': 'simple'
        },
        {
            'name': 'Avg_Time_From_USCIS_Fear_Decision_Service_Date_to_ICE_Release_Days',
            'start_row': 9,
            'header_row': 9,
            'end_row': 10,
            'cols': 'G:K',
            'parser': 'simple'
        },
        {
            'name': 'ICE_Currently_Detained_by_Criminality_and_Arresting_Agency',
            'start_row': 19,
            'header_row': 19,
            'end_row': 23,
            'cols': 'A:F',
            'parser': 'simple'
        },
        {
            'name': 'ICE_Inital_Book-Ins_by_Arresting_Agency_and_Month',
            'start_row': 19,
            'header_row': 19,
            'end_row': 22,
            'cols': 'I:V',
            'parser': 'simple'
        },
        {
            'name': 'ICE_Inital_Book-Ins_by_Facility_Type_and_Criminality',
            'start_row': 28,
            'header_row': 28,
            'end_row': 31,
            'cols': 'A:E',
            'parser': 'simple'
        },
        {
            'name': 'ICE_Final_Book_Outs_by_Facility_Type',
            'start_row': 28,
            'header_row': 28,
            'end_row': 31,
            'cols': 'H:J',
            'parser': 'simple'
        },
        {
            'name': 'ICE_Removals',
            'start_row': 28,
            'header_row': 28,
            'end_row': 31,
            'cols': 'N:P',
            'parser': 'simple'
        },
        {
            'name': 'ICE_Final_Book_Outs_by_Release_Reason_Month_Criminality',
            'start_row': 37,
            'header_row': 37,
            'end_row': 86,
            'cols': 'A:O',
            'parser': 'simple'
        },
        {
            'name': 'ICE_Avg_Daily_Population_by_Arresting_Agency_Month_Criminality',
            'start_row': 91,
            'header_row': 91,
            'end_row': 103,
            'cols': 'A:N',
            'parser': 'avg_daily'
        }
    ],

    ' ICLOS and Detainees': [
        {
            'name': 'Avg_Custody_Len_of_Stay',
            'start_row': 7,
            'header_row': 4,
            'end_row': 11,
            'cols': 'A:BO',
            'parser': 'duration_unpivot'
        },
        {
            'name': 'Detainee_Statistics_Detention_Duration_Total',
            'start_row': 43,
            'header_row': 16,
            'end_row': 48,
            'cols': 'A:BO',
            'parser': 'duration_unpivot'
        }
    ]
}

# ==============================================================================
# 2. CLEANING UTILITIES
# ==============================================================================

def clean_column_names(df):
    cols = []
    for col in df.columns:
        clean = str(col).strip()
        clean = clean.replace("\n", " ").replace("/", "_").replace(" ", "_")
        clean = re.sub(r"[^A-Za-z0-9_]+", "", clean)
        clean = re.sub(r"_+", "_", clean).strip("_").lower()
        cols.append(clean)
    df.columns = cols
    return df

# ==============================================================================
# 3. SPECIAL PARSER: avg_daily
# ==============================================================================

def transform_avg_daily(df):
    df = df.copy()
    df.columns = ["agency"] + list(df.columns[1:])
    groups = []
    current_group = None

    for _, row in df.iterrows():
        agency = row["agency"].strip()
        if "average" in agency.lower():
            current_group = agency
        row_dict = row.to_dict()
        row_dict["group"] = current_group
        groups.append(row_dict)

    return pd.DataFrame(groups)

# ==============================================================================
# 4. SPECIAL PARSER: duration_unpivot (3-row header merge)
# ==============================================================================

def parse_duration_unpivot(file_path, sheet_name, header_row, start_row, end_row, cols):

    # read 3 header rows
    hdr = pd.read_excel(
        file_path,
        sheet_name=sheet_name,
        skiprows=header_row - 1,
        nrows=3,
        usecols=cols,
        header=None,
        dtype=str
    ).fillna("").astype(str)

    new_cols = []
    last_year = None
    last_month = None

    for j in range(hdr.shape[1]):
        yr = hdr.iloc[0, j].strip()
        mo = hdr.iloc[1, j].strip()
        pe = hdr.iloc[2, j].strip()

        # forward-fill year
        if yr:
            last_year = yr
        yr = last_year or ""

        # forward-fill month
        if mo:
            last_month = mo
        mo = last_month or ""

        merged = f"{yr}{mo}_{pe}".strip("_")
        new_cols.append(merged)

    # read table body
    df_body = pd.read_excel(
        file_path,
        sheet_name=sheet_name,
        skiprows=header_row - 1 + 3,
        nrows=end_row - start_row + 1,
        usecols=cols,
        header=None,
        dtype=str
    )

    df_body.columns = new_cols
    return clean_column_names(df_body)

# ==============================================================================
# 5. TABLE EXTRACTION + CLEANING
# ==============================================================================

def extract_tables_from_excel(file_path, output_dir):

    print(f"Starting extraction for file: {file_path}")
    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True)

    for sheet_name, tables in TABLE_DEFINITIONS.items():
        print(f"\nProcessing Sheet: {sheet_name}")

        for table in tables:
            name = table['name']
            start_row = table['start_row']
            header_row = table['header_row']
            end_row = table['end_row']
            cols = table['cols']
            parser = table.get('parser', 'simple')

            print(f"  -> Extracting table: {name} ({cols})...")

            try:
                # special parser
                if parser == "duration_unpivot":
                    df_cleaned = parse_duration_unpivot(
                        file_path, sheet_name, header_row, start_row, end_row, cols
                    )

                else:
                    skip_rows = start_row - 1
                    nrows = end_row - start_row + 1

                    df_raw = pd.read_excel(
                        file_path,
                        sheet_name=sheet_name,
                        header=header_row - start_row,
                        skiprows=skip_rows,
                        nrows=nrows,
                        usecols=cols,
                        dtype=str
                    )
                    df_cleaned = clean_column_names(df_raw.copy())

                    # fix FY values
                    first = df_cleaned.columns[0]
                    df_cleaned[first] = (
                        df_cleaned[first]
                        .astype(str)
                        .str.replace("\xa0", " ", regex=False)
                        .str.strip()
                        .replace({"": np.nan, "nan": np.nan})
                    ).ffill()

                    if df_cleaned.shape[1] > 1:
                        second = df_cleaned.columns[1]
                        df_cleaned[second] = (
                            df_cleaned[second]
                            .replace({"nan": "-", np.nan: "-"})
                            .fillna("-")
                        )

                    if parser == "avg_daily":
                        df_cleaned = transform_avg_daily(df_cleaned)

                # output
                safe = re.sub(r"[^A-Za-z0-9_]+", "", name)
                out_path = output_path / f"{safe}.csv"
                df_cleaned.to_csv(out_path, index=False)

                print(f"     ✅ Exported {len(df_cleaned)} rows → {out_path}")

            except Exception as e:
                print(f"     ❌ FAILED table '{name}': {e}")

    print("\nExtraction complete!")

# ==============================================================================
# 6. EXECUTION
# ==============================================================================

if __name__ == "__main__":
    script_dir = Path(__file__).resolve().parent
    EXCEL_FILE_PATH = script_dir / "../data/FY25_detentionStats09252025_2025-11-12.xlsx"
    OUTPUT_DIRECTORY = script_dir / "../output"

    if not EXCEL_FILE_PATH.exists():
        print(f"ERROR: Input file not found at '{EXCEL_FILE_PATH}'")
    else:
        extract_tables_from_excel(str(EXCEL_FILE_PATH), str(OUTPUT_DIRECTORY))
