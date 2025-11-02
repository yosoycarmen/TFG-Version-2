"""Utilities for cleaning and tokenising text."""
import re
import string

from tensorflow.keras.preprocessing.sequence import pad_sequences
from tensorflow.keras.preprocessing.text import Tokenizer


def remove_punctuation(text: str) -> str:
    table = str.maketrans("", "", string.punctuation)
    return text.translate(table)


DEFAULT_STOPWORDS = {"a", "about", "above", "yourselves", "you", "the", "and", "is", "on", "it"}


def remove_stopwords(text: str) -> str:
    words = text.split()
    return " ".join([word for word in words if word.lower() not in DEFAULT_STOPWORDS])


def clean_text(text: str) -> str:
    text = text.lower()
    text = remove_stopwords(text)
    text = remove_punctuation(text)
    return text


def tokenize(text: list[str]) -> list[list[int]]:
    tokenizer = Tokenizer(num_words=10000, oov_token="<OOV>")
    tokenizer.fit_on_texts(text)
    sequences = tokenizer.texts_to_sequences(text)
    max_sequence_length = 300
    padded_sequences = pad_sequences(sequences, padding="post", maxlen=max_sequence_length)
    return padded_sequences


class CleaningProcessingService:
    stopwords = sorted(DEFAULT_STOPWORDS)

    @staticmethod
    def clean_titles(title: str) -> str:
        emoji_pattern = re.compile(
            "["
            u"\U0001F600-\U0001F64F"
            u"\U0001F300-\U0001F5FF"
            u"\U0001F680-\U0001F6FF"
            u"\U0001F700-\U0001F77F"
            u"\U0001F780-\U0001F7FF"
            u"\U0001F800-\U0001F8FF"
            u"\U0001F900-\U0001F9FF"
            u"\U0001FA00-\U0001FA6F"
            u"\U0001FA70-\U0001FAFF"
            u"\U00002702-\U000027B0"
            u"\U000024C2-\U0001F251"
            "]+",
            flags=re.UNICODE,
        )
        return emoji_pattern.sub("", title)

    @staticmethod
    def clean_tokenize_content(content: str) -> None:
        clean_text(content)
        tokenize(content)
