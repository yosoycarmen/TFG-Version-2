"""Tools for training the TensorFlow classifier without Streamlit."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Tuple

import numpy as np
import pandas as pd
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from tensorflow.keras import Sequential
from tensorflow.keras.layers import Embedding, GlobalMaxPooling1D, LSTM, Dense
from tensorflow.keras.preprocessing.sequence import pad_sequences
from tensorflow.keras.preprocessing.text import Tokenizer


@dataclass
class TrainingResult:
    model: Sequential
    history: dict
    label_map: dict[int, str]
    metrics: dict[str, float]
    confusion: np.ndarray


class TrainClassifierController:
    def __init__(self, posts_path: str | Path = "data/labelled_posts.csv") -> None:
        self.posts_path = Path(posts_path)
        self.max_tokens = 10000
        self.max_len = 300
        self.tokenizer = Tokenizer(num_words=self.max_tokens, oov_token="<UNK>")

    def set_posts_path(self, path: str | Path) -> None:
        self.posts_path = Path(path)

    # ── dataset helpers ────────────────────────────────────────────────────
    def _load_dataset(self) -> pd.DataFrame:
        if not self.posts_path.exists():
            raise FileNotFoundError(f"No se encontró el fichero {self.posts_path}")
        df = pd.read_csv(self.posts_path)
        missing = {"text", "main_cat"} - set(df.columns)
        if missing:
            raise ValueError(f"Faltan columnas en el dataset: {sorted(missing)}")
        df["text"] = df["text"].fillna("")
        return df

    def _prepare_sequences(self, texts: pd.Series) -> np.ndarray:
        corpus = texts.astype(str).tolist()
        self.tokenizer.fit_on_texts(corpus)
        sequences = self.tokenizer.texts_to_sequences(corpus)
        return pad_sequences(sequences, padding="post", maxlen=self.max_len)

    def _encode_labels(self, labels: pd.Series) -> Tuple[np.ndarray, dict[int, str]]:
        cats = sorted(labels.unique())
        label_to_idx = {label: idx for idx, label in enumerate(cats)}
        idx_to_label = {idx: label for label, idx in label_to_idx.items()}
        encoded = labels.map(label_to_idx).to_numpy()
        return encoded, idx_to_label

    # ── training API ───────────────────────────────────────────────────────
    def build_model(self, num_classes: int) -> Sequential:
        model = Sequential(
            [
                Embedding(self.max_tokens, 128, input_length=self.max_len),
                LSTM(96, return_sequences=True),
                GlobalMaxPooling1D(),
                Dense(64, activation="relu"),
                Dense(num_classes, activation="softmax"),
            ]
        )
        model.compile(optimizer="adam", loss="sparse_categorical_crossentropy", metrics=["accuracy"])
        return model

    def train(self, epochs: int = 5, batch_size: int = 32) -> TrainingResult:
        df = self._load_dataset()
        sequences = self._prepare_sequences(df["text"])
        labels, idx_to_label = self._encode_labels(df["main_cat"])

        x_train, x_test, y_train, y_test = train_test_split(
            sequences,
            labels,
            test_size=0.2,
            random_state=42,
            stratify=labels if len(set(labels)) > 1 else None,
        )

        model = self.build_model(num_classes=len(idx_to_label))
        history_obj = model.fit(x_train, y_train, epochs=epochs, batch_size=batch_size, validation_split=0.1)
        history = {"accuracy": history_obj.history.get("accuracy", []), "loss": history_obj.history.get("loss", [])}

        loss, accuracy = model.evaluate(x_test, y_test, verbose=0)
        preds = model.predict(x_test, verbose=0).argmax(axis=1)
        conf = confusion_matrix(y_test, preds, labels=sorted(idx_to_label))
        report = classification_report(y_test, preds, output_dict=True, zero_division=0)
        metrics = {
            "test_loss": float(loss),
            "test_accuracy": float(accuracy),
            "macro_f1": float(report["macro avg"]["f1-score"]),
        }

        return TrainingResult(model=model, history=history, label_map=idx_to_label, metrics=metrics, confusion=conf)
