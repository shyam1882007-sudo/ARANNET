"""Privacy-aware feedback. The message text is NOT stored unless the user agrees."""
import json
import os
import time
from pathlib import Path

from .predict import MODEL_VERSION


def feedback_path():
    default = Path(__file__).resolve().parents[1] / "feedback_log.jsonl"
    return Path(os.environ.get("FEEDBACK_PATH", default))


def save_feedback(predicted_verdict, correct_label, consent_to_store_text=False, text=None, comment=None):
    record = {
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "predicted_verdict": predicted_verdict,
        "correct_label": correct_label,
        "model_version": MODEL_VERSION,
    }
    if consent_to_store_text and text:
        record["text"] = text[:2000]
    if comment:
        record["comment"] = comment[:300]
    with open(feedback_path(), "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return {"saved": True, "text_stored": "text" in record}
