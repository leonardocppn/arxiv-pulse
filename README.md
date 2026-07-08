# arXiv Pulse

> The pulse of scientific research: 30 years of arXiv publications, and the
> contrast between the historical fields of physics and the explosion of
> computer science and AI.

An end-to-end **data analysis** project on real data: collection from the public
arXiv API, cleaning, exploratory analysis, visualization, and a narrated reading
of the results.

![Physics vs CS/AI trend](figures/02_trend_blocks.png)

## The question

How has scientific output on arXiv changed from 1995 to 2025? In particular:
how much does the **CS/AI** block weigh today compared to the historical fields
of **physics**, and when did the crossover happen (if it happened)?

## The data

Two tables built from the [public arXiv API](https://info.arxiv.org/help/api/index.html)
(no login, no key):

| File | What it holds | How |
|------|---------------|-----|
| `data/arxiv_counts.csv` | **real** paper counts per (category, year) | from the API's `totalResults` field — ~310 lightweight queries instead of downloading millions of records |
| `data/arxiv_sample.csv` | a sample of recent papers (authors, categories) | for the per-paper distributions |

**Categories** — 5 stable physics areas (`hep-th`, `hep-ph`, `gr-qc`,
`quant-ph`, `nucl-th`) and 5 CS/AI areas (`cs.LG`, `cs.AI`, `cs.CL`, `cs.CV`,
`stat.ML`).

## Key findings

- **The CS/AI crossover over physics happened around 2018.** The CS/AI share of
  the total (physics + CS/AI) went from **2.8% (1995) to 78.5% (2025)**.
- **It is not physics declining — it is CS/AI exploding on top of a physics
  that is still growing.** Physics: +5.4%/year (CAGR). CS/AI: **+23.9%/year**.
- **Machine learning is the driver**: `cs.LG` alone grew **×18.5 in a decade**
  (2,490 → 46,005 papers/year, 2015→2025).
- In the recent sample, CS/AI collaborations have a median of 4 authors/paper
  against 3 for theoretical physics (with the caveats of category selection).

## Figures

The full narrated analysis lives in
[`notebooks/arxiv_pulse.ipynb`](notebooks/arxiv_pulse.ipynb). The five exported
charts:

**Volume by category (1995–2025)**
![Volume by category](figures/01_totals_by_category.png)

**Annual output: physics vs CS/AI**
![Physics vs CS/AI trend](figures/02_trend_blocks.png)

**Inside the CS/AI block: what drives the growth**
![CS/AI sub-areas trend](figures/03_trend_ai.png)

**CS/AI share of the total**
![CS/AI share](figures/04_cs_ai_share.png)

**Distribution of the number of authors per paper**
![Authors per paper](figures/05_authors_per_paper.png)

## Reproduce

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 1) (optional) re-download the data from the arXiv API (~18 min, honors the rate limit)
python fetch_arxiv.py

# 2) build and execute the notebook
python build_notebook.py
jupyter nbconvert --to notebook --execute --inplace \
    --ExecutePreprocessor.timeout=300 notebooks/arxiv_pulse.ipynb

# 3) open the notebook
jupyter lab notebooks/arxiv_pulse.ipynb
```

The CSV data is already versioned in the repo, so step 1 is optional: the
notebook runs out of the box.

## Structure

```
arxiv-pulse/
├── data/                  # data CSVs (counts + sample)
├── figures/               # exported charts (used in the README)
├── notebooks/
│   └── arxiv_pulse.ipynb  # full, narrated analysis
├── fetch_arxiv.py         # data collection from the arXiv API
├── build_notebook.py      # generates the notebook (reproducible)
└── requirements.txt
```

## Limitations

Documented at the end of the notebook: the counts include cross-listings between
categories; the author count is estimated on a sample of recent papers; the
study covers 10 selected categories, not the whole of arXiv.

## Stack

Python · pandas · numpy · matplotlib · seaborn · SQL (SQLite) · Jupyter
