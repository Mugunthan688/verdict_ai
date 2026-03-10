"""
config.py
──────────
Project-wide configuration for VERDICT AI Backend.

All settings are read from environment variables with safe defaults.
Import anywhere:
    from config import settings
    from config import settings as cfg
"""

from __future__ import annotations
import os
from pathlib import Path


# ══════════════════════════════════════════════════════════════════════════════
#  BASE PATHS
# ══════════════════════════════════════════════════════════════════════════════

# Absolute path to the backend/ directory (where this file lives)
BASE_DIR: Path = Path(__file__).resolve().parent

# Absolute path to the project root (verdict-ai/)
ROOT_DIR: Path = BASE_DIR.parent


# ══════════════════════════════════════════════════════════════════════════════
#  ENVIRONMENT
# ══════════════════════════════════════════════════════════════════════════════

APP_ENV:  str  = os.getenv("APP_ENV", "development")   # development | production | testing
DEBUG:    bool = APP_ENV != "production"


# ══════════════════════════════════════════════════════════════════════════════
#  APP METADATA
# ══════════════════════════════════════════════════════════════════════════════

APP_TITLE:       str = "VERDICT — AI Credit Forensics & Decision Engine"
APP_DESCRIPTION: str = (
    "VERDICT forensically verifies multi-source financial data, "
    "investigates like a detective, stress-tests like a risk officer, "
    "and delivers a Truth-Verified Credit Verdict in 10 minutes."
)
APP_VERSION:     str = "1.0.0"
DOCS_URL:        str = "/docs"
REDOC_URL:       str = "/redoc"


# ══════════════════════════════════════════════════════════════════════════════
#  SERVER
# ══════════════════════════════════════════════════════════════════════════════

HOST:    str = os.getenv("HOST", "0.0.0.0")
PORT:    int = int(os.getenv("PORT", "8000"))
RELOAD:  bool = DEBUG   # auto-reload only in dev


# ══════════════════════════════════════════════════════════════════════════════
#  CORS
# ══════════════════════════════════════════════════════════════════════════════

_raw_origins: str = os.getenv("ALLOWED_ORIGINS", "*")
ALLOWED_ORIGINS: list[str] = (
    ["*"] if _raw_origins.strip() == "*"
    else [o.strip() for o in _raw_origins.split(",") if o.strip()]
)
ALLOWED_METHODS:  list[str] = ["*"]
ALLOWED_HEADERS:  list[str] = ["*"]
ALLOW_CREDENTIALS: bool = True


# ══════════════════════════════════════════════════════════════════════════════
#  FILE UPLOAD
# ══════════════════════════════════════════════════════════════════════════════

# Folder where uploaded documents are temporarily stored
UPLOAD_FOLDER: Path = Path(os.getenv(
    "UPLOAD_FOLDER",
    str(BASE_DIR / "uploads")
))

# Allowed file extensions for upload (lowercase, no dot prefix needed in checks)
ALLOWED_EXTENSIONS: set[str] = {"pdf"}

# Allowed MIME types (mirrors ALLOWED_EXTENSIONS for HTTP content-type checks)
ALLOWED_MIME_TYPES: set[str] = {"application/pdf"}

# Maximum upload file size in bytes (default: 20 MB)
MAX_UPLOAD_SIZE_BYTES: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "20")) * 1024 * 1024

# Ensure upload folder exists at startup
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)


# ══════════════════════════════════════════════════════════════════════════════
#  OUTPUT / REPORTS
# ══════════════════════════════════════════════════════════════════════════════

# Folder where generated CAM reports and analysis JSONs are saved
OUTPUT_FOLDER: Path = Path(os.getenv(
    "OUTPUT_FOLDER",
    str(ROOT_DIR / "outputs")
))
OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)


# ══════════════════════════════════════════════════════════════════════════════
#  DATA FILES
# ══════════════════════════════════════════════════════════════════════════════

DATA_DIR: Path = BASE_DIR / "data"

SECTOR_BENCHMARKS_PATH: Path = DATA_DIR / "sector_benchmarks.json"
SAMPLE_INPUTS_PATH:     Path = DATA_DIR / "sample_inputs.json"


# ══════════════════════════════════════════════════════════════════════════════
#  AI / CLAUDE
# ══════════════════════════════════════════════════════════════════════════════

ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL:      str = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-20250514")
CLAUDE_MAX_TOKENS: int = int(os.getenv("CLAUDE_MAX_TOKENS", "1000"))


# ══════════════════════════════════════════════════════════════════════════════
#  ANALYSIS DEFAULTS
# ══════════════════════════════════════════════════════════════════════════════

# Default revenue shock % used in stress test when not supplied by caller
DEFAULT_REVENUE_SHOCK_PCT: float = float(os.getenv("DEFAULT_REVENUE_SHOCK_PCT", "20.0"))

# Assumed loan repayment tenure in years (used in cash flow adequacy calc)
DEFAULT_REPAYMENT_YEARS: int = int(os.getenv("DEFAULT_REPAYMENT_YEARS", "5"))

# Minimum CIBIL score threshold below which a hard-stop is triggered
CIBIL_HARD_STOP_THRESHOLD: int = int(os.getenv("CIBIL_HARD_STOP_THRESHOLD", "550"))

# Score thresholds for final verdict labels
VERDICT_STRONG_THRESHOLD:   int = int(os.getenv("VERDICT_STRONG_THRESHOLD",   "70"))
VERDICT_MODERATE_THRESHOLD: int = int(os.getenv("VERDICT_MODERATE_THRESHOLD", "45"))


