import nltk
import pandas as pd
import unicodedata
from nltk.corpus import stopwords
import re
import string
import tensorflow as tf
from tensorflow.keras.preprocessing.text import Tokenizer
from tensorflow.keras.preprocessing.sequence import pad_sequences


def remove_punctuation(text):
    table = str.maketrans('', '', string.punctuation)
    return text.translate(table)


def remove_stopwords(text):
    words = text.split()
    return ' '.join([word for word in words if word not in stopwords])


def clean_text(text):
    text = text.lower()  # Convert to lowercase
    text = remove_stopwords(text)
    text = remove_punctuation(text)
    return text


def tokenize(text)-> list:
    tokenizer = Tokenizer(num_words=10000, oov_token="<OOV>")
    tokenizer.fit_on_texts(text)
    sequences = tokenizer.texts_to_sequences(text)
    max_sequence_length = 300
    padded_sequences = pad_sequences(sequences, padding='post', maxlen=max_sequence_length)
    return padded_sequences


class CleaningProcessingService:
    stopwords = ["a", "about", "above", "yourselves", "you", "the", "and", "is", "on", "it"]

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

    @staticmethod
    def clean_tokenize_content(content):
        clean_text(content)
        tokenize(content)






