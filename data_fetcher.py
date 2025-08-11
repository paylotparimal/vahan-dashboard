# data_fetcher.py
"""
Usage:
  1) Install Playwright browsers (see README run steps).
  2) python data_fetcher.py
This will attempt to create 'vahan_extracted.csv' with columns:
  reg_date, period_type, category_or_maker, category_type, count
Where:
  - period_type is like 'ALL' or monthly/quarterly (we scrape default ALL summary)
  - category_type is 'CATEGORY' or 'MAKER'
"""

import time
import csv
from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout
import pandas as pd
from datetime import datetime

VAHAN_URL = "https://vahan.parivahan.gov.in/vahan4dashboard/vahan/view/reportview.xhtml"
OUTPUT_CSV = "vahan_extracted.csv"

def text_to_int(t):
    """Convert strings like '12,345' to int safely"""
    if t is None:
        return 0
    try:
        return int(t.replace(',','').strip())
    except:
        try:
            return int(float(t))
        except:
            return 0

def extract_from_card_table(page, card_selector):
    """
    Generic: find table-like content inside a card and return rows (label, value).
    This function may need tuning for page DOM.
    """
    rows = []
    try:
        # Wait for the card
        page.wait_for_selector(card_selector, timeout=8000)
        card = page.query_selector(card_selector)
        # Look for table rows or list items inside card
        # try multiple strategies
        items = card.query_selector_all("table tr") or card.query_selector_all("li") or card.query_selector_all(".dataRow")
        if items:
            for tr in items:
                # try to get first two cells/texts
                tds = tr.query_selector_all("td")
                if len(tds) >= 2:
                    label = tds[0].inner_text().strip()
                    val = tds[1].inner_text().strip()
                    rows.append((label, val))
                else:
                    # fallback: split by newline
                    txt = tr.inner_text().strip()
                    parts = [p.strip() for p in txt.split('\n') if p.strip()]
                    if len(parts) >= 2:
                        rows.append((parts[0], parts[1]))
        else:
            # fallback: read innerText and parse lines
            txt = card.inner_text().strip()
            for ln in txt.splitlines():
                ln = ln.strip()
                if ln:
                    parts = ln.rsplit(' ', 1)
                    if len(parts) == 2:
                        rows.append((parts[0].strip(), parts[1].strip()))
    except PWTimeout:
        return []
    except Exception as e:
        print("extract error:", e)
    return rows

def run_scrape():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()
        print("Opening VAHAN dashboard...")
        page.goto(VAHAN_URL, wait_until="domcontentloaded", timeout=30000)
        # wait a bit for JS to render charts
        print("Waiting for dashboard to render (10s)...")
        time.sleep(10)

        results = []
        now = datetime.utcnow().strftime("%Y-%m-%d")
        # Try to extract vehicle class/category counts
        # These selectors are approximate — page uses lots of generated markup.
        # We'll attempt multiple candidate selectors.
        category_selectors = [
            "div#vehicleClassTable",                 # hypothetical id
            "div:has(h3:has-text('Vehicle Class Wise Vehicle Category'))", # semantic attempt
            "div.card:has-text('Vehicle Class Wise')",
            "div.panel:has-text('Vehicle Class')",
            "div.chartContainer"
        ]

        maker_selectors = [
            "div:has(h3:has-text('Top Manufacturers'))",
            "div.card:has-text('Maker')",
            "div.panel:has-text('Maker')",
            "div:has-text('Manufacturer')"
        ]

        # Generic approach: search for visible tables on page and try to classify them
        tables = page.query_selector_all("table")
        print(f"Found {len(tables)} table elements on page.")
        scraped = False
        for t in tables:
            try:
                # get heading text above table if exists
                heading = ""
                parent = t.evaluate_handle("node => node.closest('div')").as_element()
                if parent:
                    heading = parent.inner_text().splitlines()[0].strip()
                # parse table rows
                rows = t.query_selector_all("tr")
                for r in rows:
                    cols = r.query_selector_all("td")
                    if len(cols) >= 2:
                        label = cols[0].inner_text().strip()
                        val = cols[1].inner_text().strip()
                        # classify: if label contains 'MOTOR' or 'CAR' then category-type
                        if any(k in label.upper() for k in ["MOTOR","CAR","SCOOTER","AUTO","WHEELER","TRUCK"]):
                            results.append({"reg_date": now, "period_type": "ALL", "category_or_maker": label, "category_type": "CATEGORY", "count": text_to_int(val)})
                            scraped = True
                        else:
                            # might be maker
                            if len(label) > 2 and len(val) > 0 and any(ch.isdigit() for ch in val) or ',' in val:
                                results.append({"reg_date": now, "period_type": "ALL", "category_or_maker": label, "category_type": "MAKER", "count": text_to_int(val)})
                                scraped = True
            except Exception as e:
                # ignore parsing problems
                # print("table parse exception", e)
                pass

        # If tables approach didn't find much, try searching chart legends / spans
        if not scraped:
            print("No useful tables found — trying card-based text extraction...")
            # Try candidate CSS selectors heuristically
            card_candidates = page.query_selector_all("div")
            # Loop a limited number to avoid massive work
            for idx, div in enumerate(card_candidates[:200]):
                try:
                    txt = div.inner_text().strip()
                    # heuristic: lines that look like "SCOOTER 12,345" or "HONDA 1,23,456"
                    lines = [ln.strip() for ln in txt.splitlines() if ln.strip()]
                    for ln in lines:
                        # skip too short
                        if len(ln) < 6:
                            continue
                        parts = ln.rsplit(' ', 1)
                        if len(parts) == 2:
                            left, right = parts[0].strip(), parts[1].strip()
                            if any(ch.isdigit() for ch in right) and len(left) > 2:
                                # classify by looking at left content
                                if any(k in left.upper() for k in ["MOTOR","CAR","SCOOTER","AUTO","WHEELER","TRUCK"]):
                                    results.append({"reg_date": now, "period_type": "ALL", "category_or_maker": left, "category_type": "CATEGORY", "count": text_to_int(right)})
                                else:
                                    results.append({"reg_date": now, "period_type": "ALL", "category_or_maker": left, "category_type": "MAKER", "count": text_to_int(right)})
                                scraped = True
                except Exception:
                    pass

        # Save results
        if results:
            df = pd.DataFrame(results)
            df = df.groupby(['reg_date','period_type','category_or_maker','category_type'], as_index=False)['count'].sum()
            df.to_csv(OUTPUT_CSV, index=False)
            print(f"Scraped {len(df)} rows. Saved to {OUTPUT_CSV}")
        else:
            print("No data scraped — script couldn't find usable elements. Try opening the page in a headed browser, inspect DOM to tune selectors.")
        browser.close()

if __name__ == "__main__":
    run_scrape()
