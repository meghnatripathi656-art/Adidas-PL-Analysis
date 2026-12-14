"""adidas P&L: cleaning + reconciliation (SYNTHETIC classroom data).
Run in the same folder as the two source files."""
import glob, re
import numpy as np, pandas as pd

XLSX = glob.glob("*Bloomberg_Extract*.xlsx") or glob.glob("../uploads/*Bloomberg_Extract*.xlsx")
CSV = glob.glob("*RAW_EXPORT*.csv") or glob.glob("../uploads/*RAW_EXPORT*.csv")
YEARS = list(range(2016, 2024))

def to_number(x):
    """'13,117.2' -> 13117.2 ; '(91.0)' -> -91.0 ; '48.6%' -> 0.486 ; '—' -> 0 ; '#N/A N/A' -> NaN"""
    if x is None or (isinstance(x, float) and np.isnan(x)): return np.nan
    s = str(x).strip()
    if s in ("", "#N/A N/A", "NM"): return np.nan
    if s == "—": return 0.0                      # nil / not reported
    neg = s.startswith("(") and s.endswith(")")
    pct = s.endswith("%")
    s = s.strip("()%").replace(",", "")
    v = float(s)
    if pct: v /= 100
    return -v if neg else v

# ---------- 1. Income statement ----------
raw = pd.read_csv(CSV[0], header=None, dtype=str, keep_default_na=False)
start = raw.index[raw[0].str.strip() == "Revenue"][0]
end = raw.index[raw[0].str.startswith("Source:")][0]
body = raw.iloc[start:end].copy()
body[0] = body[0].str.strip().str.replace(r"\s+", " ", regex=True)
body = body[(body[0] != "") & (body[2].str.strip() != "")]
dups = body[body.duplicated(subset=[0] + list(range(2, 10)), keep="first")]
print("Duplicate rows removed:", list(dups[0]))
body = body.drop(dups.index)
body = body[~body[0].str.contains("Growth|Margin|Tax Rate")]   # ratios are recalculated

wide = pd.DataFrame({y: body[i + 2] for i, y in enumerate(YEARS)})
wide.index = body[0].values
raw_text = wide.copy()
wide = wide.apply(lambda col: col.map(to_number))

# Canonical names
names = {"GROSS PROFIT": "Gross Profit", "OPERATING PROFIT (EBIT)": "Operating Profit (EBIT)",
         "NET INCOME FROM CONTINUING OPERATIONS": "Net Income from Continuing Operations",
         "NET INCOME": "Net Income",
         "NET INCOME ATTRIBUTABLE TO SHAREHOLDERS": "Net Income Attributable to Shareholders"}
wide = wide.rename(index=names); raw_text = raw_text.rename(index=names)

# Unit correction: FY2019 E-commerce was extracted in EUR thousands
implied = wide.loc["Total Net Sales", 2019] - wide.loc["Wholesale", 2019] - wide.loc["Own Retail", 2019]
assert abs(wide.loc["E-commerce", 2019] / 1000 - implied) < 0.05
wide.loc["E-commerce", 2019] /= 1000

# ---------- 2. Reconciliation ----------
z = wide.fillna(0)
checks = {
 "Channels = Total Net Sales": z.loc[["Wholesale","Own Retail","E-commerce"]].sum() - z.loc["Total Net Sales"],
 "Sales + COGS = Gross Profit": z.loc["Total Net Sales"] + z.loc["Cost of Sales"] - z.loc["Gross Profit"],
 "EBIT build-up": z.loc[["Gross Profit","Royalty and Commission Income","Other Operating Income","Total Other Operating Exp."]].sum() - z.loc["Operating Profit (EBIT)"],
 "NI = Continuing + Discontinued": z.loc["Net Income from Continuing Operations"] + z.loc["Gains/(Losses) from Discontinued Ops, net of tax"] - z.loc["Net Income"],
 "Diluted EPS = NI shareholders / shares": z.loc["Net Income Attributable to Shareholders"] / z.loc["Wtd. Avg Shares - Diluted (mn)"] - z.loc["Diluted EPS"],
}
for name, diff in checks.items():
    tol = 0.011 if "EPS" in name else 0.15
    bad = diff[diff.abs() > tol].round(2)
    print(f"{name}: {'PASS' if bad.empty else 'FAIL ' + str(bad.to_dict())}")

# ---------- 3. Dictionary and tidy export ----------
dic = pd.read_excel(XLSX[0], sheet_name="LOOKUP TABLES", header=None).iloc[4:30, :4]
dic.columns = ["code", "line_item", "group", "sign"]
extra = {"Distribution & Selling Expenses": "IS_DIST*",
         "Less: Net Income Attrib. to Non-controlling Interests": "IS_NCI*"}
dic["code"] = dic["code"].fillna(dic["line_item"].map(extra))
tidy = (wide.rename_axis("line_item").reset_index()
            .melt(id_vars="line_item", var_name="fiscal_year", value_name="value")
            .merge(dic, on="line_item", how="left"))
txt = raw_text.rename_axis("line_item").reset_index().melt(id_vars="line_item", var_name="fiscal_year", value_name="raw")
tidy = tidy.merge(txt, on=["line_item", "fiscal_year"])
tidy["status"] = np.select([tidy.raw.str.strip() == "—", tidy.raw.str.strip() == "#N/A N/A"],
                           ["nil/not reported", "not available"], "reported")
tidy.loc[(tidy.line_item == "E-commerce") & (tidy.fiscal_year == 2019), "status"] = "corrected (thousands to millions)"
tidy["unit"] = np.select([tidy.line_item.str.contains("EPS|DPS|Dividend"), tidy.line_item.str.contains("Shares")],
                         ["EUR per share", "mn shares"], "EUR mn")
tidy["group"] = tidy["group"].fillna("Share data")

# ---------- 4. Segments, products, brands, employees ----------
def block(sheet, labels_from, labels_to):
    d = pd.read_excel(XLSX[0], sheet_name=sheet, header=None, dtype=str, keep_default_na=False)
    d = d.iloc[labels_from - 1:labels_to]
    out = pd.DataFrame({y: d[i + 2].map(to_number).values for i, y in enumerate(YEARS)}, index=d[0].str.strip().values)
    return out[~out.index.duplicated()]

product = block("REV BY SEGMENT", 7, 10)
brand = block("REV BY SEGMENT", 14, 15)
geo = pd.concat([block("REV BY GEO", 7, 13), block("REV BY GEO", 16, 22)]).rename(index={"Russia/CIS": "Emerging Markets"})
geo = geo.groupby(level=0, sort=False).sum()
emp = block("OPEX DETAIL", 20, 20); emp.index = ["Employees"]
for label, t in [("Product", product), ("Brand", brand), ("Segment", geo)]:
    gap = (t.sum() - wide.loc["Total Net Sales"]).round(1)
    print(f"{label} foots to net sales: {'PASS' if (gap.abs() <= 0.15).all() else gap[gap.abs() > 0.15].to_dict()}")

def long(t, dim):
    return t.rename_axis("member").reset_index().melt(id_vars="member", var_name="fiscal_year", value_name="value").assign(dimension=dim)

tidy[["fiscal_year","code","line_item","group","sign","unit","value","status"]].to_csv("clean_pl_long.csv", index=False)
channel = wide.loc[["Wholesale","Own Retail","E-commerce"]]
pd.concat([long(product,"Product"), long(brand,"Brand"), long(channel,"Channel"), long(geo,"Segment"), long(emp,"Employees")]).to_csv("clean_revenue_mix_long.csv", index=False)
print("Saved clean_pl_long.csv and clean_revenue_mix_long.csv")
