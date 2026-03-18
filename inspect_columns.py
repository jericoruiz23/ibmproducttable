import pandas as pd

try:
    file_path = 'SW and SaaS Product Table.XLSX'
    
    sheets_to_inspect = ['SW Product Table', 'SaaS Product Table']
    
    for sheet in sheets_to_inspect:
        print(f"\n--- Inspecting {sheet} ---")
        # Read header to find columns. Skip first few rows if necessary.
        # Read header to find columns. Skip first few rows if necessary.
        df = pd.read_excel(file_path, sheet_name=sheet, header=0, nrows=0) # Read only header
        print(f"Columns in {sheet}:")
        for col in df.columns:
            print(f"- {col}")


except Exception as e:
    print(f"Error reading Excel file: {e}")
