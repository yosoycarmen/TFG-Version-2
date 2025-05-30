import nltk
import pandas as pd
import unicodedata
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
import re

nltk.download('punkt_tab')
nltk.download('stopwords')



class CleaningProcessingService:


    def __init__(self, text_list, date_time= None):
        self.tokens = None
        self.text_list= text_list
        self.stop_words = set(stopwords.words('spanish'))
        self.date_time = date_time

    @staticmethod
    def clean_titles(title):
        emoji_pattern = re.compile(
            "["
            u"\U0001F600-\U0001F64F"  # Emoticonos
            u"\U0001F300-\U0001F5FF"  # Símbolos y pictogramas
            u"\U0001F680-\U0001F6FF"  # Transporte y mapas
            u"\U0001F700-\U0001F77F"  # Símbolos adicionales
            u"\U0001F780-\U0001F7FF"  # Otro bloque de símbolos
            u"\U0001F800-\U0001F8FF"  # Otro bloque de símbolos
            u"\U0001F900-\U0001F9FF"  # Otro bloque de símbolos
            u"\U0001FA00-\U0001FA6F"  # Otro bloque de símbolos
            u"\U0001FA70-\U0001FAFF"  # Otro bloque de símbolos
            u"\U00002702-\U000027B0"  # Otros caracteres especiales
            u"\U000024C2-\U0001F251"  # Otros caracteres especiales
            "]+", flags=re.UNICODE
        )

        return emoji_pattern.sub("", title)




    def clean_text(self):

        cleaned_tokens = []

        for text in self.text_list:
            # Convertir a minúsculas
            text = text.lower()

            # Eliminar tildes: separar caracteres base y marcas diacríticas, y descartar las marcas
            text = unicodedata.normalize('NFKD', text)
            text = "".join([c for c in text if not unicodedata.combining(c)])

            text = re.sub(r"[^a-z0-9\s-]", "", text)

            # Tokenizar usando NLTK
            tokens = word_tokenize(text)

            # Agregar los tokens limpios a la lista final
            cleaned_tokens.extend(tokens)
            self.tokens = cleaned_tokens


        return " ".join(cleaned_tokens)

    def single_timestamp(self):
        return pd.to_datetime(self.date_time)



    def processed_text(self):
        # Filtrar tokens: eliminar stopwords
        filtered_tokens = [token for token in self.tokens if token not in self.stop_words]

        # Unir los tokens en un solo string separado por espacios
        return " ".join(filtered_tokens)
