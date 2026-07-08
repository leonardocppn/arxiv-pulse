"""
build_notebook.py
=================
Builds notebooks/arxiv_pulse.ipynb reproducibly (via nbformat).

The markdown cells carry the analytical narrative; the code cells carry the
analysis. Run this script, then execute the notebook to produce the outputs and
figures:

  .venv/bin/jupyter nbconvert --to notebook --execute --inplace \
      --ExecutePreprocessor.timeout=300 notebooks/arxiv_pulse.ipynb
"""

import nbformat as nbf
from nbformat.v4 import new_notebook, new_markdown_cell, new_code_cell

cells = []
def md(src): cells.append(new_markdown_cell(src))
def code(src): cells.append(new_code_cell(src))

# ─────────────────────────────────────────────────────────────────────────
md("""# arXiv Pulse — the pulse of scientific research

**Question**: how has scientific output on arXiv changed over the last 30
years, and what does the comparison between the historical fields of
**physics** and the recent explosion of **computer science and artificial
intelligence** tell us?

**Dataset**: arXiv metadata obtained from the [public arXiv API](https://info.arxiv.org/help/api/index.html)
(no login). Two tables:
- `arxiv_counts.csv` — **real** paper counts per (category, year), read from the
  API's `totalResults` field: ~310 lightweight queries instead of downloading
  millions of records.
- `arxiv_sample.csv` — a sample of recent papers with per-paper metadata
  (authors, categories) for the distributions.

**Methodological note**: `cat:X` counts papers that have `X` among their
categories (primary *or* cross-list). We therefore measure **activity in an
area**, not the primary assignment; cross-listings can be counted in more than
one area. A deliberate choice, revisited in the *Limitations* at the end.

*Author: Leonardo Coppini — data analysis portfolio project.*
""")

# ── Setup ────────────────────────────────────────────────────────────────
md("## 1. Setup and loading")
code("""import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

sns.set_theme(style="whitegrid", context="talk")
plt.rcParams["figure.dpi"] = 110

FIG = "../figures"  # where figures are saved for the README

counts = pd.read_csv("../data/arxiv_counts.csv")
sample = pd.read_csv("../data/arxiv_sample.csv")
print("counts:", counts.shape, "| sample:", sample.shape)
counts.head()
""")

# ── Cleaning / preparation ─────────────────────────────────────────────────
md("""## 2. Preparation

We define the two **thematic blocks** that hold the whole narrative together:
the historical fields of physics against the computer-science/AI block. We add a
`block` column to both tables.""")
code("""PHYSICS = {"hep-th", "hep-ph", "gr-qc", "quant-ph", "nucl-th"}
CS_AI   = {"cs.LG", "cs.AI", "cs.CL", "cs.CV", "stat.ML"}

def to_block(cat):
    if cat in PHYSICS: return "Physics"
    if cat in CS_AI:   return "CS / AI"
    return "Other"

counts["block"] = counts["category"].map(to_block)

# quality check: no NaN in the counts, years within the expected range
print("years:", counts.year.min(), "->", counts.year.max())
print("categories:", counts.category.nunique())
print("NaN in counts:", int(counts['count'].isna().sum()))
counts.groupby("block")["count"].sum().sort_values(ascending=False)
""")

# ── EDA overview ───────────────────────────────────────────────────────────
md("""## 3. Overview

How many papers in total per category over the whole period? A first snapshot
before looking at the evolution over time.""")
code("""totals = (counts.groupby(["block", "label"])["count"].sum()
          .sort_values(ascending=False).reset_index())

fig, ax = plt.subplots(figsize=(10, 6))
palette = {"Physics": "#4C72B0", "CS / AI": "#C44E52"}
sns.barplot(data=totals, y="label", x="count", hue="block",
            palette=palette, dodge=False, ax=ax)
ax.set(xlabel="Total papers 1995–2025", ylabel="", title="Volume by category")
# format the x-axis in thousands (k) for readability
ax.xaxis.set_major_formatter(lambda x, _: f"{x/1000:.0f}k")
plt.tight_layout(); plt.savefig(f"{FIG}/01_totals_by_category.png", bbox_inches="tight")
plt.show()
totals
""")

# ── Headline: growth over time ─────────────────────────────────────────────
md("""## 4. The headline — physics vs CS/AI over time

The heart of the project. We aggregate the counts by block and year and look at
the two trajectories on the same axis.""")
code("""by_block_year = (counts.groupby(["block", "year"])["count"].sum()
                 .reset_index())

fig, ax = plt.subplots(figsize=(11, 6))
for block in ["Physics", "CS / AI"]:
    d = by_block_year[by_block_year.block == block]
    ax.plot(d.year, d["count"], marker="o", ms=4, label=block,
            color=palette[block], lw=2.5)
ax.set(xlabel="Year", ylabel="Papers / year",
       title="Annual output: Physics vs CS/AI on arXiv")
ax.legend(title="")
plt.tight_layout(); plt.savefig(f"{FIG}/02_trend_blocks.png", bbox_inches="tight")
plt.show()
""")

