"""Step 1 of the pipeline: clean the text and guess its script/language.

Rules:
- Treat every message as untrusted text. We never open links or run anything in it.
- Cleaning is conservative: we only fix broken characters and extra spaces.
"""
import re
import unicodedata

MAX_CHARS = 2000

_TAMIL = re.compile(r"[\u0B80-\u0BFF]")   # Tamil Unicode block
_LATIN = re.compile(r"[A-Za-z]")

# Common romanized-Tamil words. Used only as a hint to tell Tanglish from English.
TANGLISH_MARKERS = {
    "pannunga", "panunga", "pannalena", "panna", "irukku", "iruku", "ungal", "unga",
    "ungalukku", "udanae", "udane", "vendaam", "vendam", "sollunga", "solunga",
    "kattunga", "katunga", "anuppunga", "anupunga", "aagum", "agum", "aagirukku",
    "illa", "naan", "neenga", "innaiku", "naalai", "ippove", "pannitu", "mudinjuchu",
    "aayiduchu", "nandri", "thevai", "inge", "indha", "idhu", "oru", "vandha",
}


def clean_text(text):
    """Return a safe, tidy version of the message. Raise ValueError if unusable."""
    if not isinstance(text, str):
        raise ValueError("Message must be text.")
    # Drop characters that cannot be encoded (broken Unicode), then normalize.
    text = text.encode("utf-8", "ignore").decode("utf-8")
    text = unicodedata.normalize("NFC", text)
    text = re.sub(r"\s+", " ", text)                                   # tabs/newlines/extra spaces
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Cc")  # control characters
    text = text.strip()
    if not text:
        raise ValueError("Message is empty.")
    if len(text) > MAX_CHARS:
        raise ValueError(f"Message is too long (maximum {MAX_CHARS} characters).")
    return text


def detect_script(text):
    """Guess the writing style. This is a hint, not a guarantee."""
    tamil = len(_TAMIL.findall(text))
    latin = len(_LATIN.findall(text))
    if tamil + latin == 0:
        return {"language_guess": "Unknown", "supported": False,
                "note": "No Tamil or English letters found, so the result may be unreliable."}
    ratio = tamil / (tamil + latin)
    if ratio >= 0.6:
        return {"language_guess": "Tamil", "supported": True, "note": ""}
    if ratio > 0.05:
        return {"language_guess": "Mixed Tamil and English", "supported": True,
                "note": "Mixed-script message. The model saw some mixed text, but fewer examples."}
    words = set(re.findall(r"[a-z]+", text.lower()))
    if len(words & TANGLISH_MARKERS) >= 2:
        return {"language_guess": "Tanglish", "supported": True, "note": ""}
    return {"language_guess": "English", "supported": False,
            "note": "This model was trained on Tamil and Tanglish. English results may be unreliable."}
