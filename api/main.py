"""Arannet API (FastAPI). Run from the project folder:  uvicorn api.main:app --reload
Then open http://127.0.0.1:8000/docs to try it in the browser."""
import sys
from pathlib import Path
from typing import Literal, Optional

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import sklearn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from arannet.feedback import save_feedback
from arannet.predict import MODEL_VERSION, SCAM_HIGH, SCAM_LOW, predict_message
from arannet.preprocess import MAX_CHARS

app = FastAPI(
    title="Arannet API",
    version="1.0.0",
    description="Checks a message for scam signs in Tamil, Tanglish and English. "
                "A decision-support tool, not a guarantee. Message text is not stored by default.",
)


class PredictRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=MAX_CHARS)


class FeedbackRequest(BaseModel):
    predicted_verdict: str = Field(..., max_length=30)
    correct_label: Literal["scam", "legitimate"]
    consent_to_store_text: bool = False
    text: Optional[str] = Field(None, max_length=MAX_CHARS)
    comment: Optional[str] = Field(None, max_length=300)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/predict")
def predict(req: PredictRequest):
    try:
        return predict_message(req.text)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except FileNotFoundError:
        raise HTTPException(status_code=503, detail="Model file not found on the server.")


@app.get("/model-info")
def model_info():
    return {
        "model_version": MODEL_VERSION,
        "model": "Word + character TF-IDF with Logistic Regression",
        "trained_on": "1,940 synthetic Tamil and Tanglish messages (train + train_extra + train_v3)",
        "scikit_learn_version": sklearn.__version__,
        "thresholds": {"likely_scam_at_or_above": SCAM_HIGH, "likely_legitimate_at_or_below": SCAM_LOW},
        "evaluation": {
            "own_real_style_30": "13 of 15 scams caught, 0 of 15 legitimate wrongly flagged (small sample)",
            "locked_synthetic_test": "112 of 112 correct (only 8 scenarios, not a real-world measure)",
        },
        "limitations": [
            "Trained on synthetic data. Real-world accuracy is unknown.",
            "Not trained on English messages.",
            "Scores are raw model scores, not calibrated probabilities.",
        ],
    }


@app.post("/feedback")
def feedback(req: FeedbackRequest):
    return save_feedback(req.predicted_verdict, req.correct_label,
                         req.consent_to_store_text, req.text, req.comment)
