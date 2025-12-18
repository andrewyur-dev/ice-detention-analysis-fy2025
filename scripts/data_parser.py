import pandas as pd
import numpy as np
import re
from pathlib import Path

# ==============================================================================
# 1. TABLE CONFIGURATION
# ==============================================================================

# Sheet 1 ONLY: 'ATD FY25 YTD'
TABLE_DEFINITIONS = {
    'ATD FY25 YTD': [
        {
            'name': 'ATD_Active_Population_Daily_Cost',
            'start_row': 8,
            'header_row': 8,
            'end_row': 15,
            'cols': 'A:C',
            'parser': 'simple'
        },
        {
            'name': 'Court_Appearance_Total_Hearings',
            'start_row': 8,
            'header_row': 8,
            'end_row': 11,
            'cols': 'E:G',
            'parser': 'simple',
            'names': ['Metric', 'Count', 'Percent']
        },
        {
            'name': 'ATD_Population_by_Status_ALIP',
            'start_row': 20,
            'header_row': 20,
            'end_row': 23,
            'cols': 'A:C',
            'parser': 'simple'
        },
        {
            'name': 'Court_Appearance_Final_Hearings',
            'start_row': 20,
            'header_row': 20,
            'end_row': 23,
            'cols': 'E:G',
            'parser': 'simple',
            'names': ['Metric', 'Count', 'Percent']
        },
        {
            'name': 'Active_ATD_Participants_AOR_Technology',
            'start_row': 29,
            'header_row': 29,
            'end_row': 154,
            'cols': 'A:C',
            'parser': 'aor_tech'
        },
    ]
}

# ==============================================================================
# 2. CORE PARSING FUNCTIONS
# ==============================================================================

def clean_column_names(df):
    """Standardize column names to snake_case."""
    cols = []
    for col in df.columns:
        clean_col = str(col).strip().replace('\n', ' ').replace('/', '_').replace(' ', '_')
        clean_col = re.sub(r'[^A-Za-z0-9_]+', '', clean_col)
        clean_col = re.sub(r'_{2,}', '_', clean_col).strip('_').lower()
        cols.append(clean_col)
    df.columns = cols
    return df

def parse_aor_technology_table(df_raw):
    """Parse hierarchical AOR/Technology table using forward-fill."""
    df = df_raw.copy().dropna(how='all')
    df = clean_column_names(df)
    df.columns = ['col_aor_tech', 'col_count', 'col_avg_length'][:len(df.columns)]

    known_techs = {'SmartLINK', 'Ankle Monitor', 'Wristworn', 'VoiceID', 'Dual Tech', 'No Tech'}
    df['aor'] = np.nan
    df['technology'] = np.nan

    for idx, row in df.iterrows():
        val = str(row['col_aor_tech']).strip()
        if val in known_techs:
            df.loc[idx, 'technology'] = val
        elif val.lower() in ['nan', 'none', 'total', 'grand total']:
            continue
        elif len(val) > 0:
            df.loc[idx, 'aor'] = val

    df['aor'] = df['aor'].ffill()
    df_clean = df[df['aor'].notna() & (df['technology'].notna() | df['col_count'].notna())].copy()
    df_clean['technology'] = df_clean['technology'].fillna('AOR Total')
    df_clean['count'] = pd.to_numeric(df_clean['col_count'], errors='coerce')
    df_clean['average_length_in_program'] = pd.to_numeric(df_clean['col_avg_length'], errors='coerce')

    return df_clean[['aor', 'technology', 'count', 'average_length_in_program']]

# ==============================================================================
# 3. TABLE EXTRACTION FUNCTION
# ==============================================================================

def extract_tables_from_excel(file_path, output_dir):
    """Extract, clean, and export tables from Excel."""
    print(f"Starting extraction for file: {file_path}")
    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True)

    for sheet_name, tables in TABLE_DEFINITIONS.items():
        print(f"\nProcessing Sheet: {sheet_name}")
        for table_def in tables:
            name = table_def['name']
            start_row = table_def['start_row']
            header_row = table_def.get('header_row', start_row)
            end_row = table_def['end_row']
            cols = table_def['cols']
            parser = table_def.get('parser', 'simple')
            explicit_names = table_def.get('names', None)

            print(f"  -> Extracting table: {name} ({cols})...")

            try:
                skip_rows = start_row - 1
                nrows = end_row - start_row + 1

                if explicit_names:
                    df_raw = pd.read_excel(
                        file_path,
                        sheet_name=sheet_name,
                        header=None,
                        skiprows=skip_rows + 1,
                        nrows=nrows,
                        usecols=cols
                    )
                    df_raw.columns = explicit_names

                    df_raw['Count'] = pd.to_numeric(df_raw['Count'], errors='coerce')
                    if 'Percent' in df_raw.columns:
                        df_raw['Percent'] = pd.to_numeric(df_raw['Percent'], errors='coerce')

                    df_cleaned = df_raw.copy()

                else:
                    df_raw = pd.read_excel(
                        file_path,
                        sheet_name=sheet_name,
                        header=header_row - start_row,
                        skiprows=skip_rows,
                        nrows=nrows,
                        usecols=cols
                    )
                    df_cleaned = clean_column_names(df_raw.copy())

                    if parser == 'aor_tech':
                        df_cleaned = parse_aor_technology_table(df_cleaned)
                    else:
                        for col in df_cleaned.columns:
                            if not any(k in col for k in ['name', 'aor', 'technology', 'status']):
                                df_cleaned[col] = pd.to_numeric(df_cleaned[col], errors='coerce')

                safe_name = re.sub(r'[^A-Za-z0-9_]+', '', name)
                csv_filename = output_path / f"{safe_name}.csv"
                df_cleaned.to_csv(csv_filename, index=False)

                print(f"     ✅ Exported {len(df_cleaned)} rows to: {csv_filename}")

            except Exception as e:
                print(f"     ❌ FAILED to process table '{name}': {e}")

    print("\nExtraction complete!")

# ==============================================================================
# 4. EXECUTION
# ==============================================================================

if __name__ == "__main__":
    script_dir = Path(__file__).resolve().parent
    EXCEL_FILE_PATH = script_dir / "../data/FY25_detentionStats09252025_2025-11-12.xlsx"
    OUTPUT_DIRECTORY = script_dir / "../output"

    if not EXCEL_FILE_PATH.exists():
        print(f"ERROR: Input file not found at '{EXCEL_FILE_PATH}'")
    else:
        extract_tables_from_excel(str(EXCEL_FILE_PATH), str(OUTPUT_DIRECTORY))
