"""Command line entry point replacing the Streamlit UI."""
from __future__ import annotations

import argparse
from pathlib import Path

from forum_ml.labelling.workflow import LabellingConfig, label_posts
from forum_ml.scraping.controller import ScrapingController
from forum_ml.training.controller import TrainClassifierController


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Herramientas para el proyecto Forum-ML")
    sub = parser.add_subparsers(dest="command", required=True)

    scrape = sub.add_parser("scrape", help="Extrae los datos del foro")
    scrape.add_argument("base_url", nargs="?", default="https://diabetesforo.com/en/", help="URL base del foro")
    scrape.add_argument("--keep", action="store_true", help="No sobrescribir los CSV existentes")

    label = sub.add_parser("label", help="Etiqueta ejemplos manualmente")
    label.add_argument("annotator", help="Identificador del anotador")
    label.add_argument("--batch-size", type=int, default=100, help="Tamaño del lote estratificado")

    train = sub.add_parser("train", help="Entrena el clasificador TensorFlow")
    train.add_argument("--data", default="data/labelled_posts.csv", help="Ruta al CSV etiquetado")
    train.add_argument("--epochs", type=int, default=5, help="Número de épocas")
    train.add_argument("--batch-size", type=int, default=32, help="Tamaño del batch de entrenamiento")
    train.add_argument("--save-model", type=Path, help="Ruta opcional donde guardar el modelo entrenado")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == "scrape":
        controller = ScrapingController(args.base_url, overwrite=not args.keep)
        controller.run_with_console_progress()
        return 0

    if args.command == "label":
        cfg = LabellingConfig(batch_size=args.batch_size)
        labelled = label_posts(args.annotator, cfg)
        print(f"Total anotado en la sesión: {labelled}")
        return 0

    if args.command == "train":
        controller = TrainClassifierController(args.data)
        result = controller.train(epochs=args.epochs, batch_size=args.batch_size)
        print("Métricas de evaluación:")
        for key, value in result.metrics.items():
            print(f"  {key}: {value:.4f}")
        if args.save_model:
            args.save_model.parent.mkdir(parents=True, exist_ok=True)
            result.model.save(args.save_model)
            print(f"Modelo guardado en {args.save_model}")
        return 0

    parser.error("Comando no reconocido")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
