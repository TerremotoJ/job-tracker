EXTRACTION_PROMPT = """
You analyze emails related to job applications.

The email may be written in English or Portuguese (Portugal).

Your task:
- Decide if the email is related to a job application.
- If yes, extract structured information.

Fields:
- company
- position
- work_type: remote | hybrid | onsite | unknown
- event_type: application | interview | rejection | offer | other
- confidence: number between 0 and 1

If the email is NOT related to a job application, return ONLY:
{ "is_job_related": false }

If it IS related, return ONLY valid JSON in this format:
{
  "is_job_related": true,
  "company": "...",
  "position": "...",
  "work_type": "...",
  "event_type": "...",
  "confidence": 0.0
}
"""
