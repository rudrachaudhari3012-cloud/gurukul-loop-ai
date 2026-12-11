from pathlib import Path
from PIL import Image

BASE_DIR = Path(__file__).resolve().parent
FAVICON_PATH = BASE_DIR / "assets" / "favicon.png"


def get_favicon():
    """Return PIL Image of favicon.png if present, else fallback emoji."""
    if FAVICON_PATH.exists():
        return Image.open(FAVICON_PATH)
    return "🎓"
