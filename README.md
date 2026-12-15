# 📊 Adidas AG P&L Analysis (FY2016–FY2023)

Analysis of the adidas AG (ADS GY) profit and loss statement using **Python, Excel and Power BI**.

> ⚠️ **Note:** This is a learning project. The data is **synthetic** and does not show actual adidas results.

## 🎯 Objective
Clean a raw Bloomberg-style extract, study eight years of performance, and present the findings through a dashboard and a CFO memo.

## 🔍 Key Findings
- Net sales fell **4.8%** in FY2023, but operating profit fell about **70%**.
- Operating margin dropped from **13.8%** (FY2019) to **1.5%** (FY2023).
- Gross margin fell **5.2 points**, from 52.0% to 46.8%.
- Operating expenses grew faster than sales (index 124.9 against 111.1, FY2016 = 100).
- E-commerce grew from 6.0% to 17.5% of net sales.
- Greater China fell **EUR 1,607mn** between FY2021 and FY2023.

## 🛠️ Tools
| Tool | Used for |
|---|---|
| Python (pandas, NumPy) | Cleaning, unit correction, reconciliation checks |
| Excel | Lookup-driven Master P&L, ratios, charts, summary |
| Power BI | Interactive dashboard with DAX measures and slicers |

## 📁 Project Files
| File | Description |
|---|---|
| `adidas_cleaning.py` | Cleans the raw data and runs reconciliation checks |
| `clean_pl_long.csv` | Cleaned P&L in long format |
| `clean_revenue_mix_long.csv` | Cleaned segment, product, brand and channel data |
| `adidas_PL_model.xlsx` | Excel model (INDEX-MATCH lookups, ratios, checks, charts) |
| `adidas dashboard.pbix` | Power BI dashboard |

