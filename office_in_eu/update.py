import csv
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure

uri = ""
DATABASE_NAME = "company_list"
COLLECTION_NAME = "company_list"
FILENAME = 'companies_with_office_in_europe.csv'

client = None
try:
    client = MongoClient(uri)
    db = client[DATABASE_NAME]
    collection = db[COLLECTION_NAME]

    updated_count = 0
    not_found_count = 0
    processed_count = 0

    with open(FILENAME, 'r', newline='', encoding='utf-8') as csvfile:
        reader = csv.DictReader(csvfile)
        
        for row in reader:
            processed_count += 1
            company_name = row['company_name']
            has_eu_office = row['office_in_EU'].lower() == 'true'
            
            result = collection.update_one(
                {'company_name': company_name},
                {'$set': {'office_in_EU': has_eu_office}}
            )
            
            if result.matched_count > 0 and result.modified_count > 0:
                updated_count += 1
            elif result.matched_count == 0:
                not_found_count += 1
                print(f"company '{company_name}' from CSV not found in database")
            
    print(f"companies processed from CSV: {processed_count}")
    print(f"companies successfully updated: {updated_count}")
    print(f"companies not found in database: {not_found_count}")

except ConnectionFailure as e:
    print(f"connection Error: {e}")
except Exception as e:
    print(f"error occurred: {e}")

finally:
    if client:
        client.close()