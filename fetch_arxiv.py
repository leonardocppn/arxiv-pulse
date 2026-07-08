"""
fetch_arxiv.py
==============
Downloads the data for the arxiv-pulse project from the public arXiv API
(http://export.arxiv.org/api/query). No login required.

Produces two files in data/:
  - arxiv_counts.csv : REAL paper counts per (category, year), obtained by
                       reading <opensearch:totalResults> from the API.
                       This is the basis for the temporal trend analysis.
  - arxiv_sample.csv : a sample of real papers (id, title, date, primary
                       category, category list, author count) for the
                       distributions (e.g. authors per paper).

Methodological notes (also reported in the notebook):
  - cat:X matches papers that have X among their categories (primary OR
    cross-list), so the counts include cross-listings. This is a deliberate
    choice: it measures "activity in an area", not "papers primarily assigned".
  - The API recommends ~1 request every 3 seconds: we honor the rate limit.
"""

import time
import sys
import urllib.parse
import xml.etree.ElementTree as ET

import requests
import pandas as pd

API = "https://export.arxiv.org/api/query"

# Namespaces of the Atom feed returned by arXiv
NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "opensearch": "http://a9.com/-/spec/opensearch/1.1/",
    "arxiv": "http://arxiv.org/schemas/atom",
}

# Chosen categories: the "physics" block (historical, born with arXiv) vs the
# "CS/AI" block (which exploded later). The contrast is the project's headline.
CATEGORIES = {
    # --- Physics & related (STABLE categories, never split into subcategories:
    #     we avoid astro-ph/cond-mat, which from 2009 migrate into astro-ph.*/
    #     cond-mat.* and would yield falsely zeroed counts) ---
    "hep-th": "High Energy Physics – Theory",
    "hep-ph": "High Energy Physics – Phenomenology",
    "gr-qc": "General Relativity & QC",
    "quant-ph": "Quantum Physics",
    "nucl-th": "Nuclear Theory",
    # --- CS / AI ---
    "cs.LG": "Machine Learning",
    "cs.AI": "Artificial Intelligence",
    "cs.CL": "Computation & Language (NLP)",
    "cs.CV": "Computer Vision",
    "stat.ML": "Statistics – ML",
}

YEAR_START = 1995
YEAR_END = 2025  # 2025 is a complete year (today is June 2026)

SLEEP = 5.0           # seconds between requests (arXiv rate limit, conservative)
INITIAL_COOLDOWN = 90 # initial wait to let any in-progress 429 expire
MAX_RETRIES = 6
TIMEOUT = 30


def log(msg):
    print(msg, flush=True)


def api_get(params):
    """GET with progressive retry/backoff. Honors Retry-After on 429s."""
    url = API + "?" + urllib.parse.urlencode(params)
    last_err = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            r = requests.get(url, timeout=TIMEOUT)
            if r.status_code == 429:
                ra = r.headers.get("Retry-After")
                wait = max(int(ra) if ra and ra.isdigit() else 0,
                           15 * attempt)  # 15,30,45,60,75,90s
                log(f"    ! 429 rate-limit (attempt {attempt}/{MAX_RETRIES}) — waiting {wait}s")
                time.sleep(wait)
                continue
            r.raise_for_status()
            return ET.fromstring(r.content)
        except Exception as e:  # noqa: BLE001
            last_err = e
            wait = SLEEP * attempt * 2
            log(f"    ! error (attempt {attempt}/{MAX_RETRIES}): {e} — retrying in {wait:.0f}s")
            time.sleep(wait)
    raise RuntimeError(f"request failed after {MAX_RETRIES} attempts: {last_err}")


def total_results(root):
    el = root.find("opensearch:totalResults", NS)
    return int(el.text) if el is not None and el.text else 0


