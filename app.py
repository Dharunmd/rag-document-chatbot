"""Run with: streamlit run app.py."""
import streamlit as st

from config import APP_NAME
from src.ui import render

st.set_page_config(page_title=APP_NAME, page_icon="📄", layout="wide")
render()