# ══════════════════════════════════════════════════════════════════════════════
#  LOGGING
# ══════════════════════════════════════════════════════════════════════════════

LOG_LEVEL:  str = os.getenv("LOG_LEVEL", "DEBUG" if DEBUG else "INFO")
LOG_FORMAT: str = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
LOG_DATE_FORMAT: str = "%Y-%m-%d %H:%M:%S"


# ══════════════════════════════════════════════════════════════════════════════
#  HELPER FUNCTIONS
# ══════════════════════════════════════════════════════════════════════════════

def allowed_file(filename: str) -> bool:
    """
    Return True if the filename has an allowed extension.

    Usage
    -----
    from config import allowed_file
    if not allowed_file(file.filename):
        raise HTTPException(400, "Only PDF files are accepted.")
    """
    if not filename or "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[-1].lower()
    return ext in ALLOWED_EXTENSIONS


def allowed_mime(content_type: str) -> bool:
    """
    Return True if the MIME type is in ALLOWED_MIME_TYPES.

    Usage
    -----
    from config import allowed_mime
    if not allowed_mime(file.content_type):
        raise HTTPException(400, "Invalid file type.")
    """
    return content_type.strip().lower() in ALLOWED_MIME_TYPES


def load_sector_benchmarks() -> dict:
    """
    Load and return sector_benchmarks.json as a dict.
    Raises FileNotFoundError if the data file is missing.

    Usage
    -----
    from config import load_sector_benchmarks
    benchmarks = load_sector_benchmarks()
    threshold = benchmarks.get('manufacturing', benchmarks['default'])['ebitda_margin']['strong']
    """
    import json
    if not SECTOR_BENCHMARKS_PATH.exists():
        raise FileNotFoundError(
            f"sector_benchmarks.json not found at {SECTOR_BENCHMARKS_PATH}. "
            "Ensure data/ directory is present in the backend folder."
        )
    with open(SECTOR_BENCHMARKS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def get_benchmark(sector: str, benchmarks: dict | None = None) -> dict:
    """
    Return benchmark dict for a sector, falling back to 'default'.

    Usage
    -----
    from config import get_benchmark
    bench = get_benchmark('manufacturing')
    ebitda_strong = bench['ebitda_margin']['strong']
    """
    if benchmarks is None:
        benchmarks = load_sector_benchmarks()
    key = sector.strip().lower().replace(" ", "_").replace("-", "_")
    return benchmarks.get(key, benchmarks.get("default", {}))


# ══════════════════════════════════════════════════════════════════════════════
#  SETTINGS OBJECT  (optional convenience — import settings anywhere)
# ══════════════════════════════════════════════════════════════════════════════

class _Settings:
    """
    Dot-access wrapper around all config constants.

    Usage
    -----
    from config import settings
    print(settings.UPLOAD_FOLDER)
    print(settings.MAX_UPLOAD_SIZE_BYTES)
    """

    # Env / app
    APP_ENV                  = APP_ENV
    DEBUG                    = DEBUG
    APP_TITLE                = APP_TITLE
    APP_VERSION              = APP_VERSION

    # Server
    HOST                     = HOST
    PORT                     = PORT
    RELOAD                   = RELOAD

    # CORS
    ALLOWED_ORIGINS          = ALLOWED_ORIGINS
    ALLOWED_METHODS          = ALLOWED_METHODS
    ALLOWED_HEADERS          = ALLOWED_HEADERS
    ALLOW_CREDENTIALS        = ALLOW_CREDENTIALS

    # Paths
    BASE_DIR                 = BASE_DIR
    ROOT_DIR                 = ROOT_DIR
    UPLOAD_FOLDER            = UPLOAD_FOLDER
    OUTPUT_FOLDER            = OUTPUT_FOLDER
    DATA_DIR                 = DATA_DIR
    SECTOR_BENCHMARKS_PATH   = SECTOR_BENCHMARKS_PATH

    # Upload
    ALLOWED_EXTENSIONS       = ALLOWED_EXTENSIONS
    ALLOWED_MIME_TYPES       = ALLOWED_MIME_TYPES
    MAX_UPLOAD_SIZE_BYTES    = MAX_UPLOAD_SIZE_BYTES

    # AI
    ANTHROPIC_API_KEY        = ANTHROPIC_API_KEY
    CLAUDE_MODEL             = CLAUDE_MODEL
    CLAUDE_MAX_TOKENS        = CLAUDE_MAX_TOKENS

    # Analysis
    DEFAULT_REVENUE_SHOCK_PCT   = DEFAULT_REVENUE_SHOCK_PCT
    DEFAULT_REPAYMENT_YEARS     = DEFAULT_REPAYMENT_YEARS
    CIBIL_HARD_STOP_THRESHOLD   = CIBIL_HARD_STOP_THRESHOLD
    VERDICT_STRONG_THRESHOLD    = VERDICT_STRONG_THRESHOLD
    VERDICT_MODERATE_THRESHOLD  = VERDICT_MODERATE_THRESHOLD

    # Logging
    LOG_LEVEL                = LOG_LEVEL
    LOG_FORMAT               = LOG_FORMAT

    # Helpers
    allowed_file             = staticmethod(allowed_file)
    allowed_mime             = staticmethod(allowed_mime)
    load_sector_benchmarks   = staticmethod(load_sector_benchmarks)
    get_benchmark            = staticmethod(get_benchmark)

    def __repr__(self) -> str:
        return (
            f"<VerdictSettings env={self.APP_ENV} debug={self.DEBUG} "
            f"port={self.PORT} upload={self.UPLOAD_FOLDER}>"
        )


settings = _Settings()