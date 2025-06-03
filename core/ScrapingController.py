from pathlib import Path

from core.ScrapingService import ScrapingService
from urllib.parse import urljoin
from concurrent.futures import ThreadPoolExecutor, as_completed
import pandas as pd
from threading import Lock


class ScrapingController:
    DATA_DIR = Path("data")  # ← carpeta común
    FILES = {
        "posts": DATA_DIR / "posts_dataset.csv",
        "categories": DATA_DIR / "categories.csv",
        "threads": DATA_DIR / "threads.csv",
    }

    def __init__(self, base_url, overwrite: bool = True):
        self._lock = Lock()
        self.overwrite = overwrite
        self.path = None
        self.base_url = base_url
        self.scrapping_service = ScrapingService(base_url)
        self.categories_url = urljoin(base_url, self.scrapping_service.get_relative_url(self.base_url))
        self.lista_categorias =None
        self.threads_data = []
        self.posts_data = []
        self.category_data= []



    def get_threads(self, progress):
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
                except Exception as e:
                    print(f"Error obteniendo threads para la categoría {category.name}: {e}")
                    continue
                for thread in threads:
                    thread.category = category
                    thread.posts = []
                    thread.users = []
                    self.threads_data.append({
                        "name": thread.title,
                        "comments": thread.comments,
                        "likes": thread.likes,
                        "category": thread.category,
                        "url": thread.url
                    })
                category.threads.extend(threads)


    def get_posts_and_users(self, progress):
        with ThreadPoolExecutor(max_workers=10) as executor:
            done_post = 0
            future_to_thread = {}
            # Encolar todas las tareas: para cada thread se solicita get_posts.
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
                except Exception as e:
                    print(f"Error obteniendo posts para thread {thread.url}: {e}")
                    continue
                thread.posts.extend(posts)
                for post in posts:
                    post.thread = thread
                    post.category = thread.category
                    if post.user not in thread.users:
                        thread.users.append(post.user)

                    self.posts_data.append({
                        "timestamp": post.timestamp,
                        "likes": post.likes,
                        "category": post.category.name,
                        "thread": post.thread.title,
                        "content": post.content
                        })

    def _write_csv(self, df: pd.DataFrame, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)

        if self.overwrite and path.exists():
            path.unlink()

        df.to_csv(path, index=False)

    def create_datasets(self) -> Path:
        self._write_csv(pd.DataFrame(self.posts_data), self.FILES["posts"])
        self._write_csv(pd.DataFrame(self.category_data), self.FILES["categories"])
        self._write_csv(pd.DataFrame(self.threads_data), self.FILES["threads"])

        print("CSV creados/actualizados en carpeta 'data/'")
        return self.FILES["posts"]

    def run_scraping(self, cb_cat, cb_thr, cb_post):
        self.lista_categorias = self.scrapping_service.get_categories(self.categories_url, cb_cat)
        for n, category in enumerate(self.lista_categorias, start=1):
            self.category_data.append({
                "name": category.name,
                "description": category.description,
                "comments": category.comments,
                "likes": category.likes,
                "url": category.url
            })

            category.threads = []
        self.get_threads(cb_thr)
        self.get_posts_and_users(cb_post)
        self.path = self.create_datasets()
        return self.path

