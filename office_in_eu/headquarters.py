import csv
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure

uri = ""
DATABASE_NAME = "company_list"
COLLECTION_NAME = "company_list"
FILENAME = 'companies_with_eu_office.csv'

client = None
try:
    client = MongoClient(uri)
    db = client[DATABASE_NAME]
    collection = db[COLLECTION_NAME]

    query_filter = {}
    projection = {"company_name": 1, "office_in_EU": 1, "_id": 0}
    cursor = collection.find(query_filter, projection)

    with open(FILENAME, 'w', newline='', encoding='utf-8') as csvfile:

        writer = csv.writer(csvfile)
        writer.writerow(['company_name', 'office_in_EU'])

     
        document_count = 0
        for doc in cursor:
            
            company_name = doc.get('company_name', 'N/A')
            has_eu_office = doc.get('office_in_EU', False) 
            
            writer.writerow([company_name, has_eu_office])
            document_count += 1
            

except ConnectionFailure as e:
    print(f"connection Error: {e}")
except Exception as e:
    print(f"error occurred: {e}")

finally:
    if client:
        client.close()