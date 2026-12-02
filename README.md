<div align="center">

# 📊 Nifty 100 Company Health Scorecard

**Turns 14 years of raw financial statements into one 0–100 health score and an A–D grade for every Nifty 100 company.**

*Built during my Data Analyst internship at **Bluestock Fintech** (Jun – Aug 2026)*

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-ETL-150458?logo=pandas&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-4_tables-003B57?logo=sqlite&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-5_page_dashboard-FF4B4B?logo=streamlit&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-charts-3F4F75?logo=plotly&logoColor=white)
![Tests](https://img.shields.io/badge/pytest-32_passing-0A9EDC?logo=pytest&logoColor=white)

<!-- LIVE DEMO: replace the line below with your deployed Streamlit URL -->
**🔗 Live demo:** *coming soon*

<img src="docs/screenshots/01_overview.png" width="900" alt="Dashboard overview: grade distribution and top 10 healthiest companies"/>

</div>

---

## 🎯 The problem

An investor comparing 92 large companies faces **thousands of numbers**: sales, profit, debt and equity for up to 14 years each, spread across messy Excel exports with five different date formats.

This project condenses all of that into **one explainable score per company**, and shows exactly how each score was calculated.

| | |
|---|---|
| **Companies scored** | 92 (Nifty 100 constituents with data) |
| **Raw rows cleaned** | 1,276 profit-and-loss + 1,312 balance-sheet rows |
| **Health measures** | 5 financial ratios, 0–20 points each |
| **Output** | 0–100 score · A–D grade · confidence flag · interactive dashboard · Excel report |
| **Quality gate** | 32 automated pytest tests |

---

## ⚙️ How it works

```mermaid
flowchart LR
    A[("📁 4 Excel files<br/>companies · sectors<br/>P&L · balance sheet")] --> B["🧹 loader.py<br/>Extract · Clean · Load"]
    B --> C[("🗄️ SQLite<br/>scorecard.db")]
    C --> D["📐 metrics.py<br/>5 financial ratios"]
    D --> E["🏅 scoring.py<br/>0–100 score · A–D grade"]
    E --> F["🔎 screener.py<br/>filters · sector summary"]
    F --> G["📊 Streamlit dashboard<br/>5 pages"]
    E --> H["📑 Excel report"]
    style C fill:#003B57,color:#fff
    style G fill:#FF4B4B,color:#fff
```

| Step | File | What it does |
|---|---|---|
| 1 | `src/loader.py` | Reads 4 Excel files, standardises 5 year formats, removes junk rows (TTM, unknown companies, duplicates), loads to SQLite |
| 2 | `src/metrics.py` | Calculates ROE, Net Margin, Debt/Equity, 3-yr Sales CAGR and 3-yr Profit CAGR |
| 3 | `src/scoring.py` | Converts each metric to 0–20 points, totals a 0–100 score, assigns grade A–D and a confidence level |
| 4 | `src/screener.py` | Filters by sector, grade, ROE, debt and growth; builds sector summaries |
| 5 | `app.py` | 5-page dashboard: Overview · Company Report Card · Screener · Sector Comparison · Methodology |

All thresholds live in [`src/config.py`](src/config.py), so an analyst can change the scoring rules **without touching any logic**.

<details>
<summary><b>🏗️ Full five-layer system architecture</b></summary>
<br/>
<img src="docs/diagrams/01_system_architecture.png" width="700" alt="Five-layer system architecture"/>
</details>

---

## 🏅 The scoring engine

Each metric earns points by the first band it reaches. Missing metrics are **skipped, not counted as zero**, so a company is never punished for a gap in the data.

| Metric | 20 pts | 15 pts | 10 pts | 5 pts |
|---|---|---|---|---|
| Return on Equity (%) | ≥ 25 | ≥ 18 | ≥ 12 | ≥ 8 |
| Net Profit Margin (%) | ≥ 25 | ≥ 15 | ≥ 10 | ≥ 5 |
| Sales Growth, 3-yr CAGR (%) | ≥ 25 | ≥ 15 | ≥ 10 | ≥ 5 |
| Profit Growth, 3-yr CAGR (%) | ≥ 30 | ≥ 20 | ≥ 10 | ≥ 0 |
| Debt to Equity (x), lower is better | ≤ 0.1 | ≤ 0.5 | ≤ 1.0 | ≤ 2.0 |

```mermaid
flowchart TD
    S([Start]) --> L{{"For each of the 5 metrics"}}
    L --> Q{"Value missing, or Debt/Equity<br/>for a Financials company?"}
    Q -- Yes --> K["Skip (not counted as zero)"]
    Q -- No --> B["Award points of first band reached<br/>earned += pts · possible += 20"]
    K --> N{"More metrics?"}
    B --> N
    N -- Yes --> L
    N -- No --> SC["score = earned ÷ possible × 100<br/>A ≥ 75 · B ≥ 55 · C ≥ 40 · else D"]
    SC --> C{"≥ 4 metrics scored?"}
    C -- Yes --> H["Confidence: High"]
    C -- No --> W["Confidence: Low"]
```

### Results (latest fiscal year)

| Grade | Companies | Meaning |
|---|---|---|
| 🟢 **A** | 31 | Excellent: strong on almost every measure |
| 🔵 **B** | 35 | Good: healthy with one or two weak spots |
| 🟠 **C** | 16 | Average: mixed signals |
| 🔴 **D** | 10 | Weak: several red flags |

---

## 🧹 Data-quality issues found and handled

Real financial data is messy. These are the problems the pipeline detects and fixes:

| Issue in the raw data | How it was handled |
|---|---|
| Five year formats (`Mar 2024`, `Mar-13`, `2019`, `Mar 2016 9m`, `TTM`) | One parser converts all to `YYYY-MM`; TTM dropped |
| 91 P&L rows for companies outside the Nifty 100 | Dropped |
| Duplicate company-year rows | First occurrence kept |
| BEL and HAL show ROE above 3,000% (units mismatch) | ROE above 150% treated as a data error, not scored |
| SBIN has no balance sheet | Scored on available measures, flagged **Low confidence** |
| Banks carry high debt by design | Not scored on Debt to Equity |

---

## 📸 Dashboard tour

| Company Report Card | Screener |
|---|---|
| <img src="docs/screenshots/02_company_report_card.png" alt="Company report card"/> | <img src="docs/screenshots/03_screener.png" alt="Screener"/> |
| **Sector Comparison** | **Methodology** |
| <img src="docs/screenshots/04_sector_comparison.png" alt="Sector comparison"/> | <img src="docs/screenshots/05_methodology.png" alt="Methodology"/> |

---

## 🚀 Run it locally

```bash
git clone https://github.com/pranavsahu99s/nifty100-health-scorecard.git
cd nifty100-health-scorecard
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python main.py          # builds data/scorecard.db and output/health_scorecard.xlsx
streamlit run app.py    # dashboard at http://localhost:8501
pytest -v               # 32 tests
```

<img src="docs/screenshots/terminal_pytest.png" width="700" alt="32 tests passing"/>

---

## 🗂️ Project structure

```
nifty100-health-scorecard/
├── app.py                 # Streamlit dashboard (5 pages)
├── main.py                # Pipeline entry point: ETL → metrics → scoring → Excel
├── src/
│   ├── config.py          # Paths + every scoring threshold
│   ├── loader.py          # Extract, clean, load to SQLite
│   ├── metrics.py         # Financial ratios
│   ├── scoring.py         # 0–100 score, grade, confidence
│   ├── screener.py        # Filters and sector summaries
│   └── schema.sql         # 4 tables with primary/foreign keys
├── tests/                 # 32 pytest tests (parsing, cleaning, scoring, dashboard pages)
├── data/raw/              # Source Excel exports
└── docs/
    ├── diagrams/          # 11 Mermaid diagrams: architecture, DFD, ER, flowcharts, sequence, Gantt
    └── screenshots/
```

<details>
<summary><b>📐 All design diagrams (DFD, ER, sequence, use-case, Gantt)</b></summary>
<br/>

| ER diagram | DFD Level 1 |
|---|---|
| <img src="docs/diagrams/04_er_diagram.png" alt="ER diagram"/> | <img src="docs/diagrams/03_dfd_level1.png" alt="DFD level 1"/> |
| **Data-cleaning flowchart** | **Pipeline sequence** |
| <img src="docs/diagrams/05_flowchart_data_cleaning.png" alt="Data cleaning flowchart"/> | <img src="docs/diagrams/07_sequence_pipeline.png" alt="Pipeline sequence diagram"/> |

Sources for every diagram are in [`docs/diagrams/src/`](docs/diagrams/src/) and re-render with `./docs/diagrams/render.sh`.
</details>

---

## 🛠️ Tech stack

**Python** · **pandas** (ETL) · **SQLite** (storage, SQL) · **Streamlit** + **Plotly** (dashboard) · **openpyxl** (Excel report) · **pytest** (testing) · **Mermaid** (design docs)

---

<div align="center">

Built by **[Pranav Sahu](https://github.com/pranavsahu99s)** · Data Analyst Intern, Bluestock Fintech

*Scores are a rule-based screening aid built for learning, not investment advice.*

</div>
