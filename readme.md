# AI Job Application Assistant

This bot assists with job applications by:

- Logging into Jobright
- Collecting recommended jobs
- Opening employer application pages
- Using Gemini AI to understand and fill forms

## ⚠️ Important

This tool does NOT bypass captchas or auto-submit forms.
You must manually review before submitting.

## Setup

```bash
python -m venv venv
./venv/Scripts/activate
cp .env.example .env
cp profile_example.json profile.json
pip install -r requirements.txt
playwright install
```

## Run

```bash
python main.py
```
