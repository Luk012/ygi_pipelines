import pandas as pd

file1_name = 'companies_with_eu_office.csv'
file2_name = 'concatenated_cvs.csv'
output_file_name = 'merged_output_ordered.csv'

try:
    print(f"Loading {file1_name}...")
    df1 = pd.read_csv(file1_name)

    print(f"Loading {file2_name}...")
    df2 = pd.read_csv(file2_name)

    if not df1['company_name'].equals(df2['company_name']):
        merged_df = pd.merge(df1, df2, on='company_name', how='left', suffixes=('_file1', '_file2'))
        merged_df['office_in_EU_file2'] = merged_df['office_in_EU_file2'].fillna(False)
        final_df = pd.DataFrame({
            'company_name': merged_df['company_name'],
            'office_in_EU': merged_df['office_in_EU_file1'] | merged_df['office_in_EU_file2']
        })
    else:
        combined_office_in_eu = df1['office_in_EU'] | df2['office_in_EU']

        final_df = pd.DataFrame({
            'company_name': df1['company_name'],
            'office_in_EU': combined_office_in_eu
        })

    final_df.to_csv(output_file_name, index=False)



except FileNotFoundError as e:
    print(f"file not found.")
except Exception as e:
    print(f"unexpected error occurred: {e}")