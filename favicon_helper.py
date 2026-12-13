from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
FAVICON_PATH = BASE_DIR / "favicon.png"


def get_favicon():
    """Return favicon.png path string if it exists, else fallback emoji."""
    if FAVICON_PATH.exists() and FAVICON_PATH.is_file():
        return str(FAVICON_PATH)
    return "🎓"
