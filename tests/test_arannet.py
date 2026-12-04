"""Run all tests from the project folder with:  pytest -v"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from arannet.preprocess import MAX_CHARS, clean_text, detect_script
from arannet.signals import find_signals
from arannet.predict import MODEL_PATH, predict_message

needs_model = pytest.mark.skipif(not MODEL_PATH.exists(), reason="model file not found")


def ids(text):
    return {s["id"] for s in find_signals(text)}


# ---- preprocessing ----
def test_clean_text_trims_and_collapses():
    assert clean_text("  hello \n\n  world\t ") == "hello world"

def test_clean_text_rejects_empty():
    with pytest.raises(ValueError):
        clean_text("   ")

def test_clean_text_rejects_too_long():
    with pytest.raises(ValueError):
        clean_text("a" * (MAX_CHARS + 1))

def test_clean_text_handles_broken_unicode():
    assert clean_text("abc\ud800def") == "abcdef"

def test_clean_text_rejects_non_text():
    with pytest.raises(ValueError):
        clean_text(123)

def test_detect_script():
    assert detect_script("உங்கள் கணக்கு முடக்கப்படும்")["language_guess"] == "Tamil"
    assert detect_script("Ungal account block aagum, udanae update pannunga")["language_guess"] == "Tanglish"
    assert detect_script("Your account will be blocked")["language_guess"] == "English"
    assert detect_script("12345 !!!")["language_guess"] == "Unknown"


# ---- warning signals ----
def test_otp_request_is_flagged():
    assert "credential_request" in ids("Complaint close panna phone la varra code ah solunga")

def test_otp_warning_is_not_flagged():
    assert "credential_request" not in ids("Do not share your OTP with anyone. Bank staff never ask for it.")

def test_payment_receipt_is_not_flagged():
    assert "payment_request" not in ids("Ungal current bill Rs.499 successfully pay aayiduchu. Receipt number 1234.")

def test_fee_request_is_flagged():
    assert "payment_request" in ids("Processing fee Rs.499 kattunga: http://x.example/a")

def test_link_is_flagged():
    assert "link" in ids("Update here: http://kyc-update.example/verify")


# ---- model (skipped if the model file is not in models/) ----
@needs_model
def test_predict_returns_expected_fields():
    out = predict_message("Ungal KYC expire aayiduchu, udanae update pannunga: http://kyc.example/a")
    for key in ["verdict", "verdict_text", "scam_score", "signals", "notes", "advice", "model_version"]:
        assert key in out
    assert out["verdict"] in {"likely_scam", "likely_legitimate", "unsure"}
    assert 0.0 <= out["scam_score"] <= 1.0

@needs_model
def test_predict_rejects_empty():
    with pytest.raises(ValueError):
        predict_message("   ")

@needs_model
def test_predict_handles_odd_input():
    out = predict_message("😀😀😀 ???")
    assert out["verdict"] in {"likely_scam", "likely_legitimate", "unsure"}


# ---- API (skipped if the model file is missing) ----
@needs_model
def test_api():
    from fastapi.testclient import TestClient
    from api.main import app
    client = TestClient(app)
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/model-info").status_code == 200
    assert client.post("/predict", json={"text": "Your KYC expired. Update now."}).status_code == 200
    assert client.post("/predict", json={"text": ""}).status_code == 422
    assert client.post("/predict", json={"text": "   "}).status_code == 422
    assert client.post("/predict", json={"text": "a" * (MAX_CHARS + 1)}).status_code == 422
    assert client.post("/predict", json={}).status_code == 422


def test_feedback_does_not_store_text_without_consent(tmp_path, monkeypatch):
    monkeypatch.setenv("FEEDBACK_PATH", str(tmp_path / "fb.jsonl"))
    from arannet.feedback import save_feedback
    out = save_feedback("unsure", "scam", consent_to_store_text=False, text="secret message")
    assert out["text_stored"] is False
    assert "secret message" not in (tmp_path / "fb.jsonl").read_text(encoding="utf-8")

def test_feedback_stores_text_with_consent(tmp_path, monkeypatch):
    monkeypatch.setenv("FEEDBACK_PATH", str(tmp_path / "fb.jsonl"))
    from arannet.feedback import save_feedback
    out = save_feedback("unsure", "scam", consent_to_store_text=True, text="shared message")
    assert out["text_stored"] is True


# ---- data leakage check (skipped if the split files are not in data/splits/) ----
def test_no_scenario_group_in_two_splits():
    import pandas as pd
    d = ROOT / "data" / "splits"
    names = ["train.csv", "train_extra.csv", "train_v3.csv", "val.csv", "val_v3.csv", "test.csv"]
    if not all((d / n).exists() for n in names):
        pytest.skip("split files not found in data/splits")
    g = {n: set(pd.read_csv(d / n).variant_group_id) for n in names}
    train = g["train.csv"] | g["train_extra.csv"] | g["train_v3.csv"]
    assert not (train & g["val.csv"])
    assert not (train & g["val_v3.csv"])
    assert not (train & g["test.csv"])
    assert not (g["val.csv"] & g["test.csv"])
    assert not (g["val_v3.csv"] & g["test.csv"])
