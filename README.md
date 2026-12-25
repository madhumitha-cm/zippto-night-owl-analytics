# Zippto Night Owl Analytics

### India AI Open – Round 2 | Data Analyst (Build)

**Developed by:** G. Madhumitha

## Project Overview

Zippto Night Owl Analytics is an end-to-end data analytics project designed to evaluate the operational performance, customer behaviour and financial viability of Zippto's night delivery service.

The project analyses approximately 340,000 raw order records across 16 weeks and four Indian cities: Bengaluru, Mumbai, Hyderabad and Gurugram.

## Business Objectives

- Clean and validate raw transactional data.
- Evaluate night delivery profitability.
- Answer 12 business questions using SQL.
- Analyse the effectiveness of the free-delivery experiment.
- Identify potential daytime demand cannibalisation.
- Forecast night delivery performance.
- Provide actionable recommendations to management.

## Technologies Used

- Python
- Pandas and NumPy
- DuckDB and SQL
- SciPy
- Scikit-learn
- Matplotlib and Plotly
- Streamlit
- Git and GitHub

## Key Findings

| Metric | Result |
|---|---:|
| Cleaned delivered orders | 316,981 |
| Night order share since launch | 16.89% |
| Night average order value | ₹475.08 |
| Day average order value | ₹575.30 |
| Night on-time delivery | 80.31% |
| Day on-time delivery | 66.58% |
| Night contribution margin per order | −₹21.52 |
| Day contribution margin per order | ₹97.17 |
| Night repeat rate | 85.72% |
| Free-delivery order frequency lift | 14.85% |
| Least profitable night delivery city | Hyderabad |
| Forecast four-week contribution loss | ₹3,24,202.78 |
| Weekly break-even order volume | 5,225 |

## Business Recommendation

Discontinue blanket free-delivery incentives and adopt a selective, profitability-focused night delivery strategy.

Prioritise Bengaluru for further optimisation while reviewing operating costs and service coverage in Hyderabad and Gurugram.

## Dashboard Features

- Interactive city, week and hour-band filters
- Business KPI visualisation
- Weekly order trends
- City-level GMV analysis
- Unit economics analysis
- Experiment performance analysis
- Order-level drill-down
- Ask Your Data question-answering assistant

## Additional Analysis

### Daytime Behaviour

Daytime orders increased by approximately 0.79% after launch. The experiment's difference-in-differences analysis found no statistically significant effect of the free-delivery incentive on daytime demand.

### Four-Week Forecast

The moving-average model predicts 14,324 night orders over the next four weeks, with an estimated contribution loss of ₹3.24 lakh under unchanged operating conditions.

### Ask Your Data

A rule-based natural-language assistant provides answers grounded in calculated analytical results without requiring an external AI API.

## Project Structure

- `data/raw/` — Original dataset
- `data/cleaned/` — Processed datasets
- `scripts/` — Data processing and analysis
- `sql/` — Business question queries
- `outputs/` — Analytical results and charts
- `reports/` — CFO memo and AI judgment documentation
- `app.py` — Streamlit dashboard
- `chatbot.py` — Ask Your Data assistant
- `requirements.txt` — Python dependencies

## How to Run

Install the required dependencies:

`pip install -r requirements.txt`

Run the analytical scripts in numerical order from 01 to 07 with the supplied competition dataset placed in `data/raw/`.

Launch the dashboard:

`python -m streamlit run app.py`

## Limitations

- Forecasting uses eight weeks of post-launch night delivery data.
- Forecasts assume stable operating costs and customer behaviour.
- The chatbot supports predefined business question categories.
- The experiment estimates the effect of free delivery rather than the causal effect of launching night delivery itself.

## Author

G. Madhumitha

B.Tech – Computer Science and Engineering

KL University

Developed for India AI Open – Round 2.