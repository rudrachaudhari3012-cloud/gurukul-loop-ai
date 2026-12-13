
"""
AB SCHOOL LOOP AI — Browser Favicon Configuration
"""

from pathlib import Path
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
FAVICON_PATH = BASE_DIR / "assets" / "favicon.png"


def set_page_config():
    """Set AB SCHOOL LOOP AI browser favicon."""

    st.set_page_config(
        page_title="AB SCHOOL LOOP AI",
        page_icon=str(FAVICON_PATH),
        layout="wide",
        initial_sidebar_state="expanded",
    )
