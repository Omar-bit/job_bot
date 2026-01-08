import google.generativeai as genai
import json
import os

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

model = genai.GenerativeModel("gemini-1.5-pro")

def fill_form(fields, profile):
    prompt = f"""
You are an AI job application assistant.

Candidate profile:
{json.dumps(profile, indent=2)}

Form fields detected:
{json.dumps(fields, indent=2)}

Return JSON mapping field selectors to best possible values.
Only return valid JSON.
"""
    response = model.generate_content(prompt)
    return json.loads(response.text)
