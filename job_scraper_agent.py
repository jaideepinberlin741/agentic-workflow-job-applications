import os
import re
import time
import json
import requests
from datetime import date
from bs4 import BeautifulSoup
from duckduckgo_search import DDGS
from job_matcher_app import evaluate_job, write_to_excel, clean_and_tokenize

SEARCH_SITES = [
    "site:linkedin.com/jobs",
    "site:stepstone.de"
]

QUERY = "QA Automation Engineer Berlin"
MAX_RESULTS = 10

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/15.1 Safari/605.1.15"
}

def fetch_jobs(query, max_results):
    results = []
    with DDGS() as ddgs:
        for site in SEARCH_SITES:
            full_query = f"{query} {site}"
            print(f"🔍 Searching: {full_query}")
            for r in ddgs.text(full_query, max_results=max_results):
                if any(k in r for k in ["href", "title"]):
                    results.append({
                        "title": r.get("title", ""),
                        "link": r.get("href", ""),
                        "body": r.get("body", "")
                    })
    return results

def scrape_job_description(url):
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "html.parser")
            paragraphs = [p.get_text() for p in soup.find_all("p")]
            return "\n".join(paragraphs)
        else:
            return ""
    except Exception as e:
        print(f"⚠️ Error scraping {url}: {e}")
        return ""

def extract_company_name(text):
    match = re.search(r"(?i)(at|@)\s+([A-Za-z0-9&.\-]+)", text)
    if match:
        return match.group(2)
    return "Unknown"

def main():
    jobs = fetch_jobs(QUERY, MAX_RESULTS)
    print(f"\n🔎 Found {len(jobs)} job postings. Evaluating...\n")

    for job in jobs:
        jd_text = scrape_job_description(job["link"])
        if not jd_text:
            continue

        match, matched_skills, match_score = evaluate_job(jd_text)
        company = extract_company_name(job["title"] + " " + job["body"])
        write_to_excel(
            job_title=job["title"],
            company=company,
            match=match,
            link=job["link"],
            score=match_score,
            matched_skills=matched_skills,
            status="Scraped"
        )
        time.sleep(2)  # polite scraping delay

    print("\n✅ Job scraping and evaluation complete. Check job_log.xlsx")

if __name__ == "__main__":
    main()
