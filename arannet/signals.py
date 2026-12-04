"""Rule-based warning signals. These are separate from the model's prediction.

They are simple pattern checks (English, Tanglish and Tamil script). They can be
wrong, so the app shows them as hints. Patterns were written and tested on the
project's own synthetic data only.
"""
import re


def _rx(*parts):
    return re.compile("|".join(parts), re.IGNORECASE)


URGENCY = _rx(
    r"\burgent\b", r"immediately", r"right now", r"\basap\b", r"last date", r"\bexpires?\b",
    r"within \d+ ?(hours?|hrs?|mins?|minutes?)", r"\budanae\b", r"\budane\b", r"\bippove\b",
    r"உடனே", r"இப்போதே", r"இன்றே", r"காலாவதி", r"கடைசி நாள்", r"தாமதித்தால்", r"\d+ மணி நேரத்தில்",
    r"\d+ mani nera",
)

CRED_WORD = _rx(
    r"\botp\b", r"\bpin\b", r"\bcvv\b", r"password", r"passcode", r"\bcode\b", r"card number",
    r"card no", r"aadhaar", r"aadhar", r"\bpan\b", r"கடவுச்சொல்", r"குறியீடு", r"ஆதார்", r"கார்டு எண்",
)
REQUEST_VERB = _rx(
    r"\bsollunga\b", r"\bsolunga\b", r"\bsollu\b", r"\bshare\b", r"\bsend\b", r"\btell\b", r"\benter\b",
    r"\bsubmit\b", r"\bgive\b", r"\breply\b", r"anuppunga", r"சொல்லவும்", r"சொல்லுங்க", r"உள்ளிட",
    r"பகிரவும்", r"சமர்ப்பி", r"அனுப்ப", r"தெரிவிக்க",
)
CRED_NEG = _rx(  # genuine warnings / delivery OTPs: do not flag
    r"do not share", r"don'?t share", r"never share", r"never ask", r"will not ask",
    r"share panna vendaam", r"share pannadheenga", r"kekka maatt", r"பகிர வேண்டாம்", r"கேட்க மாட்டா",
    r"புறக்கணி", r"\bignore\b", r"delivery person", r"delivery boy", r"டெலிவரி நபர", r"ஓட்டுநர",
    r"\bdriver\b",
)

PAY_ASK = _rx(
    r"\bfee\b", r"deposit", r"\badvance\b", r"\bbail\b", r"kattunga", r"katunga", r"anuppunga",
    r"anupunga", r"pay pannunga", r"pay now", r"\bgpay\b", r"செலுத்தவும்", r"செலுத்துங்க",
    r"அனுப்பவும்", r"அனுப்புங்கள்", r"டெபாசிட்", r"கட்டணம்",
)
PAY_NEG = _rx(  # receipts, refunds and "no fee" statements: do not flag
    r"no fee", r"fee-um illa", r"fee illa", r"endha fee", r"edhuvum fee", r"கட்டணமும் இல்லை",
    r"கட்டணம் எதுவும் இல்லை", r"successfully", r"வெற்றிகரமாக", r"receipt", r"ரசீது", r"pay aayiduchu",
    r"செலுத்தப்பட்டது", r"\brefund\b", r"திரும்ப", r"credited", r"debited", r"\bcredit aag", r"\bdebit aag",
    r"வரவு", r"பற்று", r"\bsettle",
)

THREAT = _rx(
    r"\bblock(ed)?\b", r"suspend", r"disconnect", r"\bcut (aagum|off)", r"arrest", r"legal action",
    r"case pathivu", r"முடக்க", r"துண்டிக்க", r"கைது", r"வழக்கு", r"niruththa", r"நிறுத்த",
)
LINK = _rx(
    r"https?://", r"www\.", r"bit\.ly", r"\b[\w-]+\.(com|in|co|xyz|top|info|net|org|example)\b",
    r"\bclick\b", r"கிளிக்",
)
PRIZE = _rx(
    r"\bwon\b", r"winner", r"lottery", r"lucky draw", r"prize", r"gift voucher", r"congratulations",
    r"free (gift|recharge|smartphone)", r"\bparisu\b", r"vaazhthukkal", r"பரிசு", r"குலுக்கல்",
    r"வென்றுள்ளீர்கள்", r"வெற்றி பெற்றுள்ளீர்கள்", r"இலவசம்", r"cashback",
)
OFFICIAL = _rx(
    r"customs", r"\bcbi\b", r"cyber crime", r"police", r"income tax", r"\btneb\b", r"\brbi\b",
    r"security team", r"customer care", r"சுங்க", r"சைபர்", r"வருமான வரி", r"மின்வாரிய",
    r"பாதுகாப்புக் குழு", r"வாடிக்கையாளர் சேவை",
)

LABELS = {
    "urgency": ("Urgency or pressure", "Scammers rush you so you do not stop to check."),
    "credential_request": ("Asks for OTP, PIN, password or a code",
                           "Banks and real companies never ask you to share these."),
    "payment_request": ("Asks you to pay or send money",
                        "Be careful with fees, deposits or transfers you did not expect."),
    "threat": ("Threat of blocking, cut-off or arrest", "Fear is a common scam tactic."),
    "link": ("Contains a link or tells you to click",
             "Do not tap unless you can verify the sender. Never open links from unknown messages."),
    "prize": ("Prize, reward or free offer", "Real prizes do not ask you to pay first."),
    "official": ("Claims to be an official body", "Verify through official contact details you find yourself."),
}


def find_signals(text):
    """Return a list of warning signals found in the text."""
    found = []
    if URGENCY.search(text):
        found.append("urgency")
    if CRED_WORD.search(text) and REQUEST_VERB.search(text) and not CRED_NEG.search(text):
        found.append("credential_request")
    if PAY_ASK.search(text) and not PAY_NEG.search(text):
        found.append("payment_request")
    if THREAT.search(text):
        found.append("threat")
    if LINK.search(text):
        found.append("link")
    if PRIZE.search(text):
        found.append("prize")
    if OFFICIAL.search(text):
        found.append("official")
    return [{"id": i, "label": LABELS[i][0], "why": LABELS[i][1]} for i in found]
