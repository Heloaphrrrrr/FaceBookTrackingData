from __future__ import annotations

import re
import unicodedata


URL_RE = re.compile(r"(https?://\S+|www\.\S+)", re.IGNORECASE)
EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b", re.IGNORECASE)
PHONE_RE = re.compile(r"(?<!\w)(?:\+?84|0)(?:[\s.-]?\d){8,10}(?!\w)")
MENTION_RE = re.compile(r"(?<!\w)@[\w.]+", re.UNICODE)
HASHTAG_RE = re.compile(r"(?<!\w)#([\w_]+)", re.UNICODE)
WHITESPACE_RE = re.compile(r"\s+")
PUNCT_RE = re.compile(r"[^\w\s]", re.UNICODE)


POSITIVE_EMOJIS = {
    "😀",
    "😃",
    "😄",
    "😁",
    "🙂",
    "😊",
    "😍",
    "🥰",
    "😘",
    "👍",
    "❤",
    "❤️",
    "♥",
}

NEGATIVE_EMOJIS = {
    "😞",
    "😟",
    "😢",
    "😭",
    "😡",
    "😠",
    "😤",
    "👎",
    "💔",
}

SLANG_MAP = {
    "k": "khong",
    "ko": "khong",
    "kh": "khong",
    "khg": "khong",
    "hong": "khong",
    "hok": "khong",
    "dc": "duoc",
    "đc": "duoc",
    "được": "duoc",
    "sp": "san pham",
    "spham": "san pham",
    "shoppe": "shopee",
    "ib": "inbox",
    "inb": "inbox",
    "rep": "phan hoi",
    "tl": "tra loi",
    "mn": "moi nguoi",
    "mng": "moi nguoi",
    "mik": "minh",
    "mk": "minh",
    "vs": "voi",
    "v": "vay",
    "ntn": "nhu the nao",
    "j": "gi",
    "ok": "on",
    "oke": "on",
}


def normalize_unicode(text: str) -> str:
    """Normalize Vietnamese text into composed Unicode form."""
    return unicodedata.normalize("NFC", text)


def replace_sensitive_tokens(text: str) -> str:
    text = URL_RE.sub(" url_token ", text)
    text = EMAIL_RE.sub(" email_token ", text)
    text = PHONE_RE.sub(" phone_token ", text)
    text = MENTION_RE.sub(" mention_token ", text)
    text = HASHTAG_RE.sub(r" \1 ", text)
    return text


def replace_emojis(text: str) -> str:
    for emoji in POSITIVE_EMOJIS:
        text = text.replace(emoji, " emoji_positive ")
    for emoji in NEGATIVE_EMOJIS:
        text = text.replace(emoji, " emoji_negative ")
    return text


def normalize_slang(text: str) -> str:
    tokens = text.split()
    normalized_tokens: list[str] = []

    for token in tokens:
        normalized_tokens.extend(SLANG_MAP.get(token, token).split())

    return " ".join(normalized_tokens)


def collapse_whitespace(text: str) -> str:
    return WHITESPACE_RE.sub(" ", text).strip()


def clean_text(text: str | None, mode: str = "tfidf") -> str:
    """Clean Vietnamese social media text for baseline NLP models.

    `tfidf` removes punctuation more aggressively.
    `transformer` keeps punctuation and sentence shape after replacing noisy tokens.
    """
    if not text:
        return ""
    if mode not in {"tfidf", "transformer"}:
        raise ValueError("mode must be either 'tfidf' or 'transformer'")

    cleaned = normalize_unicode(str(text))
    cleaned = cleaned.replace("\ufeff", " ")
    cleaned = replace_sensitive_tokens(cleaned)
    cleaned = replace_emojis(cleaned)
    cleaned = cleaned.lower()

    if mode == "tfidf":
        cleaned = PUNCT_RE.sub(" ", cleaned)
        cleaned = collapse_whitespace(cleaned)
        cleaned = normalize_slang(cleaned)
        return collapse_whitespace(cleaned)

    cleaned = collapse_whitespace(cleaned)
    return normalize_slang(cleaned)
