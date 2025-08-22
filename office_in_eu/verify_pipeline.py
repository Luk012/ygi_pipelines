import google.generativeai as genai
import pandas as pd
import os
import time
import concurrent.futures
import threading

API_KEY = "AIzaSyDPMciEPIuGFyXN4p7k74sG15vjhDu4ydk"

INPUT_FOLDER = "splited_data_unlabaled"
OUTPUT_FOLDER = "splited_data_labaled"

MAX_CONCURRENT_FILES = 100 #aici s ar putea sa iti crape ca ai limita de 4kkk tokenuri/min

try:
    genai.configure(api_key=API_KEY)
    model = genai.GenerativeModel('gemini-2.5-flash-lite')
except Exception as e:
    print(f"Error configuring Gemini API: {e}")
    print("Please ensure your API_KEY is valid.")
    exit()

os.makedirs(OUTPUT_FOLDER, exist_ok=True)


def verify_and_correct_csv(file_path, output_path):
    thread_id = threading.get_ident()
    print(f"\n[Thread {thread_id}] Starting to process file: {os.path.basename(file_path)}")
    
    try:
        df = pd.read_csv(file_path)
        
        company_col = 'company_name'
        office_col = 'office_in_EU'

        if company_col not in df.columns:
            raise ValueError(f"CSV must contain a '{company_col}' column.")
        
        if office_col not in df.columns:
            df[office_col] = False

        corrected_df = df.copy()

        for index, row in corrected_df.iterrows():
            company_name = row[company_col]
            
            if not company_name or pd.isna(company_name):
                print(f"  [Thread {thread_id}] -> Skipping empty company name.")
                corrected_df.at[index, office_col] = False
                continue

            prompt = (
                f"Does the company '{company_name}' have a physical office in Europe or the UK? "
                "Your answer must be only the word 'True' or 'False'. "
                "If you are not absolutely certain, answer 'False'."
            )

            try:
                print(f"  [Thread {thread_id}] Verifying: {company_name}")
                response = model.generate_content(prompt)
                api_result_text = response.text.strip().title()
                
                new_value = api_result_text == 'True'
                corrected_df.at[index, office_col] = new_value
                print(f"    -> Result for {company_name}: {new_value}")
                

            except Exception as e:
                print(f"  [Thread {thread_id}] -> An API error occurred for '{company_name}': {e}")
                corrected_df.at[index, office_col] = False 

        corrected_df.to_csv(output_path, index=False)
        print(f"[Thread {thread_id}] Successfully saved corrected file: {os.path.basename(output_path)}")
        return output_path

    except Exception as e:
        print(f"[Thread {thread_id}] An error occurred while processing {os.path.basename(file_path)}: {e}")
        raise


if __name__ == "__main__":
    start_time = time.time()

    try:
        all_files = [
            f for f in os.listdir(INPUT_FOLDER)
            if f.endswith('.csv') and int(os.path.splitext(f)[0]) >= 0 # aici mi a crapat la un moment dat si am zis sa imi ruleze dupa un anumit punct
        ]
        all_files.sort(key=lambda f: int(os.path.splitext(f)[0]))
    except Exception as e:
        print(f"Error reading, filtering, or sorting files from input folder: {e}")
        all_files = []

    if not all_files:
        print(f"No CSV files found in the '{INPUT_FOLDER}'")
    else:
        with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_CONCURRENT_FILES) as executor:
            future_to_file = {
                executor.submit(verify_and_correct_csv, os.path.join(INPUT_FOLDER, f), os.path.join(OUTPUT_FOLDER, f)): f
                for f in all_files
            }

            for future in concurrent.futures.as_completed(future_to_file):
                file_name = future_to_file[future]
                try:
                    result_path = future.result()
                    print(f"COMPLETED: {file_name} was processed successfully.")
                except Exception as exc:
                    print(f"ERROR: {file_name} generated an exception: {exc}")

    end_time = time.time()
    print(f"\nScript finished in {end_time - start_time:.2f} seconds.")
