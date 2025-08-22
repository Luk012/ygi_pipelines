import pandas as pd
import os
import math

def split_csv(input_file, output_folder, rows_per_file):
    if not os.path.exists(input_file):
        print(f"file '{input_file}' was not found")
        return

    os.makedirs(output_folder, exist_ok=True)

    try:
        chunk_number = 1
        for chunk in pd.read_csv(input_file, chunksize=rows_per_file):

            output_file = os.path.join(output_folder, f"{chunk_number}.csv")
            
            chunk.to_csv(output_file, index=False)
            
            chunk_number += 1
            

    except Exception as e:
        print(f"error occurred during the process: {e}")

if __name__ == "__main__":
    input_file_path = "companies_with_eu_office.csv" 
    output_folder_path = "splited_data_unlabaled"
    
    rows_per_split = 10

    split_csv(input_file_path, output_folder_path, rows_per_split)
