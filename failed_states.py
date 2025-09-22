import requests
from bs4 import BeautifulSoup
from openai import OpenAI
import json
import pandas as pd
from dotenv import load_dotenv
import os
import time
import csv

# Load API Key
load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

failed_states = {
    "Florida": "https://selectflorida.org/why-florida/business-climate/",
    "Georgia": "https://www.georgia.org/competitive-advantages/incentives",
    "Kansas": "https://www.kansascommerce.gov/initiatives-and-incentives/",
    "Maine": "https://www.famemaine.com/business-financing/",
    "Maryland": "https://commerce.knack.com/maryland-funding-incentives",
    "Michigan": "https://www.michiganbusiness.org/services/entrepreneurial-opportunity/",
    "New Hampshire": "https://www.nheconomy.com/why-new-hampshire/incentives-taxes",
    "Rhode Island": "https://commerceri.com/business-assistance/innovation/",
    "South Carolina": "https://www.sccommerce.com/why-sc/incentives-taxes",
    "Utah": "https://business.utah.gov/innovation/",
    "Wisconsin": "https://wedc.org/programs/?category=wisconsin-businesses"
}


def scrape_and_summarize(url, state):
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36"
    }
    try:
        response = requests.get(url, headers=headers, timeout=12)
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
        print(f"⚠️ JSON/GPT parsing failed for {state}: {e}")
        return None

    return structured_data

all_incentives = []
failed_log = []

for state, url in failed_states.items():
    print(f"Reprocessing {state} ({url})...")
    data = scrape_and_summarize(url, state)
    if data:
        if isinstance(data, list):
            for item in data:
                item["State"] = state
                all_incentives.append(item)
        else:
            data["State"] = state
            all_incentives.append(data)
    else:
        failed_log.append({"State": state, "URL": url})
    time.sleep(1)

print(f"\nWriting {len(all_incentives)} rows to Excel...")
df = pd.DataFrame(all_incentives)
df.to_excel("failed_states_incentives.xlsx", index=False)
print("✅ Excel file created: failed_states_incentives.xlsx")

if failed_log:
    with open("final_failed_log.csv", "w", newline="") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=["State", "URL"])
        writer.writeheader()
        writer.writerows(failed_log)
    print("⚠️ Some states still failed. See final_failed_log.csv for details.")
else:
    print("🎉 All previously failed states succeeded!")
