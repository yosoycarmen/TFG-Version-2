import streamlit as st

st.set_page_config(
    page_title="Forum‑ML Workbench",
    page_icon="🛠️",
    layout="wide",
)

st.write(
    """
    ## Forum‑ML Workbench

    Use the sidebar to pick an action:
    1. **Scrape** the forum
    2. **Label** a random sample
    3. **Train** the classifier
    """
)
