
import pandas as pd

try:
    file_path = 'SW and SaaS Product Table.XLSX'
    xls = pd.ExcelFile(file_path)
    print("Sheet names:", xls.sheet_names)
    
    # Try to find a sheet matching 'SW' or 'SaaS'
    target_sheet = None
    for sheet in xls.sheet_names:
        if 'SW' in sheet and 'SaaS' in sheet:
            target_sheet = sheet
            break
    
    if target_sheet:
        print(f"\nInspecting sheet: {target_sheet}")
        # Read header to find columns
        df = pd.read_excel(file_path, sheet_name=target_sheet, nrows=5)
        print("Columns:", df.columns.tolist())
        print("First 5 rows:")
        print(df.head())
    else:
        print("\nCould not find a sheet named 'SW and SaaS'. Please check the sheet names above.")

except Exception as e:
    print(f"Error reading Excel file: {e}")
