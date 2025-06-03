from pathlib import Path
import numpy as np

import pandas as pd
import time
import streamlit as st


DEFAULT_MAIN_CATS = [
    'Diabetes Management',
    'Technology',
    'Others'
]
DEFAULT_SUB_CATS = {
    'Diabetes Management': [
        'Glucose Control', 'Insulin Use', 'Exercise', 'Nutrition',
        'Emotional Health', 'Health Complications'
    ],
    'Technology': [
        'Glucose Sensors', 'Insulin Pumps', 'Mobile Apps',
        'Devices', 'Access Barriers'
    ],
    'Others': [
        'Post Replies', 'Other Topics', 'Type 2 Diabetes'
    ]
}
raw_path = Path("data/posts_dataset.csv")
pool_path= Path("data/pool_unlabelled.csv")
labelled_path = Path("data/labelled_posts.csv")
main_cats= DEFAULT_MAIN_CATS
sub_cats= DEFAULT_SUB_CATS
batch_size= 100
seed: int= 42

st.title("🏷️ Human‑in‑the‑loop labelling")
st.write("This is the labeling page for the posts. "
         "The post you are going to label are later going to be used to train the model.")

def _init_files() -> None:
    if not pool_path.exists():
        raw = pd.read_csv(raw_path)
        if "post_id" not in raw.columns:
            raw.insert(0, "post_id", np.arange(1, len(raw) + 1))
            raw.to_csv(pool_path, index=False)
    if not labelled_path.exists():
        cols = ["post_id", "text", "orig_cat",
                "main_cat", "sub_cat",
                "annotator_id", "seconds_spent"]
        pd.DataFrame(columns=cols).to_csv(labelled_path, index=False)



    
def _load_pool() -> pd.DataFrame:
    return pd.read_csv(pool_path)

def _load_labelled() -> pd.DataFrame:
    return pd.read_csv(labelled_path)

def _save_pool(df: pd.DataFrame) -> None:
    df.to_csv(pool_path, index=False)
    
def _append_labelled(rows: list[dict]) -> None:
    labelled = _load_labelled()
    labelled = pd.concat([labelled, pd.DataFrame(rows)], ignore_index=True)
    labelled.to_csv(labelled_path, index=False)
    
def _stratified_sample(df: pd.DataFrame) -> pd.DataFrame:
    np.random.seed(seed)
    share = batch_size / len(df)
    parts = []
    for _, grp in df.groupby("category"):
        n = max(1, int(round(len(grp) * share)))
        parts.append(grp.sample(n))
    return pd.concat(parts).sample(frac=1).reset_index(drop=True)

def _annotate_batch(batch: pd.DataFrame, annot: str) -> None:
    st.session_state.setdefault("done_rows", [])
    for idx, row in batch.iterrows():
        st.markdown(f"### Post ID: {row.post_id}")
        st.text_area("Content", row.content, height=120, disabled=True, key=f"txt{idx}")

        main_key = f"main{idx}"
        sub_key = f"sub{idx}"
        timer_key = f"t{idx}"

        main_choice = st.selectbox("Main", main_cats, key=main_key)
        sub_choice = st.selectbox("Sub", sub_cats[main_choice], key=sub_key)

        if timer_key not in st.session_state:
            st.session_state[timer_key] = time.time()

        if st.button("Save", key=f"btn{idx}"):
            seconds = int(time.time() - st.session_state[timer_key])
            st.session_state.done_rows.append({
                "post_id": row.post_id,
                "text": row.content,
                "orig_cat": row.category,
                "main_cat": main_choice,
                "sub_cat": sub_choice,
                "annotator_id": annot,
                "seconds_spent": seconds
            })
            st.success("Saved!")
def run(annot) -> None:
    st.title("Type‑1 Diabetes Forum Labeller")

    pool = _load_pool()
    if pool.empty:
        st.info("No posts left to label – pool is empty!")
        st.stop()

    batch = _stratified_sample(pool)
    _annotate_batch(batch, annot)

    if st.sidebar.button("Commit batch to CSV"):
        done = st.session_state.get("done_rows", [])
        if not done:
            st.sidebar.warning("No rows labelled yet.")
            return

        # persist new labels
        _append_labelled(done)

        # prune pool
        pool = pool[~pool.post_id.isin([r["post_id"] for r in done])]
        _save_pool(pool)

        st.session_state.done_rows.clear()
        st.sidebar.success(f"Committed {len(done)} rows; {len(pool)} remain in pool.")
        st.rerun()

st.session_state.setdefault("labelling_started", False)
annotator = st.sidebar.text_input("Annotator ID")
if not st.session_state.labelling_started:
    if raw_path.exists():
        if st.button("Start labelling",
                     disabled=not annotator,
                     type="primary"):
            _init_files()
            st.session_state.labelling_started = True
            st.rerun()
    else:
        st.warning("There are no posts to label – run the Scraper first.")
else:
    run(annotator)