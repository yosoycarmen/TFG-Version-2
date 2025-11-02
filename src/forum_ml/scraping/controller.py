"""High level orchestration for scraping forum content."""
from __future__ import annotations

from pathlib import Path
from typing import Callable, Optional
from urllib.parse import urljoin
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock

import pandas as pd

from forum_ml.scraping.service import ScrapingService


ProgressCallback = Callable[[int], None]


class ScrapingController:
    """Coordinate the scraping workflow and persist CSV artefacts.

    The controller exposes a thin wrapper around :class:`ScrapingService`
    providing fan-out with thread pools and CSV persistence helpers.  It keeps
    the public surface minimal so that other entrypoints (CLI, notebooks, etc.)
    can plug their own progress-reporting callbacks.
    """

    DATA_DIR = Path("data")
    FILES = {
        "posts": DATA_DIR / "posts_dataset.csv",
        "categories": DATA_DIR / "categories.csv",
        "threads": DATA_DIR / "threads.csv",
    }

    def __init__(self, base_url: str, overwrite: bool = True) -> None:
        self._lock = Lock()
        self.overwrite = overwrite
        self.base_url = base_url
        self.scrapping_service = ScrapingService(base_url)
        rel = self.scrapping_service.get_relative_url(self.base_url)
        self.categories_url = urljoin(base_url, rel)

        self.lista_categorias = []
        self.threads_data: list[dict] = []
        self.posts_data: list[dict] = []
        self.category_data: list[dict] = []

    # ── helpers ──────────────────────────────────────────────────────────────
    def _get_threads(self, progress: ProgressCallback) -> None:
        with ThreadPoolExecutor(max_workers=10) as executor:
            done_thr = 0
            future_to_category = {
                executor.submit(self.scrapping_service.get_threads, category.url): category
                for category in self.lista_categorias
            }
            for future in as_completed(future_to_category):
                category = future_to_category[future]
                try:
                    threads = future.result()
                    done_thr += len(threads)
                    progress(done_thr)
                    future_to_category[future].threads = threads
                except Exception as exc:  # pragma: no cover - defensive
                    print(f"Error obteniendo threads para la categoría {category.name}: {exc}")
                    continue
                for thread in threads:
                    thread.category = category
                    thread.posts = []
                    thread.users = []
                    self.threads_data.append(
                        {
                            "name": thread.title,
                            "comments": thread.comments,
                            "likes": thread.likes,
                            "category": thread.category,
                            "url": thread.url,
                        }
                    )
                category.threads.extend(threads)

    def _get_posts_and_users(self, progress: ProgressCallback) -> None:
        with ThreadPoolExecutor(max_workers=10) as executor:
            done_post = 0
            future_to_thread = {}
            for category in self.lista_categorias:
                for thread in category.threads:
                    future = executor.submit(self.scrapping_service.get_posts, thread.url)
                    future_to_thread[future] = thread
            for future in as_completed(future_to_thread):
                thread = future_to_thread[future]
                try:
                    posts = future.result()
                    done_post += len(posts)
                    progress(done_post)
                    future_to_thread[future].posts = posts
                except Exception as exc:  # pragma: no cover - defensive
                    print(f"Error obteniendo posts para thread {thread.url}: {exc}")
                    continue
                thread.posts.extend(posts)
                for post in posts:
                    post.thread = thread
                    post.category = thread.category
                    if post.user not in thread.users:
                        thread.users.append(post.user)

                    self.posts_data.append(
                        {
                            "timestamp": post.timestamp,
                            "likes": post.likes,
                            "category": post.category.name,
                            "thread": post.thread.title,
                            "content": post.content,
                        }
                    )

    def _write_csv(self, df: pd.DataFrame, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        if self.overwrite and path.exists():
            path.unlink()
        df.to_csv(path, index=False)

    # ── public API ───────────────────────────────────────────────────────────
    def create_datasets(self) -> Path:
        self._write_csv(pd.DataFrame(self.posts_data), self.FILES["posts"])
        self._write_csv(pd.DataFrame(self.category_data), self.FILES["categories"])
        self._write_csv(pd.DataFrame(self.threads_data), self.FILES["threads"])
        print("CSV creados/actualizados en carpeta 'data/'")
        return self.FILES["posts"]

    def run_scraping(
        self,
        cb_cat: Optional[ProgressCallback] = None,
        cb_thr: Optional[ProgressCallback] = None,
        cb_post: Optional[ProgressCallback] = None,
    ) -> Path:
        noop = lambda *_: None
        cb_cat = cb_cat or noop
        cb_thr = cb_thr or noop
        cb_post = cb_post or noop

        self.lista_categorias = self.scrapping_service.get_categories(self.categories_url, cb_cat)
        for category in self.lista_categorias:
            self.category_data.append(
                {
                    "name": category.name,
                    "description": category.description,
                    "comments": category.comments,
                    "likes": category.likes,
                    "url": category.url,
                }
            )
            category.threads = []

        self._get_threads(cb_thr)
        self._get_posts_and_users(cb_post)
        return self.create_datasets()

    def run_with_console_progress(self) -> Path:
        """Run scraping while printing simple console progress updates."""

        def printer(label: str) -> ProgressCallback:
            last = {"value": -1}

            def inner(value: int) -> None:
                if value != last["value"]:
                    print(f"{label}: {value}")
                    last["value"] = value

            return inner

        return self.run_scraping(printer("Categorías"), printer("Threads"), printer("Posts"))
