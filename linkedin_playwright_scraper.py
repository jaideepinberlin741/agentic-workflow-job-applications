#!/usr/bin/env python3
import os
import time
from urllib.parse import quote
from datetime import date
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout
import pandas as pd

# load your skill bank
from skill_bank import SKILLS_KEYWORDS  # ensure this file is present in repo

# load env
load_dotenv()
EMAIL = os.getenv("LINKEDIN_EMAIL")
PASSWORD = os.getenv("LINKEDIN_PASSWORD")
if not EMAIL or not PASSWORD:
    raise SystemExit("Please set LINKEDIN_EMAIL and LINKEDIN_PASSWORD in .env")

# Config
KEYWORDS = "QA Automation Engineer"
LOCATION = "Berlin, Germany"
OUTPUT_FILE = "linkedin_jobs.xlsx"
MATCH_THRESHOLD = 60  # percent to mark Match = Yes


def safe_text(handle):
    try:
        return handle.inner_text().strip()
    except Exception:
        return ""


def find_first_selector(page, selectors, timeout=3000):
    """Return first selector string that exists on page (or None)."""
    for sel in selectors:
        try:
            page.wait_for_selector(sel, timeout=timeout)
            return sel
        except Exception:
            continue
    return None


def compute_match_score(text):
    text_low = (text or "").lower()
    known = [s.lower() for s in SKILLS_KEYWORDS]
    matched = [s for s in known if s in text_low]
    score = round((len(matched) / max(len(known), 1)) * 100)
    return score, matched


