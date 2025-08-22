import pandas as pd
import os

folder_path = 'splited_data_labaled' 

output_file = 'concatenated_cvs.csv'

all_files = os.listdir(folder_path)

csv_files = sorted(
    [f for f in all_files if f.endswith('.csv')], 
    key=lambda x: int(os.path.splitext(x)[0])
)

df_list = []

for file in csv_files:
    file_path = os.path.join(folder_path, file)
    try:
        df = pd.read_csv(file_path)
        df_list.append(df)
        print(f"Successfully read {file}")
    except Exception as e:
        print(f"could not read {file}. Error: {e}")

if df_list:
    concatenated_df = pd.concat(df_list, ignore_index=True)
    concatenated_df.to_csv(output_file, index=False)

    print(f"\n CSVs have been combined into '{output_file}'")
else:
    print("\n no CSV files were found or read")