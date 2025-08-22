import os
import asyncio
from pathlib import Path
from typing import Dict, Any, Iterable
import csv
from urllib.parse import urlparse
from pymongo import MongoClient
from dotenv import load_dotenv
from services.internship_extractor import InternshipExtractor
from data.langextract_examples import get_cleaned_text_from_db

load_dotenv()


print(f"Current working directory: {os.getcwd()}")

def _safe_name_from_url(url: str, max_len: int = 120) -> str:
    p = urlparse(url)
    base = f"{p.netloc}{p.path}".strip("/")
    if not base:
        base = p.netloc or "unknown"
    safe = "".join(ch if ch.isalnum() or ch in ("-", "_", ".") else "_" for ch in base)
    while "__" in safe:
        safe = safe.replace("__", "_")
    return safe[:max_len] or "url"

def _write_csv(path: Path, rows: Iterable[Dict[str, Any]]) -> None:
    rows = list(rows)
    if not rows:
        path.write_text("")
        return
    fieldnames = sorted({k for row in rows for k in row.keys()})
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)

async def export_extractions_to_csv(
    *, mongo_url: str, output_dir: str, db_name: str = "golden_database", coll_name: str = "golden_database"
) -> Dict[str, Any]:
    """
    Run extractor on all URLs. For each URL, create a dedicated folder
    containing the new extraction and the original "golden" data for comparison.
    A summary.csv file is created in the root output directory.
    """
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    extractor = InternshipExtractor()
    client = MongoClient(mongo_url)
    processed = 0
    succeeded = 0
    failed = 0
    summary_rows = []

    try:
        coll = client[db_name][coll_name]
        for doc in coll.find({}):
            url = doc.get("url")
            if not url:
                continue

            processed += 1

            safe_dirname = _safe_name_from_url(url)
            url_comparison_dir = out_dir / safe_dirname
            url_comparison_dir.mkdir(exist_ok=True)

            try:
                golden_data = doc.copy()
                if '_id' in golden_data:
                    del golden_data['_id']
                if 'cleaned_text' in golden_data:
                    del golden_data['cleaned_text']
                _write_csv(url_comparison_dir / "golden_data.csv", [golden_data])

                text = get_cleaned_text_from_db(url=url, mongo_client=client)
                result = await extractor.extract_internship_information_with_retry(url, text, max_retries=3)

                if 'whole_repr_embedding' in result:
                    del result['whole_repr_embedding']
                if 'requirements_repr_embeddings' in result:
                    del result['requirements_repr_embeddings']

                _write_csv(url_comparison_dir / "extracted_data.csv", [result])

                if "error_type" in result:
                    failed += 1
                    summary_rows.append({
                        "url": url,
                        "output_path": str(url_comparison_dir), 
                        "status": "error",
                        "error_type": result.get("error_type", ""),
                        "error_message": result.get("error_message", ""),
                    })
                else:
                    succeeded += 1
                    summary_rows.append({
                        "url": url,
                        "output_path": str(url_comparison_dir), 
                        "status": "ok",
                        "error_type": "",
                        "error_message": "",
                    })
            except Exception as e:
                failed += 1
                error_path = url_comparison_dir / "pipeline_error.csv"
                _write_csv(error_path, [{"url": url, "error_type": "pipeline_error", "error_message": str(e)}])
                summary_rows.append({
                    "url": url,
                    "output_path": str(url_comparison_dir), 
                    "status": "exception",
                    "error_type": "pipeline_error",
                    "error_message": str(e),
                })
        
        _write_csv(out_dir / "summary.csv", summary_rows)
        return {"processed": processed, "succeeded": succeeded, "failed": failed, "output_dir": str(out_dir)}
    finally:
        client.close()

if __name__ == "__main__":
    MONGO_URL = ""
    OUTPUT_DIR = ""
    
    if not os.getenv("GOOGLE_API_KEY"):
        print("GOOGLE_API_KEY not found")
    else:
        results = asyncio.run(export_extractions_to_csv(mongo_url=MONGO_URL, output_dir=OUTPUT_DIR))
        print("done:", results)


