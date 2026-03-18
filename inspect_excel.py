
import pandas as pd


import pandas as pd

try:
    file_path = 'SW and SaaS Product Table.XLSX'
    # Read first 100 rows
    df = pd.read_excel(file_path, header=None, nrows=100)
    
    found_header = False
    for i, row in df.iterrows():
        # Heuristic: Header row usually has many non-null strings
        non_null_count = row.count()
        if non_null_count > 3: # Assuming more than 3 columns
            print(f"Potential header at row {i}:")
            print(row.values)
            found_header = True
            break
            
    if not found_header:
        print("Could not find a clear header in the first 100 rows.")
        print("First 5 rows raw:")
        print(df.head())

except Exception as e:
    print(f"Error reading Excel file: {e}")

