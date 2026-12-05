Arannet
Scam message check for Tamil, Tanglish and English. Paste a suspicious SMS or chat message and get a verdict ("Likely a scam", "Likely legitimate" or "Not sure"), a model score, and plain-language warning signals.
Live demo: https://arannet.streamlit.app
![Arannet app screenshot](docs/app_screenshot.png)
> Arannet is a **decision-support tool, not a guarantee**. It was built as a learning project on **synthetic data**, so real-world accuracy is unknown. Never share OTPs, PINs or passwords, and never tap links in unexpected messages. Verify through official contact details you find yourself.
What it does
Classifies a message as likely scam, likely legitimate, or not sure.
Shows warning signals separately from the model (urgency, OTP/PIN/code requests, payment requests, threats, links, prizes, official-body claims).
Guesses the writing style (Tamil, Tanglish, mixed, English) and warns when the model is outside its training (English).
Does not store message text. Feedback is stored only with explicit consent.
How it works
Clean: Unicode normalization, whitespace and control-character cleanup, length limit (2,000 characters).
Features: word (1-2 gram) and character (3-5 gram) TF-IDF. Character features help with romanized spelling variation such as pannunga / panunga.
Model: Logistic Regression (scikit-learn 1.6.1).
Decision: score >= 0.70 is likely scam, <= 0.30 is likely legitimate, anything between is "not sure". These thresholds were set by hand, not tuned.
Safety rules: the model never says "legitimate" for English or unreadable text, or when serious warning signals are present (for example a request to share a code).
Warning signals: rule-based patterns in English, Tanglish and Tamil script.
Data
All training data is synthetic: written from message templates with AI assistance, not collected from real people. Links use the reserved `.example` domain and phone numbers are masked.
File	Messages	Purpose
`data/splits/train.csv`, `val.csv`, `test.csv`	526 / 138 / 112	First dataset, split by scenario group (70/15/15, seed 42)
`data/splits/train_extra.csv`	214	Extra legitimate look-alikes (UPI, KYC, refunds) added to training after error analysis
`data/splits/train_v3.csv`	1,200	Varied wording across 25 scenario families
`data/splits/val_v3.csv`	192	Validation from 6 families the model never trains on
`, and change that cell to data/real_test/my_real_test.csv`` (30 messages)	30	Self-written real-style test, never used for training
Messages from the same scenario share a `variant_group_id` and always stay in the same split, so near-copies never appear in both training and testing.
An English SMS spam dataset (Kaggle) was downloaded for exploration, but its license is unknown, so it is not included and was not used for the final model.
See `data/DATA_CARD.md` and `docs/` for columns, labeling rules and sources.
Results
Evaluation	Result
v1 on validation	accuracy 0.94; 0 scams missed, 8 false alarms (all from one legitimate UPI scenario)
v2 on validation	accuracy 1.00 (data is repetitive, so not trusted)
v2 on my 30 self-written messages	accuracy 0.60; only 4 of 15 scams caught
v3 on my 30 self-written messages	accuracy 0.93; 13 of 15 scams caught, 0 false alarms (Tamil 7 of 8 scams, Tanglish 6 of 7)
v3 on `val_v3` (unseen families)	accuracy 0.99; 94 of 96 scams caught, 0 false alarms
v3 on locked synthetic test	112 of 112 correct (only 8 scenarios, not a real-world measure)
The experiment: widening the variety of training wording (v2 to v3) lifted scam recall on my own messages from 4/15 to 13/15. High validation scores on templated data did not predict this.
Failure cases: two scams were still missed in the 30-message test: a fake "job application selected" message and a fake bank employee asking the customer to read out a "code". The warning rules and the "not sure" state now flag the second type.
Limitations
Synthetic training data. Real-world accuracy is unknown.
30 self-written test messages is a small sample (one message moves the score about 3 points), and I knew the general scam types when building v3, so the test is mostly but not perfectly independent.
Not trained on English. Scores are raw model scores, not calibrated probabilities.
Warning-signal rules can be wrong and were checked only on my own data.
No transformer model was trained. A multilingual transformer is future work.
API
Run locally, then open `http://127.0.0.1:8000/docs`.
Endpoint	What it does
`GET /health`	Is the service alive?
`POST /predict`	Body `{"text": "..."}`. Returns verdict, score, signals, notes, model version
`GET /model-info`	Model version, training summary, thresholds, limitations
`POST /feedback`	Report a wrong result. Message text is stored only if `consent_to_store_text` is true
Invalid input (empty, whitespace only, over 2,000 characters) returns HTTP 422.
Run it yourself (Windows)
```
git clone https://github.com/shyam1882007-sudo/ARANNET.git
cd ARANNET
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
pytest -v
uvicorn api.main:app --reload
streamlit run app/streamlit_app.py
```
Use Python 3.12 so the pinned scikit-learn 1.6.1 installs.
Project structure
```
arannet/    cleaning, signals, prediction, feedback
api/        FastAPI service
app/        Streamlit app
tests/      pytest tests (cleaning, signals, prediction, API, feedback privacy, split leakage)
scripts/    evaluate_real.py (checks the full system on your own labelled CSV)
models/     arannet_model_v3.joblib
data/       splits and data card
docs/       label guide, data sources, notes
```
What I learned
A perfect validation score on templated data can hide a large real-world gap. Testing on my own wording showed it.
Splitting by scenario group is needed to avoid data leakage.
Legitimate look-alikes (real bank alerts that mention OTP, UPI or KYC) are what stop a model from learning keywords.
Missed scams cost more than false alarms, so the app prefers "not sure" over a confident "legitimate".
AI assistance
I used an AI assistant (Claude) to help generate the synthetic data and starter code. I trained, evaluated and debugged the model, ran the tests, and deployed the app.