def scrape_linkedin_jobs(keywords=KEYWORDS, location=LOCATION, headful=True):
    jobs = []
    jobs_url = f"https://www.linkedin.com/jobs/search/?keywords={quote(keywords)}&location={quote(location)}&position=1&pageNum=0"

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=not headful, slow_mo=50)
        context = browser.new_context()
        page = context.new_page()

        # --- Login flow ---
        print("🔑 Logging into LinkedIn...")
        page.goto("https://www.linkedin.com/login", timeout=60000)
        page.fill("input#username", EMAIL)
        page.fill("input#password", PASSWORD)
        page.click("button[type=submit]")
        # Wait for feed or profile to indicate successful login
        try:
            page.wait_for_url("**/feed/**", timeout=30000)
            print("✅ Login detected via feed URL.")
        except PWTimeout:
            # try checking nav or avatar
            try:
                page.wait_for_selector("header", timeout=15000)
                print("✅ Login likely succeeded (header visible).")
            except PWTimeout:
                print("❌ Login did not complete within timeout. Check credentials or 2FA.")
                browser.close()
                return

        # --- Navigate directly to jobs search (no clicking Jobs nav) ---
        print(f"🌐 Navigating to jobs search: {jobs_url}")
        page.goto(jobs_url, timeout=60000, wait_until="domcontentloaded")
        # sometimes LinkedIn shows a login modal / cookie / paywall; ensure we're on the search page
        time.sleep(2)

        # Try to locate job-cards list by trying a few selectors (robustness)
        candidate_card_selectors = [
            "ul.scaffold-layout__list-container li[data-job-id]",
            "ul.jobs-search-results__list li",
            "ul.jobs-search__results-list li",
            "div.jobs-search-results__list li",
            "ul.job-card-list__list li",
        ]

        found_selector = None
        attempts = 6
        for attempt in range(attempts):
            found_selector = find_first_selector(page, candidate_card_selectors, timeout=3000)
            if found_selector:
                break
            print(f"⏳ Job cards not found yet (attempt {attempt+1}), reloading/waiting...")
            page.reload()
            time.sleep(2)

        if not found_selector:
            print("❌ Could not find job cards on the page. LinkedIn UI may have changed or is blocking requests.")
            browser.close()
            return

        print(f"✅ Found job cards using selector: {found_selector}")

        # Determine how many cards - we'll iterate over visible left-panel cards
        card_locator = page.locator(found_selector)
        total = card_locator.count()
        print(f"📄 Found {total} job cards (left column).")

        # For each card click & scrape right panel
        # We'll read job_id from data-job-id if present, otherwise build from URL after clicking
        right_panel_selectors = [
            "div.jobs-search__job-details",  # legacy
            "div.jobs-unified-top-card__content",  # unified card
            "div.jobs-unified-top-card", 
            "section.jobs-search__right-rail" 
        ]
        desc_selectors = [
            "div.jobs-description__content",
            "div.jobs-description__container",
            "div.jobs-unified-description",
            "div.jobs-description"
        ]
        title_selectors = ["h1.topcard__title", "h1.jobs-unified-top-card__job-title", "h1"]
        company_selectors = [
            "a.topcard__org-name-link",
            "a.jobs-unified-top-card__company-name-link",
            "span.jobs-unified-top-card__company-name",
            "a.job-card-container__company-name",
            "a.jobs-top-card__company-url"
        ]
        location_selectors = [
            "span.topcard__flavor--bullet",
            "span.jobs-unified-top-card__bullet",
            "span.jobs-unified-top-card__job-insight"
        ]

        # Limit how many to scrape in one run if desired
        max_to_scrape = min(total, 50)

        for i in range(max_to_scrape):
            try:
                # click the i-th card in the left panel
                print(f"\n➡️ Clicking job card #{i+1}")
                page.locator(found_selector).nth(i).click()
                # small wait for right panel to populate
                time.sleep(1.2)

                # Wait for any right panel marker
                rp_sel = find_first_selector(page, right_panel_selectors, timeout=8000)
                if not rp_sel:
                    print("⚠️ Right panel not detected; continuing to next card.")
                    continue

                # extract job_id (from the clicked left card's attribute, or from current URL)
                try:
                    card_el = page.locator(found_selector).nth(i)
                    job_id = card_el.get_attribute("data-job-id") or ""
                except Exception:
                    job_id = ""

                # If job_id missing, try derive from any link in clicked panel
                if not job_id:
                    # try to read URL that appears in address bar or from view job anchor
                    cur_url = page.url
                    # LinkedIn often uses /jobs/view/<id>/ in URL
                    job_id = ""
                    if "/jobs/view/" in cur_url:
                        job_id = cur_url.split("/jobs/view/")[-1].strip("/").split("?")[0]

                # title
                title = ""
                for sel in title_selectors:
                    el = page.query_selector(sel)
                    if el:
                        title = safe_text(el)
                        break

                # company
                company = ""
                for sel in company_selectors:
                    el = page.query_selector(sel)
                    if el:
                        company = safe_text(el)
                        break

                # location
                location_text = ""
                for sel in location_selectors:
                    el = page.query_selector(sel)
                    if el:
                        location_text = safe_text(el)
                        break

                # job description text
                jd_text = ""
                for sel in desc_selectors:
                    el = page.query_selector(sel)
                    if el:
                        jd_text = safe_text(el)
                        break
                # if we didn't get full description, sometimes LinkedIn hides details inside a scrollable div:
                if not jd_text:
                    # try a broader selector:
                    el = page.query_selector("div.jobs-box__job-description")
                    if el:
                        jd_text = safe_text(el)

                # assemble job url - prefer canonical view url if possible
                if job_id:
                    job_url = f"https://www.linkedin.com/jobs/view/{job_id}/"
                else:
                    job_url = page.url

                # compute match score using your SKILLS_KEYWORDS
                match_score, matched = compute_match_score(jd_text)
                match_flag = "Yes" if match_score >= MATCH_THRESHOLD else "No"

                print(f"   • Title: {title[:60]}")
                print(f"   • Company: {company or 'Unknown'}")
                print(f"   • Location: {location_text}")
                print(f"   • Job URL: {job_url}")
                print(f"   • Match: {match_score}% ({match_flag}) [matched: {len(matched)}]")

                jobs.append({
                    "Date": date.today().isoformat(),
                    "Job Title": title,
                    "Company": company or "Unknown Company",
                    "Location": location_text,
                    "Match": match_flag,
                    "Match Score (%)": match_score,
                    "Matched Keywords": ", ".join(matched),
                    "URL": job_url,
                    "Job ID": job_id or ""
                })

                # small pause to avoid too aggressive scraping
                time.sleep(0.6)

            except PWTimeout as e:
                print(f"⏱️ Timeout while processing card #{i+1}: {e}")
            except Exception as ex:
                print(f"❌ Error scraping card #{i+1}: {ex}")

        # Save to excel (per-platform file)
        if jobs:
            df = pd.DataFrame(jobs)
            df.to_excel(OUTPUT_FILE, index=False)
            print(f"\n✅ Saved {len(jobs)} jobs to {OUTPUT_FILE}")
        else:
            print("⚠️ No jobs scraped.")

        browser.close()


if __name__ == "__main__":
    scrape_linkedin_jobs(headful=True)
