import json
import ollama
import os
from dotenv import load_dotenv
from ai.prompts import EXTRACTION_PROMPT

load_dotenv()

MODEL_NAME = os.getenv("LLAMA_MODEL", "qwen2.5:7b-instruct")


def extract_event(email_text: str) -> dict | None:
    response = ollama.chat(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": EXTRACTION_PROMPT},
            {"role": "user", "content": email_text[:8000]}
        ],
        options={
            "temperature": 0.1
        }
    )

    content = response["message"]["content"].strip()

    try:
        return json.loads(content)
    except json.JSONDecodeError:
        print("⚠️ Invalid JSON returned by AI")
        print(content)
        return None
