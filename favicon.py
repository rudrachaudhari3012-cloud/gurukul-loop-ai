"""
AB SCHOOL LOOP AI — browser favicon configuration.

Keep this file in the same folder as app.py.
The icon file should be at: assets/favicon.png
"""

from pathlib import Path
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
FAVICON_PATH = BASE_DIR / "assets" / "favicon.png"


def set_page_config():
    """Configure the Streamlit page with the AB SCHOOL LOOP AI favicon."""
    st.set_page_config(
        page_title="AB SCHOOL LOOP AI",
        page_icon=str(FAVICON_PATH) if FAVICON_PATH.exists() else "🎓",
        layout="wide",
        initial_sidebar_state="expanded",
    )