# --------------------------------------------------------------------------
# 1) Real counts per (category, year)
# --------------------------------------------------------------------------
def fetch_counts():
    import os
    path = "data/arxiv_counts.csv"
    cats = list(CATEGORIES.keys())
    total_reqs = len(cats) * (YEAR_END - YEAR_START + 1)

    # Resumability: if the file already exists, reload it and skip the
    # (category, year) pairs already fetched. A 429 halfway loses nothing.
    rows = []
    done_keys = set()
    if os.path.exists(path):
        prev = pd.read_csv(path)
        rows = prev.to_dict("records")
        done_keys = {(r["category"], r["year"]) for r in rows}
        log(f"   (resume: {len(done_keys)} pairs already present, skipping them)")

    log(f"== Counts: {len(cats)} categories x {YEAR_END - YEAR_START + 1} years "
        f"= {total_reqs} requests (~{total_reqs * SLEEP / 60:.0f} min) ==")
    done = 0
    for cat in cats:
        for year in range(YEAR_START, YEAR_END + 1):
            done += 1
            if (cat, year) in done_keys:
                continue
            date_q = f"submittedDate:[{year}01010000 TO {year}12312359]"
            params = {
                "search_query": f"cat:{cat} AND {date_q}",
                "start": 0,
                "max_results": 1,  # we only need totalResults (0 gives HTTP 500)
            }
            root = api_get(params)
            n = total_results(root)
            rows.append({"category": cat, "label": CATEGORIES[cat],
                         "year": year, "count": n})
            # checkpoint: rewrite the CSV on every row (it's tiny, cost ~0)
            pd.DataFrame(rows).to_csv(path, index=False)
            if year % 5 == 0 or year == YEAR_END:
                log(f"  [{done:3d}/{total_reqs}] {cat:10s} {year}: {n}")
            time.sleep(SLEEP)
    df = pd.DataFrame(rows)
    df.to_csv(path, index=False)
    log(f"-> saved {path} ({len(df)} rows)")
    return df


# --------------------------------------------------------------------------
# 2) Sample of real papers (for distributions: authors/paper, etc.)
# --------------------------------------------------------------------------
def parse_entry(entry):
    def t(path):
        el = entry.find(path, NS)
        return el.text.strip() if el is not None and el.text else None

    authors = entry.findall("atom:author/atom:name", NS)
    cats = [c.get("term") for c in entry.findall("atom:category", NS)]
    prim = entry.find("arxiv:primary_category", NS)
    published = t("atom:published")  # ISO e.g. 2021-03-05T...
    return {
        "id": (t("atom:id") or "").rsplit("/", 1)[-1],
        "title": " ".join((t("atom:title") or "").split()),
        "published": published,
        "year": int(published[:4]) if published else None,
        "primary_category": prim.get("term") if prim is not None else None,
        "categories": ";".join(cats),
        "n_categories": len(cats),
        "n_authors": len(authors),
    }


def fetch_sample(per_cat=400, page=200):
    import os
    path = "data/arxiv_sample.csv"
    sample_cats = ["hep-th", "hep-ph", "gr-qc", "quant-ph",
                   "cs.LG", "cs.AI", "cs.CL", "cs.CV"]
    log(f"== Sample: {len(sample_cats)} categories x {per_cat} recent papers ==")
    rows = []
    done_cats = set()
    if os.path.exists(path):
        prev = pd.read_csv(path)
        rows = prev.to_dict("records")
        done_cats = set(prev["query_category"].unique())
        log(f"   (resume: categories already done {sorted(done_cats)})")
    for cat in sample_cats:
        if cat in done_cats:
            continue
        got = 0
        for start in range(0, per_cat, page):
            params = {
                "search_query": f"cat:{cat}",
                "start": start,
                "max_results": min(page, per_cat - start),
                "sortBy": "submittedDate",
                "sortOrder": "descending",
            }
            root = api_get(params)
            entries = root.findall("atom:entry", NS)
            if not entries:
                break
            for e in entries:
                rec = parse_entry(e)
                rec["query_category"] = cat
                rows.append(rec)
            got += len(entries)
            time.sleep(SLEEP)
        log(f"  {cat:10s}: {got} papers")
        # checkpoint per completed category
        pd.DataFrame(rows).to_csv(path, index=False)
    df = pd.DataFrame(rows)
    df.to_csv(path, index=False)
    log(f"-> saved {path} ({len(df)} rows)")
    return df


if __name__ == "__main__":
    log("### fetch_arxiv.py started ###")
    log(f"   initial cooldown {INITIAL_COOLDOWN}s (letting any pending 429 expire)...")
    time.sleep(INITIAL_COOLDOWN)
    t0 = time.time()
    counts = fetch_counts()
    sample = fetch_sample()
    log(f"### completed in {(time.time() - t0) / 60:.1f} min ###")
