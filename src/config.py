"""Shared paths and constants for the retail analytics pipeline."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = PROJECT_ROOT / "data" / "raw"
DATA_PROCESSED = PROJECT_ROOT / "data" / "processed"
DATA_MARTS = PROJECT_ROOT / "data" / "marts"
DB_PATH = PROJECT_ROOT / "db" / "retail.duckdb"
SQL_DIR = PROJECT_ROOT / "sql"
REPORTS_DIR = PROJECT_ROOT / "reports"

for folder in (DATA_RAW, DATA_PROCESSED, DATA_MARTS, DB_PATH.parent, REPORTS_DIR):
    folder.mkdir(parents=True, exist_ok=True)

# UCI Machine Learning Repository: Online Retail II (real transactions from a
# UK-based online giftware retailer, 01/12/2009 - 09/12/2011).
DATASET_URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
DATASET_PAGE = "https://archive.ics.uci.edu/dataset/502/online+retail+ii"
RAW_XLSX = DATA_RAW / "online_retail_II.xlsx"

# Stock codes that are not merchandise: postage, manual adjustments, bank
# charges, samples and other service lines. Kept as a constant so the exclusion
# rule is explicit and easy to audit.
NON_PRODUCT_CODES = {
    "POST", "D", "M", "C2", "DOT", "PAD", "S", "AMAZONFEE", "BANK CHARGES",
    "B", "CRUK", "TEST001", "TEST002", "ADJUST", "ADJUST2", "SP1002", "GIFT",
    "gift_0001_20", "gift_0001_40", "gift_0001_50", "gift_0001_30",
    "gift_0001_10", "gift_0001_80", "DCGS0003", "DCGS0004", "DCGS0005",
    "DCGS0006", "DCGS0007", "DCGS0008", "DCGS0009", "DCGS0010", "DCGS0011",
    "DCGS0012", "DCGS0013", "DCGS0014", "DCGS0015", "DCGS0016", "DCGS0017",
    "DCGS0018", "DCGSSBOY", "DCGSSGIRL", "DCGS0069", "DCGS0070", "DCGS0071",
    "DCGS0072", "DCGS0073", "DCGS0074", "DCGS0075", "DCGS0076", "DCGS0077",
    "DCGS0078", "DCGS0079", "DCGS0080", "DCGS0081", "DCGS0082",
}