md("""### 4.1 A closer look at the AI explosion

Within the CS/AI block, which sub-areas drive the growth? The categories
`cs.LG` (Machine Learning), `cs.CV` (Computer Vision), `cs.CL` (NLP) and
`cs.AI`.""")
code("""ai_cats = ["cs.LG", "cs.CV", "cs.CL", "cs.AI", "stat.ML"]
ai = counts[counts.category.isin(ai_cats)]

fig, ax = plt.subplots(figsize=(11, 6))
for cat, d in ai.groupby("category"):
    ax.plot(d.year, d["count"], marker="o", ms=3, lw=2,
            label=f"{cat} — {d.label.iloc[0]}")
ax.set(xlabel="Year", ylabel="Papers / year",
       title="Inside the CS/AI block: what drives the growth")
ax.legend(fontsize=11)
plt.tight_layout(); plt.savefig(f"{FIG}/03_trend_ai.png", bbox_inches="tight")
plt.show()
""")

md("""### 4.2 The CS/AI share of the total

The absolute value grows for almost everyone. The more interesting question is
*relative*: what **share** of the total (physics + CS/AI) does the CS/AI block
represent, year by year?""")
code("""pivot = (by_block_year.pivot(index="year", columns="block", values="count")
         .fillna(0))
pivot["share_cs_ai"] = pivot["CS / AI"] / (pivot["CS / AI"] + pivot["Physics"])

fig, ax = plt.subplots(figsize=(11, 6))
ax.fill_between(pivot.index, pivot["share_cs_ai"]*100, color="#C44E52", alpha=.25)
ax.plot(pivot.index, pivot["share_cs_ai"]*100, color="#C44E52", lw=2.5, marker="o", ms=4)
ax.set(xlabel="Year", ylabel="CS/AI share (%)",
       title="CS/AI share of the total (physics + CS/AI)")
ax.set_ylim(0, 100)
plt.tight_layout(); plt.savefig(f"{FIG}/04_cs_ai_share.png", bbox_inches="tight")
plt.show()
pivot[["Physics", "CS / AI", "share_cs_ai"]].tail(10)
""")

# ── SQL ──────────────────────────────────────────────────────────────────
md("""## 5. The same aggregations, in SQL

So far pandas, handy for exploring. In an analyst role, though, aggregations
often live upstream, **in SQL on the database**. I load the two tables into an
**in-memory SQLite database** (`sqlite3`, standard library — no extra
dependency) and answer the same questions in pure SQL: `GROUP BY`, `CASE WHEN`,
conditional aggregation, a CTE, a **window function**, a subquery and a `JOIN`.
Twofold purpose: to show the SQL round-trip and to **validate** the pandas
numbers with an independent engine — if the two agree, the analysis holds.""")
code("""import sqlite3

# In-memory SQLite DB: no file on disk, lives only for this kernel.
# df.to_sql materializes a DataFrame as a SQL table we can then query in SQL.
con = sqlite3.connect(":memory:")
counts.to_sql("counts", con, index=False, if_exists="replace")
sample.to_sql("sample", con, index=False, if_exists="replace")

def q(sql):
    return pd.read_sql_query(sql, con)

# The thematic block is needed in several queries, so we define it once as a
# reusable SQL fragment (CASE WHEN = the DB-side equivalent of to_block).
BLOCK_CASE = '''CASE
        WHEN category IN ('hep-th','hep-ph','gr-qc','quant-ph','nucl-th') THEN 'Physics'
        WHEN category IN ('cs.LG','cs.AI','cs.CL','cs.CV','stat.ML')      THEN 'CS / AI'
        ELSE 'Other'
    END'''

q("SELECT COUNT(*) AS n_rows, MIN(year) AS from_year, MAX(year) AS to_year FROM counts")
""")

md("""### 5.1 Volume by category — `GROUP BY` + `CASE WHEN`

The same `totals` as §3, but computed from the database. And we **validate** it:
it must match the pandas result row by row.""")
code("""sql_totals = q(f'''
    SELECT label,
           {BLOCK_CASE} AS block,
           SUM(count) AS total_papers
    FROM counts
    GROUP BY label, block
    ORDER BY total_papers DESC
''')

# validation: compare the SQL totals with the pandas ones (`totals`), aligned by
# category. If everything matches, the two paths give the same numbers.
check = (sql_totals.rename(columns={"total_papers": "sql"})[["label", "sql"]]
         .merge(totals.rename(columns={"count": "pandas"})[["label", "pandas"]],
                on="label"))
print("SQL == pandas on per-category totals:",
      bool((check["sql"] == check["pandas"]).all()))
sql_totals
""")

