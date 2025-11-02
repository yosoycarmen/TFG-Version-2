"""Command line helpers for human-in-the-loop labelling."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable
import ast

import numpy as np
import pandas as pd

DEFAULT_MAIN_CATS = [
    "Diabetes Management",
    "Technology",
    "Others",
]
DEFAULT_SUB_CATS = {
    "Diabetes Management": [
        "Glucose Control",
        "Insulin Use",
        "Exercise",
        "Nutrition",
        "Emotional Health",
        "Health Complications",
    ],
    "Technology": [
        "Glucose Sensors",
        "Insulin Pumps",
        "Mobile Apps",
        "Devices",
        "Access Barriers",
    ],
    "Others": [
        "Post Replies",
        "Other Topics",
        "Type 2 Diabetes",
    ],
}


@dataclass
class LabellingConfig:
    data_dir: Path = Path("data")
    raw_path: Path = Path("data/posts_dataset.csv")
    pool_path: Path = Path("data/pool_unlabelled.csv")
    labelled_path: Path = Path("data/labelled_posts.csv")
    main_cats: Iterable[str] = tuple(DEFAULT_MAIN_CATS)
    sub_cats: dict[str, list[str]] = DEFAULT_SUB_CATS
    batch_size: int = 100
    seed: int = 42

    def ensure_files(self) -> None:
        pool_path = self.pool_path
        labelled_path = self.labelled_path
        if not pool_path.exists():
            raw = pd.read_csv(self.raw_path)
            if "post_id" not in raw.columns:
                raw.insert(0, "post_id", np.arange(1, len(raw) + 1))
            raw.to_csv(pool_path, index=False)
        if not labelled_path.exists():
            cols = [
                "post_id",
                "text",
                "orig_cat",
                "main_cat",
                "sub_cat",
                "annotator_id",
                "seconds_spent",
            ]
            pd.DataFrame(columns=cols).to_csv(labelled_path, index=False)


def _load_pool(cfg: LabellingConfig) -> pd.DataFrame:
    return pd.read_csv(cfg.pool_path)


def _load_labelled(cfg: LabellingConfig) -> pd.DataFrame:
    return pd.read_csv(cfg.labelled_path)


def _save_pool(cfg: LabellingConfig, df: pd.DataFrame) -> None:
    df.to_csv(cfg.pool_path, index=False)


def _append_labelled(cfg: LabellingConfig, rows: list[dict]) -> None:
    labelled = _load_labelled(cfg)
    labelled = pd.concat([labelled, pd.DataFrame(rows)], ignore_index=True)
    labelled.to_csv(cfg.labelled_path, index=False)


def _stratified_sample(cfg: LabellingConfig, df: pd.DataFrame) -> pd.DataFrame:
    np.random.seed(cfg.seed)
    share = cfg.batch_size / len(df)
    parts = []
    for _, grp in df.groupby("category"):
        n = max(1, int(round(len(grp) * share)))
        parts.append(grp.sample(n))
    return pd.concat(parts).sample(frac=1).reset_index(drop=True)


def _prompt_choice(prompt: str, options: list[str]) -> int | None:
    print(prompt)
    for idx, option in enumerate(options, start=1):
        print(f"  {idx}. {option}")
    while True:
        raw = input("Selecciona una opción (o escribe 'q' para salir): ").strip()
        if not raw:
            print("Entrada vacía, inténtalo de nuevo.")
            continue
        if raw.lower() in {"q", "quit", "exit"}:
            return None
        if raw.isdigit():
            choice = int(raw)
            if 1 <= choice <= len(options):
                return choice - 1
        print("Valor no válido, prueba otra vez.")


def label_posts(annotator: str, cfg: LabellingConfig | None = None) -> int:
    """Interactively label a batch of posts via the console."""
    if not annotator:
        raise ValueError("Annotator ID is required")

    cfg = cfg or LabellingConfig()
    cfg.ensure_files()

    pool = _load_pool(cfg)
    if pool.empty:
        print("No hay posts para etiquetar – el pool está vacío.")
        return 0

    batch = _stratified_sample(cfg, pool)
    records: list[dict] = []

    for row in batch.itertuples():
        print("=" * 80)
        print(f"Post ID: {row.post_id}  |  Categoría original: {row.category}")
        value = row.content
        if isinstance(value, str):
            try:
                parsed = ast.literal_eval(value)
            except (ValueError, SyntaxError):
                parsed = value
            if isinstance(parsed, list):
                body_lines = [str(p) for p in parsed]
            else:
                body_lines = str(parsed).split("\n")
        else:
            body_lines = [str(value)]
        for paragraph in body_lines:
            print(paragraph)
        print("-" * 80)

        main_idx = _prompt_choice("Categoría principal", list(cfg.main_cats))
        if main_idx is None:
            print("Interacción cancelada; no se guardarán cambios.")
            break
        main_choice = list(cfg.main_cats)[main_idx]

        sub_options = cfg.sub_cats[main_choice]
        sub_idx = _prompt_choice("Subcategoría", sub_options)
        if sub_idx is None:
            print("Interacción cancelada; no se guardarán cambios.")
            break
        sub_choice = sub_options[sub_idx]

        records.append(
            {
                "post_id": row.post_id,
                "text": row.content,
                "orig_cat": row.category,
                "main_cat": main_choice,
                "sub_cat": sub_choice,
                "annotator_id": annotator,
                "seconds_spent": 0,
            }
        )

    if not records:
        return 0

    print(f"Se guardarán {len(records)} anotaciones. Confirmar? [s/N]")
    confirm = input().strip().lower()
    if confirm != "s":
        print("No se realizaron cambios.")
        return 0

    _append_labelled(cfg, records)
    labelled_ids = {r["post_id"] for r in records}
    pool = pool[~pool.post_id.isin(labelled_ids)]
    _save_pool(cfg, pool)
    print(f"Guardadas {len(records)} anotaciones. Quedan {len(pool)} posts en el pool.")
    return len(records)
