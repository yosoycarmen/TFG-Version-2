import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from core.Models import Category
from core.Models import Thread
from core.Models import User
from core.Models import Post
from core.CleaningProcessingService import CleaningProcessingService



class ScrapingService:

    def __init__(self, url):
        self.url = url
        self.session = requests.Session()
        self.cache = {}
        self.urls_to_skip = [
            "https://diabetesforo.com/en/thread/3748/?page=2"
        ]




    def get_page_html(self, url: str) -> str:
        if url in self.urls_to_skip:
            print(f"Skipping URL: {url}")  # Imprime un mensaje para saber cuál se omite
            return ""
        if url in self.cache:
            return self.cache[url]
        try:
            response = self.session.get(url,  timeout=10)
            response.raise_for_status()
            html = response.text
            self.cache[url] = html
            return html
        except requests.RequestException as e:
            print(f"Error al obtener la página {url}: {e}")
            return ""

    def get_relative_url(self, url: str) -> str:
        html = self.get_page_html(url)
        soup = BeautifulSoup(html, 'lxml')

        # Extraer el enlace a las categorías
        categories_btn = soup.find('a', class_='btn btn-warning mx-2')
        categories_url = categories_btn.get('href')
        return categories_url

    def get_categories(self, url: str, progress_cb= None) -> list:
        done = 0
        html = self.get_page_html(url)
        soup = BeautifulSoup(html, 'lxml')
        category_links = soup.find_all('a', class_='card-link')
        categories = []
        for category in category_links:
            nombre = category.find('p').text
            nombre = CleaningProcessingService.clean_titles(nombre)
            vacio = category.find('p', class_='card-text')
            descripcion = vacio.find_next_sibling('p').text
            comments = category.find('span', class_='badge bg-info text-dark').text
            likes = category.find('span', class_='badge bg-success text-dark').text
            relative_url = category.get('href')
            category = Category(nombre, descripcion, comments, likes, urljoin(url, relative_url))
            categories.append(category)
            done += 1
            if progress_cb:
                progress_cb(done)

        return categories

    def get_threads(self, base_url: str) -> list:
        threads_list = []
        category_pages = self.pagination_url(base_url)
        for page in category_pages:
            print(f"Extrayendo threads de la página: {page}")
            html = self.get_page_html(page)
            soup = BeautifulSoup(html, 'lxml')
            threads_section = soup.find('div', class_='container my-5 px-0')
            threads = threads_section.find_all('div', class_='col-md-4 mb-4')
            for thread in threads:
                title = thread.find('p').text
                title = CleaningProcessingService.clean_titles(title)
                comments = thread.find('span', class_='badge bg-info text-dark').text
                likes = thread.find('span', class_='badge bg-warning text-dark').text
                thread_url = thread.find('a', class_='card-link').get('href')
                thread = Thread(title, comments, likes, urljoin(page, thread_url))
                threads_list.append(thread)
        return threads_list

    # pages = soup.find('a', class_='page-link', attrs={'aria-label': 'Next'})

    def pagination_url(self, first_url)-> list:
        current_page= first_url
        url_list = []
        i=0
        while current_page and i<60:
            html = self.get_page_html(current_page)
            soup = BeautifulSoup(html, 'lxml')
            url_extension = soup.find('a', class_='page-link', attrs={'aria-label': 'Next'})
            if not url_extension:
                break
            current_page = urljoin(first_url, url_extension.get('href'))
            url_list.append(current_page)
            i+=1
        return url_list


    def get_posts(self, base_thread_url: str) -> list:
        posts_list = []
        threads_pages = self.pagination_url(base_thread_url)

        for page in threads_pages:
            print(f"Extrayendo posts de la página: {page}")
            html = self.get_page_html(page)
            soup = BeautifulSoup(html, 'lxml')
            posts_section = soup.find('div', class_='post-list')
            if not posts_section:
                break

            posts = posts_section.find_all('div', class_='post-item mb-3')
            if not posts:
                break

            for idx, post in enumerate(posts):
                id_value = post.get('id')
                post_id = id_value.replace('post-', '') if id_value else ""

                top_section = post.find('div', class_='d-flex justify-content-between align-items-center mb-3')
                date_time = top_section.find('small').get_text(strip=True) if top_section and top_section.find(
                    'small') else ""

                content_section = post.find('div', class_='post-content mb-3')
                post_content_tags = content_section.find_all('p') if content_section else []
                content = [p.get_text(strip=True) for p in post_content_tags]

                cleaning_processing_service = CleaningProcessingService(content, date_time)
                timestamp = cleaning_processing_service.single_timestamp()

                c_likes = post.find('button', class_='btn btn-outline-primary likePostBtn btn-sm')
                likes_tag = c_likes.find('span') if c_likes else None
                try:
                    likes = int(likes_tag.get_text(strip=True)) if likes_tag else 0
                except ValueError:
                    likes = 0

                user_link = top_section.find('a') if top_section else None
                user_url = user_link.get('href') if user_link else ""
                user = User(urljoin(base_thread_url, user_url))

                is_main = True if (page == threads_pages[0] and idx == 0) else False

                post_obj = Post(post_id, timestamp, user, content, likes)
                post_obj.is_main = is_main
                posts_list.append(post_obj)


        return posts_list
