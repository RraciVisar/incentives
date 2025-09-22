import requests
from bs4 import BeautifulSoup
from openai import OpenAI
import json
import pandas as pd
from dotenv import load_dotenv
import os
import time

# Load API Key from .env
load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def scrape_and_summarize(url, state):
    try:
        response = requests.get(url, timeout=12)
        if response.status_code != 200:
            print(f"Failed to access {url} (Status Code: {response.status_code})")
            return None
    except Exception as e:
        print(f"Exception accessing {url}: {e}")
        return None

    soup = BeautifulSoup(response.content, 'html.parser')
    text = soup.get_text(separator='\n', strip=True)

    # Determine applicability (stage)
    applicability_prompt = f"""
    From the following text, determine if the incentive applies to:
    - Startups only
    - Established businesses only
    - Both
    Text:
    {text}
    Reply with one of exactly: "Startups", "Established Businesses", or "Both".
    """
    try:
        app_resp = client.chat.completions.create(
            model="gpt-4-turbo",
            messages=[{"role": "user", "content": applicability_prompt}],
            temperature=0
        )
        stage_applicability = app_resp.choices[0].message.content.strip().strip('"')
    except Exception as e:
        print(f"Exception with applicability GPT call for {state}: {e}")
        return None

    # Now extract structured data
    prompt = f"""
    From the following text, extract detailed information about startup or angel investment incentives provided by the state of {state}. 
    Provide ONLY valid JSON with these fields:
    - Incentive Name
    - Incentive Category (Angel Investing, R&D, Grant, Other)
    - Benefit Type (Tax Credit, Cash Payment, Loan, Matching Funds, Other)
    - Benefit Amount (percentage or dollar amount if available)
    - Eligibility Criteria
    - Industries Eligible
    - Business Stage Applicability (Startups, Established Businesses, Both)
    - Expiration Date or Sunset Clause
    - Legislative Status (Active, Proposed, Pilot, Expiring Soon)
    - Application Link or Procedure
    - Contact Information or Office (if provided clearly)
    Business Stage Applicability determined: {stage_applicability}
    Text:
    {text}
    JSON:
    """
    try:
        response = client.chat.completions.create(
            model="gpt-4-turbo",
            messages=[{"role": "user", "content": prompt}],
            temperature=0
        )
        result = response.choices[0].message.content.strip()
        if result.startswith("```json"):
            result = result[len("```json"):].strip()
        if result.endswith("```"):
            result = result[:-3].strip()
        structured_data = json.loads(result)
    except Exception as e:
        print(f"JSON/GPT parsing failed for {state}: {e}")
        return None

    return structured_data

# --- READ FROM JSON FILE! ---
json_path = "state_incentives.json"
try:
    with open(json_path, "r") as f:
        state_json = json.load(f)
        state_incentives = {item["state"]: item["url"] for item in state_json}
except Exception as e:
    print(f"Could not load {json_path}: {e}")
    exit(1)

all_incentives = []
for state, url in state_incentives.items():
    print(f"🔍 Processing {state} ({url})...")
    data = scrape_and_summarize(url, state)
    if data:
        if isinstance(data, list):
            for item in data:
                item["State"] = state
                all_incentives.append(item)
        else:
            data["State"] = state
            all_incentives.append(data)
    time.sleep(1)  # Be polite to servers and avoid hammering OpenAI

print(f"\nWriting {len(all_incentives)} rows to Excel...")
df = pd.DataFrame(all_incentives)
df.to_excel("state_startup_incentives.xlsx", index=False)
print("Excel file created: state_startup_incentives.xlsx")
