"""Step 2 of the pipeline: run the model and combine it with the warning signals."""
from pathlib import Path

import joblib

from .preprocess import clean_text, detect_script
from .signals import find_signals

MODEL_VERSION = "v3"
MODEL_PATH = Path(__file__).resolve().parents[1] / "models" / "arannet_model_v3.joblib"

# Provisional thresholds. They were chosen by hand, not tuned or calibrated.
SCAM_HIGH = 0.70   # at or above: likely scam
SCAM_LOW = 0.30    # at or below: likely legitimate; in between: not sure

VERDICT_TEXT = {
    "likely_scam": "Likely a scam",
    "likely_legitimate": "Likely legitimate (not a guarantee)",
    "unsure": "Not sure. Be careful.",
}
SAFETY_ADVICE = ("Never share OTPs, PINs or passwords. Do not tap links in unexpected messages. "
                 "Verify through official contact details you find yourself.")

_model = None


def load_model():
    global _model
    if _model is None:
        if not MODEL_PATH.exists():
            raise FileNotFoundError(f"Model file not found: {MODEL_PATH}")
        _model = joblib.load(MODEL_PATH)
    return _model


def predict_message(text):
    """Classify one message. Raises ValueError for empty or too-long input."""
    cleaned = clean_text(text)
    model = load_model()
    classes = list(model.classes_)
    p_scam = float(model.predict_proba([cleaned])[0][classes.index("scam")])

    script = detect_script(cleaned)
    signals = find_signals(cleaned)
    ids = {s["id"] for s in signals}
    notes = []

    if p_scam >= SCAM_HIGH:
        verdict = "likely_scam"
    elif p_scam <= SCAM_LOW:
        verdict = "likely_legitimate"
    else:
        verdict = "unsure"

    # Safety rule: do not say "legitimate" when serious warning signals are present.
    serious = ids & {"credential_request", "payment_request", "threat"}
    if verdict == "likely_legitimate" and ("credential_request" in ids or len(serious) >= 2):
        verdict = "unsure"
        notes.append("The model leaned legitimate, but serious warning signals were found, so treat this message with caution.")

    # Safety rule: the model was trained on Tamil and Tanglish only. For English or
    # unreadable text we never say "legitimate"; we say "not sure".
    if not script["supported"] and verdict == "likely_legitimate":
        verdict = "unsure"

    if script["note"]:
        notes.append(script["note"])
    notes.append("The score is a raw model score, not a calibrated probability.")

    return {
        "verdict": verdict,
        "verdict_text": VERDICT_TEXT[verdict],
        "scam_score": round(p_scam, 3),
        "language_guess": script["language_guess"],
        "signals": signals,
        "notes": notes,
        "advice": SAFETY_ADVICE,
        "model_version": MODEL_VERSION,
    }
