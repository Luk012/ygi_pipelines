import os
import csv
import json
import time
import requests
import sys


API_KEY = ""
API_URL = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-lite:generateContent?key={API_KEY}"
COMPARISON_RUNS = 5


def make_gemini_request(prompt, retries=3, delay=5):
    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    for i in range(retries):
        try:
            response = requests.post(API_URL, json=payload, headers={'Content-Type': 'application/json'})
            response.raise_for_status()
            response_json = response.json()
            candidate = response_json.get('candidates', [{}])[0]
            content = candidate.get('content', {})
            parts = content.get('parts', [{}])[0]
            result_text = parts.get('text', '')
            if result_text.strip().startswith("```json"):
                result_text = result_text.strip()[7:-3].strip()
            return result_text
        except (requests.exceptions.RequestException, KeyError, IndexError) as e:
            time.sleep(delay)
            delay *= 2
    return None

def get_csv_headers(filepath):
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            return next(reader, [])
    except Exception as e:
        print(f"Could not read headers from {filepath}: {e}")
        return []

def get_all_csv_headers(main_folder):
    headers = set()
    for job_folder in os.listdir(main_folder):
        job_path = os.path.join(main_folder, job_folder)
        if os.path.isdir(job_path):
            for filename in ["extracted_data.csv", "golden_data.csv"]:
                filepath = os.path.join(job_path, filename)
                if os.path.exists(filepath):
                    headers.update(get_csv_headers(filepath))
    return list(headers)

def initialize_summary_from_headers(headers):
    prompt = (
        "Here is a list of CSV headers collected from multiple files: \n"
        f"{', '.join(headers)}\n\n"
        "Please consolidate this into a single, unique, alphabetized list of every field name. "
        "Return the result as a simple JSON array of strings. Example format: [\"field1\", \"field2\"]"
    )
    response_text = make_gemini_request(prompt)
    if not response_text:
        print("Could not initialize summary")
        return None
    try:
        master_field_list = json.loads(response_text)
        accuracy_summary = {field: {'matches': 0.0, 'total': 0} for field in sorted(master_field_list)}
        return accuracy_summary
    except json.JSONDecodeError:
        print(f"did not return valid JSON for the master field list. Received:\n{response_text}")
        return None

def compare_job_files(extracted_content, golden_content, golden_headers, extracted_headers):
    fields_to_check = set(golden_headers)
    
    prompt = (
        "You are a meticulous data comparison assistant. I will provide content from two CSV files: "
        "'extracted_data.csv' and 'golden_data.csv'.\n\n"
        "Your task is to perform a SEMANTIC comparison for each field present in the golden_data file. "
        "A match is `true` if the values reflect the same meaning, even if the phrasing is different "
        "(e.g., '1 year' is the same as '12 months').\n\n"
        "RULES:\n"
        "1. Comparison is case-insensitive and should ignore leading/trailing whitespace.\n"
        "2. If a field exists in the golden data but is MISSING from the extracted data, it is a mismatch (`false`).\n"
        "3. Only evaluate fields that are present in the golden data.\n\n"
        "Return a JSON object where each key is a field from the golden data and the value is a boolean (`true` for a semantic match, `false` otherwise).\n\n"
        f"--- Fields to evaluate: {list(fields_to_check)} ---\n\n"
        "--- Extracted Data ---\n"
        f"{extracted_content}\n\n"
        "--- Golden Data ---\n"
        f"{golden_content}\n\n"
        "Provide only the JSON object in your response."
    )
    
    response_text = make_gemini_request(prompt)
    if not response_text:
        return None
    try:
        return json.loads(response_text)
    except json.JSONDecodeError:
        print(f"Fid not return valid JSON for comparison. Received:\n{response_text}")
        return None

def main(main_folder):
    if not os.path.isdir(main_folder):
        print(f"provided path '{main_folder}' is not a valid directory.")
        return

    all_headers = get_all_csv_headers(main_folder)
    if not all_headers:
        print("No CSV files found")
        return
        
    accuracy_summary = initialize_summary_from_headers(all_headers)
    if not accuracy_summary:
        return

    job_folders = [d for d in os.listdir(main_folder) if os.path.isdir(os.path.join(main_folder, d))]

    for i, job_folder in enumerate(job_folders):
        print(f"\nProcessing Job {i+1}/{len(job_folders)}: {job_folder}")
        job_path = os.path.join(main_folder, job_folder)
        extracted_path = os.path.join(job_path, "extracted_data.csv")
        golden_path = os.path.join(job_path, "golden_data.csv")

        if not (os.path.exists(extracted_path) and os.path.exists(golden_path)):
            print(f"skipping {job_folder}: missing one or both CSV files.")
            continue
        
        golden_headers = get_csv_headers(golden_path)
        extracted_headers = get_csv_headers(extracted_path)
        for field in golden_headers:
            if field in accuracy_summary:
                accuracy_summary[field]['total'] += 1
        
        with open(extracted_path, 'r', encoding='utf-8') as f: extracted_content = f.read()
        with open(golden_path, 'r', encoding='utf-8') as f: golden_content = f.read()

        run_matches = {field: 0 for field in golden_headers}
        for run in range(COMPARISON_RUNS):
            print(f"  - pass {run + 1}/{COMPARISON_RUNS}")
            comparison_result = compare_job_files(extracted_content, golden_content, golden_headers, extracted_headers)
            if comparison_result:
                for field, matched in comparison_result.items():
                    if field in run_matches and matched:
                        run_matches[field] += 1
            else:
                print("    - api error on this pass")
        
        for field, num_matches in run_matches.items():
            if field in accuracy_summary:
                accuracy_summary[field]['matches'] += (num_matches / COMPARISON_RUNS)
        
        print(f"successfully processed results for {job_folder}")

    output_filename = "summary_accuracy_report.csv"
    try:
        with open(output_filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["field_name", "accuracy"])
            for field, data in sorted(accuracy_summary.items()):
                accuracy_str = f"{data['matches']:.2f}/{data['total']}"
                writer.writerow([field, accuracy_str])
    except Exception as e:
        print(f"failed to write the final report: {e}")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("python summery_generator.py")
    else:
        main_jobs_folder = sys.argv[1]
        main(main_jobs_folder)
