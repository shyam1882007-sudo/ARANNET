"""Arannet web app (Streamlit). Run from the project folder:  streamlit run app/streamlit_app.py
If the environment variable ARANNET_API_URL is set, the app calls that API.
Otherwise it runs the model directly."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

from arannet.feedback import save_feedback
from arannet.predict import predict_message
from arannet.preprocess import MAX_CHARS

st.set_page_config(page_title="Arannet", page_icon="🛡️", layout="centered")
st.title("Arannet")
st.caption("Scam message check for Tamil, Tanglish and English")
st.info("This is a second opinion, not a guarantee. Never share OTPs, PINs or passwords. "
        "Do not tap links in unexpected messages. Verify through official contact details you find yourself.")


def run_check(text):
    api = os.environ.get("ARANNET_API_URL")
    if api:
        import requests
        r = requests.post(api.rstrip("/") + "/predict", json={"text": text}, timeout=20)
        if r.status_code == 422:
            raise ValueError(r.json().get("detail", "Invalid message."))
        r.raise_for_status()
        return r.json()
    return predict_message(text)


def clear():
    st.session_state["msg"] = ""
    st.session_state.pop("result", None)
    st.session_state.pop("checked_text", None)


st.text_area("Paste the message here", key="msg", height=160, max_chars=MAX_CHARS,
             help=f"Up to {MAX_CHARS} characters. The message text is not saved.")
col1, col2 = st.columns(2)
check = col1.button("Check message", type="primary")
col2.button("Clear", on_click=clear)

if check:
    msg = st.session_state.get("msg", "")
    try:
        st.session_state["result"] = run_check(msg)
        st.session_state["checked_text"] = msg
    except ValueError as e:
        st.session_state.pop("result", None)
        st.warning(str(e))
    except FileNotFoundError:
        st.error("The model file is missing on this computer or server.")
    except Exception:
        st.error("Something went wrong while checking the message. Please try again.")

result = st.session_state.get("result")
if result:
    verdict = result["verdict"]
    if verdict == "likely_scam":
        st.error("Result: " + result["verdict_text"])
    elif verdict == "likely_legitimate":
        st.success("Result: " + result["verdict_text"])
    else:
        st.warning("Result: " + result["verdict_text"])
    st.progress(min(max(result["scam_score"], 0.0), 1.0),
                text=f"Model scam score: {result['scam_score']:.0%} (raw score, not a guarantee)")

    st.subheader("Warning signals")
    if result["signals"]:
        for s in result["signals"]:
            st.markdown(f"- **{s['label']}**: {s['why']}")
    else:
        st.write("No warning signals found. That does not prove the message is safe.")

    for n in result["notes"]:
        st.caption(n)
    st.caption(f"Model {result['model_version']} | Detected writing style: {result['language_guess']}")

    with st.expander("Report a wrong result"):
        correct = st.radio("What is this message really?", ["scam", "legitimate"], horizontal=True)
        consent = st.checkbox("I agree to store this message text so the project can learn from it. "
                              "If unticked, only my label is stored, never the message.")
        comment = st.text_input("Optional comment (max 300 characters)", max_chars=300)
        if st.button("Send feedback"):
            out = save_feedback(result["verdict"], correct, consent,
                                st.session_state.get("checked_text"), comment or None)
            st.success("Thank you. Message text stored: " + ("yes" if out["text_stored"] else "no"))
