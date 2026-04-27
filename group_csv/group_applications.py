import csv
import json
import ollama
from pathlib import Path
from collections import defaultdict
from uuid import uuid4
from datetime import datetime

MODEL_NAME = "qwen2.5:7b-instruct"

INPUT_CSV = Path("group_csv/job_tracker_1.csv")
OUTPUT_CSV = Path("group_csv/email_events_ai.csv")

MAX_UNKNOWN_DAYS = 14  # janela máxima para unknowns

SYSTEM_PROMPT = """
You analyze job application email records.

Decide if multiple emails belong to the SAME job application.

Rules:
- Same company is required
- Different positions must NOT be grouped
- Unknown positions may be grouped ONLY if dates are very close
- Be conservative

Return ONLY valid JSON:
{
  "same_application": true | false,
  "confidence": 0.0-1.0,
  "reason": "short explanation"
}
"""

def normalize(text):
    if not text:
        return "unknown"
    return text.strip().lower()

def parse_date(date_str):
    try:
        return datetime.strptime(date_str, "%d/%m/%Y")
    except Exception:
        return None

def ask_ai(records):
    prompt = "Records:\n"
    for r in records:
        prompt += (
            f"- Date: {r.get('application date','')}, "
            f"Position: {r.get('position','')}, "
            f"Event: {r.get('first response','')}\n"
        )

    response = ollama.chat(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt}
        ],
        options={"temperature": 0.1}
    )

    try:
        return json.loads(response["message"]["content"])
    except Exception:
        return {
            "same_application": False,
            "confidence": 0.0,
            "reason": "Invalid AI response"
        }

def dates_close(records):
    dates = [parse_date(r.get("application date", "")) for r in records]
    dates = [d for d in dates if d is not None]
    if not dates:
        return False
    return (max(dates) - min(dates)).days <= MAX_UNKNOWN_DAYS

def main():
    rows = []

    # Ler CSV
    with open(INPUT_CSV, newline="", encoding="latin1") as f:
        reader = csv.DictReader(f, delimiter=";")
        reader.fieldnames = [name.strip().lower() for name in reader.fieldnames]
        for row in reader:
            row = {k.strip().lower(): v for k, v in row.items() if k}
            rows.append(row)

    by_company = defaultdict(list)
    for r in rows:
        by_company[normalize(r.get("company"))].append(r)

    output_rows = []
    total_companies = len(by_company)
    company_counter = 0

    for company, records in by_company.items():
        company_counter += 1
        print(f"➡️ Processing company {company_counter}/{total_companies}: {company} ({len(records)} rows)")

        by_position = defaultdict(list)
        for r in records:
            by_position[normalize(r.get("position"))].append(r)

        added_rows = set()

        # 1️⃣ posições conhecidas
        for position, group in by_position.items():
            if position != "unknown" and len(group) > 1:
                result = ask_ai(group)
                group_id = str(uuid4()) if result["same_application"] else ""

                for r in group:
                    r["ai_group_id"] = group_id
                    r["ai_same_application"] = result["same_application"]
                    r["ai_confidence"] = result["confidence"]
                    r["ai_reason"] = result["reason"]
                    output_rows.append(r)
                    added_rows.add(id(r))

        # 2️⃣ unknowns
        unknowns = by_position.get("unknown", [])
        if len(unknowns) > 1 and dates_close(unknowns):
            result = ask_ai(unknowns)
            group_id = str(uuid4()) if result["same_application"] else ""
            for r in unknowns:
                r["ai_group_id"] = group_id
                r["ai_same_application"] = result["same_application"]
                r["ai_confidence"] = min(result["confidence"], 0.6)
                r["ai_reason"] = result["reason"] + " (unknown position, low confidence)"
                output_rows.append(r)
                added_rows.add(id(r))

        # ✅ Adiciona linhas restantes que não passaram pelo AI
        for r in records:
            if id(r) not in added_rows:
                r["ai_group_id"] = ""
                r["ai_same_application"] = ""
                r["ai_confidence"] = ""
                r["ai_reason"] = "Not processed by AI (single or unknown position)"
                output_rows.append(r)

    # Escrever CSV final
        with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=output_rows[0].keys(), delimiter=";")
            writer.writeheader()
            writer.writerows(output_rows)


    print(f"✅ CSV generated with conservative groupings: {OUTPUT_CSV}")
    print(f"📄 Total rows processed: {len(output_rows)}")

if __name__ == "__main__":
    main()