md("""### 5.2 CS/AI share per year — conditional aggregation + window function

In a single pass I sum physics and CS/AI per year with `SUM(CASE WHEN ...)`
(*conditional* aggregation). Then a **window function** `LAG` looks at the
previous year to derive the year-over-year growth of CS/AI — the kind of
computation I would do in pandas with `.shift()`.""")
code("""sql_share = q(f'''
    WITH per_year AS (
        SELECT year,
               SUM(CASE WHEN {BLOCK_CASE} = 'Physics' THEN count ELSE 0 END) AS physics,
               SUM(CASE WHEN {BLOCK_CASE} = 'CS / AI' THEN count ELSE 0 END) AS cs_ai
        FROM counts
        GROUP BY year
    )
    SELECT year, physics, cs_ai,
           1.0 * cs_ai / (cs_ai + physics)                 AS cs_ai_share,
           LAG(cs_ai) OVER (ORDER BY year)                 AS cs_ai_prev,
           ROUND(100.0 * (cs_ai - LAG(cs_ai) OVER (ORDER BY year))
                 / LAG(cs_ai) OVER (ORDER BY year), 1)     AS growth_pct
    FROM per_year
    ORDER BY year
''')

# validation: the SQL share must match the pandas one (`pivot`), up to rounding
# -> use np.allclose, not exact float equality.
chk = sql_share.set_index("year")[["cs_ai_share"]].join(pivot[["share_cs_ai"]])
print("SQL ~= pandas on the CS/AI share:",
      bool(np.allclose(chk["cs_ai_share"], chk["share_cs_ai"])))
sql_share.tail(8)
""")

md("""### 5.3 In which year did the crossover happen? — a subquery

The headline question in a single query: the **first year** in which the CS/AI
share exceeds 50%. A subquery computes the share per year, the outer query takes
its `MIN(year)`.""")
code("""q(f'''
    SELECT MIN(year) AS crossover_year
    FROM (
        SELECT year,
               1.0 * SUM(CASE WHEN {BLOCK_CASE} = 'CS / AI' THEN count ELSE 0 END)
               / SUM(CASE WHEN {BLOCK_CASE} IN ('Physics','CS / AI') THEN count ELSE 0 END) AS share
        FROM counts
        GROUP BY year
    )
    WHERE share > 0.5
''')
""")

md("""### 5.4 A `JOIN`: volume and collaborations by block

Two aggregates meeting on the `block` key: on the left the total volume (from
`counts`), on the right the average number of authors (from the `sample`). It's
the analyst's daily pattern — joining two different granularities of the same
data.""")
code("""q(f'''
    WITH vol AS (
        SELECT {BLOCK_CASE} AS block, SUM(count) AS total_papers
        FROM counts
        GROUP BY block
    ),
    authors AS (
        SELECT CASE
                   WHEN query_category IN ('hep-th','hep-ph','gr-qc','quant-ph','nucl-th') THEN 'Physics'
                   WHEN query_category IN ('cs.LG','cs.AI','cs.CL','cs.CV','stat.ML')      THEN 'CS / AI'
                   ELSE 'Other' END AS block,
               ROUND(AVG(n_authors), 2) AS avg_authors,
               COUNT(*)                 AS sample_papers
        FROM sample
        GROUP BY block
    )
    SELECT v.block, v.total_papers, a.avg_authors, a.sample_papers
    FROM vol v
    JOIN authors a ON v.block = a.block
    ORDER BY v.total_papers DESC
''')
""")

# ── Collaborations ─────────────────────────────────────────────────────────
md("""## 6. How many authors per paper?

From the sample of real papers (`arxiv_sample.csv`): does the average number of
authors per paper differ between physics and CS/AI? It's a proxy for the
**typical size of collaborations**.""")
code("""sample["block"] = sample["query_category"].map(to_block)

# .describe() gives mean, median and quartiles at a glance, before the plots
display(sample.groupby("block")["n_authors"].describe()[["count","mean","50%","max"]])

fig, ax = plt.subplots(figsize=(11, 6))
# clip at 20 authors: a few outliers (collaborations with hundreds of authors,
# typical of high-energy physics) would otherwise squash the scale.
sns.histplot(data=sample.assign(n=sample.n_authors.clip(upper=20)),
             x="n", hue="block", bins=20, multiple="dodge",
             palette=palette, ax=ax)
ax.set(xlabel="Authors per paper (clipped at 20)", ylabel="N. papers",
       title="Distribution of the number of authors per paper")
plt.tight_layout(); plt.savefig(f"{FIG}/05_authors_per_paper.png", bbox_inches="tight")
plt.show()
""")

