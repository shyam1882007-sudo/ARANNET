"""Check the full system (model + warning rules) on your own labelled messages.
Usage (from the project folder):  python scripts/evaluate_real.py path/to/my_real_test.csv
The CSV needs columns: message_text, label (scam/legitimate)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd

from arannet.predict import predict_message

df = pd.read_csv(sys.argv[1])
df["label"] = df.label.str.strip().str.lower()
df["verdict"] = [predict_message(t)["verdict"] for t in df.message_text]

scam = df[df.label == "scam"]
legit = df[df.label == "legitimate"]
print(f"Real scams ({len(scam)}):")
print("  caught (likely_scam):          ", (scam.verdict == "likely_scam").sum())
print("  flagged as not sure:           ", (scam.verdict == "unsure").sum())
print("  MISSED (likely_legitimate):    ", (scam.verdict == "likely_legitimate").sum())
print(f"Real legitimate ({len(legit)}):")
print("  correct (likely_legitimate):   ", (legit.verdict == "likely_legitimate").sum())
print("  flagged as not sure:           ", (legit.verdict == "unsure").sum())
print("  FALSE ALARM (likely_scam):     ", (legit.verdict == "likely_scam").sum())

bad = df[((df.label == "scam") & (df.verdict == "likely_legitimate")) |
         ((df.label == "legitimate") & (df.verdict == "likely_scam"))]
if len(bad):
    print("\nWrong ones:")
    for r in bad.itertuples():
        print(f"- [{r.label} -> {r.verdict}] {r.message_text[:90]}")
