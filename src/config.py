from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_RAW_DIR = PROJECT_ROOT / "data" / "raw"
DATA_PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
OUTPUT_CHARTS_DIR = PROJECT_ROOT / "outputs" / "charts"
OUTPUT_TABLES_DIR = PROJECT_ROOT / "outputs" / "tables"

DEFAULT_RAW_DATA_FILE = DATA_RAW_DIR / "synthetic_poll_data.csv"
DEFAULT_CLEAN_DATA_FILE = DATA_PROCESSED_DIR / "clean_poll_data.csv"
DEFAULT_INSIGHTS_FILE = OUTPUT_TABLES_DIR / "summary_insights.txt"

DEFAULT_NUM_RESPONSES = 1500
DEFAULT_NUM_DAYS = 30
RANDOM_SEED = 42