# ── Findings ────────────────────────────────────────────────────────────────
md("""## 7. Key results

First the numbers (computed from the data), then the reading.""")
code("""# Compute the key numbers cited in the narrative, so the story rests on real
# values and not on impressions.
g = by_block_year
def cagr(series_year, series_val):
    v0, v1 = series_val.iloc[0], series_val.iloc[-1]
    y0, y1 = series_year.iloc[0], series_year.iloc[-1]
    return (v1/v0)**(1/(y1-y0)) - 1

for block in ["Physics", "CS / AI"]:
    d = g[g.block == block].sort_values("year")
    # start from the first year with count>0: some CS categories did not exist
    # in 1995, and a CAGR starting from zero would blow up (division by zero).
    d = d[d["count"] > 0]
    print(f"{block}: {d['count'].iloc[0]:,} ({d.year.iloc[0]}) -> "
          f"{d['count'].iloc[-1]:,} ({d.year.iloc[-1]})  | CAGR {cagr(d.year, d['count'])*100:.1f}%/year")

print("\\nCS/AI share:", f"{pivot['share_cs_ai'].iloc[0]*100:.1f}% ({pivot.index[0]})",
      "->", f"{pivot['share_cs_ai'].iloc[-1]*100:.1f}% ({pivot.index[-1]})")
print("Avg authors/paper:", sample.groupby('block')['n_authors'].mean().round(2).to_dict())
""")

md("""### The reading

1. **The crossover happened around 2018.** The CS/AI share of the total
   (physics + CS/AI) went from **2.8% in 1995 to 78.5% in 2025**, passing 50%
   in 2018. Over thirty years the center of gravity of arXiv shifted from
   physics to computer science/AI.

2. **It is not physics shrinking — it is CS/AI exploding *on top of* a physics
   that is still growing.** Physics went from ~8,900 to ~42,900 papers/year
   (CAGR **+5.4%/year**): healthy growth. But CS/AI went from ~250 to ~156,300
   papers/year (CAGR **+23.9%/year**): a pace on an entirely different scale.
   The §4 chart shows it vividly: the blue curve rises gently, the red one
   shoots up.

3. **Machine learning is the driver.** `cs.LG` alone grew **×18.5 in a decade**
   (2,490 papers in 2015 → 46,005 in 2025), flanked by computer vision
   (`cs.CV`) and NLP (`cs.CL`). It is the quantitative signature of the AI boom
   of the 2010s–2020s.

4. **CS/AI collaborations are no longer smaller than those in theoretical
   physics.** In the recent sample the median is 4 authors/paper for CS/AI
   against 3 for physics. *Mind the context*: I chose theoretical physics
   categories (hep-th, gr-qc…), which have small teams; the large experimental
   collaborations (hundreds of authors) live in archives I excluded. The
   comparison should be read as "theory vs CS/AI", not "all of physics vs
   CS/AI".
""")

# ── Limitations ─────────────────────────────────────────────────────────────
md("""## 8. Limitations and next steps

**Honest limitations of this analysis:**
- **Cross-listing**: `cat:X` includes cross-listed papers, so a paper can be
  counted in more than one category. The totals across blocks are therefore not
  an exact partition; they measure *activity per area*.
- **Sample for the collaborations**: the number of authors is estimated on a
  sample of recent papers, not on the whole corpus → it captures today, not the
  historical evolution of collaborations.
- **Selected categories**: 5 physics areas and 5 CS/AI areas, not the whole of
  arXiv (math, q-bio, econ, etc. are missing). I **deliberately excluded** broad
  archives like `astro-ph` and `cond-mat`: in 2009 arXiv split them into
  subcategories (`astro-ph.CO`, `cond-mat.*`…), so the "bare" category zeroes
  out from 2010 and would distort the trend. I chose physics categories that are
  stable over time — a concrete example of how **data taxonomy choices** affect
  the analysis.

**Natural next steps:**
- Replace the API counts with the full **Kaggle snapshot** (~2.7M papers) for
  per-paper analysis over the whole corpus, including the historical trend of
  authorship.
- Add text mining on titles/abstracts to track the spread of terms (e.g.
  *transformer*, *LLM*) over time.
""")

nb = new_notebook(cells=cells)
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3"}
nbf.write(nb, "notebooks/arxiv_pulse.ipynb")
print("wrote notebooks/arxiv_pulse.ipynb with", len(cells), "cells")
