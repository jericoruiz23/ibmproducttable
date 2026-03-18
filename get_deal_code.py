
import pandas as pd

try:
    file_path = 'SW and SaaS Product Table.XLSX'
    
    # Check SW Sheet
    df = pd.read_excel(file_path, sheet_name='SW Product Table')
    if 'Deal Registration Code' in df.columns:
        # Get a non-null value
        codes = df['Deal Registration Code'].dropna().unique()
        if len(codes) > 0:
            print(f"Sample Deal Code from SW: {codes[0]}")
    
    # Check SaaS Sheet
    df_saas = pd.read_excel(file_path, sheet_name='SaaS Product Table')
    if 'Deal Registration Code' in df_saas.columns:
        codes = df_saas['Deal Registration Code'].dropna().unique()
        if len(codes) > 0:
            print(f"Sample Deal Code from SaaS: {codes[0]}")

except Exception as e:
    print(f"Error: {e}")
