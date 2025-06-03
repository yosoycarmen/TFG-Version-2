import os
from pathlib import Path

import streamlit as st
from core.ScrapingController import ScrapingController


st.title("📥 Scrape forum")

BASE_URL = "https://diabetesforo.com/en/"
DATA_DIR = Path("data")


CSV_FILES = {
    Path(DATA_DIR / "categories.csv"),
    Path(DATA_DIR / "threads.csv"),
    Path(DATA_DIR / "posts_dataset.csv"),
}




existing = [p for p in CSV_FILES if  p.is_file()]
def start_scraping():
    cat_box = st.status("Categories …", state="running", expanded=False)
    thr_box = st.status("Threads …", state="running", expanded=False)
    post_box = st.status("Posts …", state="running", expanded=False)
    counts = {"cat": 0, "thr": 0, "post": 0}

    def cb(kind):
        def inner(n):
            counts[kind] = n
            match kind:
                case "cat":
                    cat_box.update(label=f"{n} categories")
                case "thr":
                    thr_box.update(label=f"{n} threads")
                case "post":
                    post_box.update(label=f"{n} posts")

        return inner
    controller = ScrapingController(BASE_URL)

    with st.status("Scraping in progress…", expanded=True):
        controller.run_scraping(cb("cat"), cb("thr"), cb("post"))
        cat_box.update(state="complete")
        thr_box.update(state="complete")
        post_box.update(state="complete")
        st.success(f"Done! posts scraped ✔️")
        st.balloons()
    st.rerun()

if existing:
    st.warning(f"{len(existing)} existing CSV file(s) detected:")
    for p in existing:
        st.markdown(f"• `{p.name}`")
    st.warning("You can also go directly to post labelling with the existing files.")

    col1, col2 = st.columns(2)

    if col1.button("🗑️ Delete CSV files", key="del_csv"):
        for p in existing:
            os.remove(p)
        st.toast("Successfully deleted CSV files 👍")
        st.rerun()

    if col2.button("Run and overwrite", key="overwrite"):
        start_scraping()
else:
    if st.button("Start scrape", type="primary", key="start_scrape"):
        start_scraping()