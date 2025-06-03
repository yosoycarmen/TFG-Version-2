import streamlit as st
import pandas as pd
from core.TrainClassifierController import TrainClassifierController

st.title("🤖 Train TensorFlow model")

LABELLED_PATH = "data/labelled.csv"

if st.button("Train now", type="primary"):
    tcc = TrainClassifierController()
    tcc.set_posts_path(LABELLED_PATH)
    with st.spinner("Training…"):
        model, history, cm_fig = tcc.train_streamlit()
    st.success("Model trained! 🎉")

    # ── metrics ────────────────────────────────────────────
    st.subheader("Accuracy per epoch")
    st.line_chart(history.history["accuracy"])

    st.subheader("Confusion matrix (test set)")
    st.pyplot(cm_fig)