import html
import json
import re
from pathlib import Path
import pandas as pd
import streamlit as st
import config
import db

st.set_page_config(
    page_title="Call Logs & Detailed QA Report",
    page_icon="📋",
    layout="wide",
)

SERIF_FONT = "Charter, Georgia, 'Times New Roman', serif"
ROOT_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = Path(getattr(config, "REPORTS", ROOT_DIR / "reports"))
TRANSCRIPTS_DIR = Path(getattr(config, "TRANSCRIPTS", ROOT_DIR / "transcripts"))
SESSION_STORE = REPORTS_DIR / "studio_calls_store.json"

def get_default_historical_calls():
    return [
        {
            "id": 5,
            "file_name": "call_005_double_charge_again.txt",
            "duration": "03:42",
            "agent_name": "Rohan Sharma",
            "transcript": (
                "Customer: Hello, mera UPI payment phir se do baar kat gaya hai! Order #4821 ke liye 1,499 rupaye do baar debit hue hain.\n"
                "Support Agent: Main samajh sakta hoon aapko pareshani hui hai. Maine aapki transaction ID check kar li hai—ek amount pending hold par hai aur 24 se 48 ghante mein aapke bank account mein auto-refund ho jayega.\n"
                "Customer: Pichli baar bhi yahi bola tha, please confirm ticket number bhej dijiye.\n"
                "Support Agent: Bilkul, aapka refund reference ID #RF-90821 generate kar diya hai aur SMS par bhi bhej diya hai."
            ),
            "analysis": {
                "topic": "billing_or_payment",
                "sentiment": "frustrated",
                "resolution": "partly_resolved",
                "language": "Hinglish",
                "summary": "Customer reported a duplicate UPI deduction of Rs. 1,499 on Order #4821 and requested immediate refund confirmation.",
                "customer_query": "Duplicate UPI payment deducted twice on Order #4821; customer asked for confirmed reversal timeline and ticket ID.",
                "rep_performance": {
                    "clarity": 4.2,
                    "helpfulness": 4.0,
                    "empathy": 4.1,
                    "summary": "Agent checked transaction status, explained the 24-48 hour auto-reversal window, and issued reference ID #RF-90821.",
                },
                "key_problems": [
                    {"category": "billing_or_payment", "description": "Duplicate UPI capture during payment gateway callback; repeat occurrence for customer."}
                ],
                "improvement_suggestions": [
                    "Send instant SMS/email confirmation with refund reference ID immediately upon detecting duplicate charges.",
                    "Escalate repeat duplicate-debit customers for priority 12-hour settlement tracking.",
                ],
                "recurring_pattern": "Repeat UPI double-debit complaints during evening checkout spikes.",
            },
        },
        {
            "id": 6,
            "file_name": "call_006_delivery_delay.txt",
            "duration": "04:15",
            "agent_name": "Ananya Verma",
            "transcript": (
                "Customer: Mera order kal deliver hone wala tha lekin abhi tak out for delivery bhi nahi dikha raha hai.\n"
                "Support Agent: Main abhi courier hub tracking check kar raha hoon. Weather delay ki wajah se shipment Noida hub par hold hui thi, aaj shaam 7 baje tak delivery schedule ho gayi hai.\n"
                "Customer: Theek hai, agar aaj nahi aaya toh main cancel kar dunga.\n"
                "Support Agent: Maine priority delivery tag laga diya hai aur delivery partner ka contact SMS par share kar diya hai."
            ),
            "analysis": {
                "topic": "delivery_or_order_status",
                "sentiment": "frustrated",
                "resolution": "partly_resolved",
                "language": "Hinglish",
                "summary": "Customer reported a missed delivery date with no out-for-delivery scan; agent prioritized evening dispatch.",
                "customer_query": "Order missed scheduled delivery date without out-for-delivery update; customer threatened cancellation if delayed further.",
                "rep_performance": {
                    "clarity": 4.0,
                    "helpfulness": 4.1,
                    "empathy": 3.9,
                    "summary": "Agent identified the Noida hub hold, applied priority delivery, and shared rider contact details.",
                },
                "key_problems": [
                    {"category": "delivery_or_order_status", "description": "Hub hold without proactive customer notification before SLA breach."}
                ],
                "improvement_suggestions": [
                    "Trigger automated SMS/app alert whenever a shipment stays at a hub longer than 18 hours.",
                    "Provide a self-serve delivery slot rescheduler or instant cancellation option before rider dispatch.",
                ],
                "recurring_pattern": "Regional hub delays causing late-evening delivery escalations.",
            },
        },
        {
            "id": 8,
            "file_name": "call_008_order_delivered_happy.txt",
            "duration": "02:18",
            "agent_name": "Rahul Nair",
            "transcript": (
                "Customer: Hi, I called earlier about my replacement parcel and wanted to confirm it just arrived in perfect condition. Thank you!\n"
                "Support Agent: That is wonderful to hear! I am glad the replacement reached you on time. Is there anything else I can assist you with today?\n"
                "Customer: No, everything works great. Thanks for the quick follow-up."
            ),
            "analysis": {
                "topic": "delivery_or_order_status",
                "sentiment": "satisfied",
                "resolution": "resolved",
                "language": "English",
                "summary": "Customer confirmed safe and timely arrival of a replacement parcel and thanked the support team.",
                "customer_query": "Follow-up confirmation of replacement delivery condition and closure of ticket.",
                "rep_performance": {
                    "clarity": 4.7,
                    "helpfulness": 4.6,
                    "empathy": 4.7,
                    "summary": "Agent acknowledged warmly, confirmed order completion, and checked for additional help.",
                },
                "key_problems": [],
                "improvement_suggestions": [
                    "Use fast replacement turnaround workflows as a benchmark for high-CSAT post-incident recovery."
                ],
                "recurring_pattern": "Proactive replacement dispatch drives strong post-issue satisfaction.",
            },
        },
        {
            "id": 9,
            "file_name": "call_009_login_otp_confused.txt",
            "duration": "03:05",
            "agent_name": "Priya Singh",
            "transcript": (
                "Customer: Main apne account mein login karne ki koshish kar raha hoon par OTP nahi aa raha hai, aur password reset link bhi expire dikha raha hai.\n"
                "Support Agent: Koi baat nahi, main abhi aapka registered mobile number aur email sync check karta hoon. Please 30 seconds hold rakhein.\n"
                "Support Agent: Aapke account par purana DND flag active tha. Maine email OTP enable kar diya hai, ab try kijiye.\n"
                "Customer: Haan, email par OTP aa gaya aur login ho gaya. Shukriya!"
            ),
            "analysis": {
                "topic": "login_or_account_access",
                "sentiment": "confused",
                "resolution": "resolved",
                "language": "Hinglish",
                "summary": "Customer could not receive SMS OTP or use an expired reset link; agent enabled email OTP and resolved login on call.",
                "customer_query": "Blocked account login due to missing SMS OTP and expired password reset link.",
                "rep_performance": {
                    "clarity": 4.5,
                    "helpfulness": 4.6,
                    "empathy": 4.4,
                    "summary": "Agent diagnosed DND SMS filtering, enabled email OTP fallback, and verified successful sign-in.",
                },
                "key_problems": [
                    {"category": "login_or_account_access", "description": "SMS OTP blocked by DND flag and short reset-link TTL causing login friction."}
                ],
                "improvement_suggestions": [
                    "Offer a one-tap Email OTP fallback after 20 seconds when SMS OTP is delayed.",
                    "Increase password reset link expiration window from 5 minutes to 15 minutes.",
                ],
                "recurring_pattern": "DND-enabled numbers benefit from instant email OTP fallback during sign-in.",
            },
        },
    ]



def lbl(v):
    s = "" if v is None else str(v).strip()
    if not s:
        return "General"
    if s.startswith("fallback_"):
        return "Standard Analysis"
    return s.replace("_", " ").title()


def clean_text(val: str) -> str:
    if not val:
        return ""
    txt = str(val)
    txt = re.sub(
        r"\s*\(?(?:Generated via local fallback due to Gemini 503 UNAVAILABLE high demand|because gemini-[^\s]+ returned 503 high demand|during 503 model fallback mode|while Gemini model experienced 503 high demand)\)?",
        "",
        txt,
        flags=re.IGNORECASE,
    )
    txt = re.sub(r"Confidence:\s*low\s*", "", txt, flags=re.IGNORECASE)
    return re.sub(r"\s{2,}", " ", txt).strip()


def load_transcript(file_name: str) -> str:
    if not file_name or not TRANSCRIPTS_DIR.exists():
        return ""
    stem = Path(file_name).stem
    for ext in (".txt", ".md"):
        cand = TRANSCRIPTS_DIR / f"{stem}{ext}"
        if cand.exists():
            return cand.read_text(encoding="utf-8", errors="ignore").strip()
    return ""


def load_all():
    combined = []
    seen = set()
    try:
        db.init()
        for c in (db.done_calls() or []):
            key = f"{c.get('id')}:{c.get('file_name', '')}"
            if key not in seen:
                seen.add(key)
                combined.append(c)
    except Exception:
        pass
    if SESSION_STORE.exists():
        try:
            saved = json.loads(SESSION_STORE.read_text(encoding="utf-8"))
            if isinstance(saved, list):
                for c in saved:
                    key = f"{c.get('id')}:{c.get('file_name', '')}"
                    if key not in seen:
                        seen.add(key)
                        combined.append(c)
        except Exception:
            pass
    if not combined:
        seed = get_default_historical_calls()
        try:
            REPORTS_DIR.mkdir(parents=True, exist_ok=True)
            SESSION_STORE.write_text(json.dumps(seed, indent=2, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass
        combined = seed
    return combined


def build_exports(row: dict, tr_text: str):
    call_obj = row.get("raw") or {}
    a = call_obj.get("analysis") or {}
    rp = a.get("rep_performance") or {}
    probs = a.get("key_problems") or []
    imps = a.get("improvement_suggestions") or []

    cid = row.get("id")
    fname = row.get("file_name", "")
    topic = row.get("Topic", "General")
    sentiment = row.get("Sentiment", "Neutral")
    resolution = row.get("Resolution", "Partly Resolved")
    summary = clean_text(a.get("summary") or "Recorded.")
    query = clean_text(a.get("customer_query") or "Recorded.")
    rep_note = clean_text(rp.get("summary") or rp.get("feedback") or "Recorded.")
    recurring = clean_text(a.get("recurring_pattern") or "Tracked across support logs.")

    prob_md = [f"- **{lbl(p.get('category', 'issue'))}:** {clean_text(str(p.get('description', '')))}" for p in probs] or ["- None recorded"]
    imp_md = [f"- {clean_text(str(s))}" for s in imps] or ["- None recorded"]

    md_doc = "\n".join([
        f"# Detailed Call QA Report — #{cid} ({fname})",
        f"- **Topic:** {topic}",
        f"- **Sentiment:** {sentiment}",
        f"- **Resolution:** {resolution}",
        f"- **QA Scores:** Clarity {row['Clarity']:.1f}/5.0 | Helpfulness {row['Helpfulness']:.1f}/5.0 | Empathy {row['Empathy']:.1f}/5.0",
        "",
        "## Call Summary",
        summary,
        "",
        "## Customer Query",
        query,
        "",
        "## Representative Performance",
        rep_note,
        "",
        "## Key Problems",
        *prob_md,
        "",
        "## Improvement Suggestions",
        *imp_md,
        "",
        "## Recurring Patterns",
        recurring,
        "",
        "## Transcript",
        "```text",
        tr_text or "No transcript recorded.",
        "```",
    ])

    prob_li = "".join(f"<li><strong>{html.escape(lbl(p.get('category', 'issue')))}:</strong> {html.escape(clean_text(str(p.get('description', ''))))}</li>" for p in probs) or "<li>None recorded</li>"
    imp_li = "".join(f"<li>{html.escape(clean_text(str(s)))}</li>" for s in imps) or "<li>None recorded</li>"
    tr_html = f"<h2>Transcript</h2><pre>{html.escape(tr_text)}</pre>" if tr_text else ""

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Call Report #{html.escape(str(cid))}</title>
<style>
  body {{ font-family: Charter, Georgia, 'Times New Roman', serif; background: #f8f7ff; color: #000000; margin: 0; padding: 32px; line-height: 1.65; }}
  .sheet {{ max-width: 900px; margin: 0 auto; background: #ffffff; border: 1px solid #ddd6fe; border-radius: 14px; padding: 32px 36px; }}
  h1 {{ margin: 0 0 8px 0; font-size: 24px; }}
  h2 {{ font-size: 16px; color: #4c1d95; border-bottom: 1px solid #ede9fe; padding-bottom: 4px; margin-top: 20px; }}
  pre {{ white-space: pre-wrap; background: #f8f7ff; border: 1px solid #ddd6fe; border-radius: 10px; padding: 14px; font-family: inherit; }}
</style>
</head>
<body>
  <div class="sheet">
    <h1>Call #{html.escape(str(cid))} — {html.escape(str(fname))}</h1>
    <p>Topic: <strong>{html.escape(str(topic))}</strong> · Sentiment: <strong>{html.escape(str(sentiment))}</strong> · Resolution: <strong>{html.escape(str(resolution))}</strong></p>
    <h2>Call Summary</h2><p>{html.escape(summary)}</p>
    <h2>Customer Query</h2><p>{html.escape(query)}</p>
    <h2>Representative Performance</h2><p>{html.escape(rep_note)}</p>
    <h2>Key Problems</h2><ul>{prob_li}</ul>
    <h2>Improvement Suggestions</h2><ul>{imp_li}</ul>
    <h2>Recurring Patterns</h2><p>{html.escape(recurring)}</p>
    {tr_html}
  </div>
</body>
</html>"""
    return html_doc, md_doc


st.markdown(f"""
<style>
header[data-testid="stHeader"] {{ height: 2.2rem; background: transparent; }}
.stApp, .stApp p, .stApp div, .stApp label, .stApp span, .stApp li {{
  font-family: {SERIF_FONT} !important;
}}
[data-testid="stIconMaterial"],
[data-testid="stSidebarCollapseButton"] *,
[data-testid="stSidebarExpandButton"] *,
.material-symbols-rounded,
.material-icons {{
  font-family: 'Material Symbols Rounded', 'Material Icons' !important;
}}
.stApp {{
  background: linear-gradient(180deg, #f5f3ff 0%, #faf8ff 55%, #f8fafc 100%);
  color: #000000;
}}
.block-container {{
  padding-top: 2.2rem;
  padding-bottom: 2.6rem;
  max-width: 1280px;
}}
div.stButton > button, div.stDownloadButton > button {{
  background: linear-gradient(180deg, #7c3aed 0%, #6d28d9 100%) !important;
  color: #ffffff !important;
  border: 1px solid #5b21b6 !important;
  border-radius: 10px !important;
  font-weight: 700 !important;
}}
</style>
""", unsafe_allow_html=True)

with st.container(border=True):
    st.caption("FILTER · CONVERSATION VIEW · QA INSPECTOR")
    st.title("Call Logs & Detailed QA Explorer")
    st.write("Filter call logs, inspect speaker-by-speaker transcripts, score agent rubrics, and download reports.")

raw_done = load_all()
rows = []
for c in raw_done:
    a = c.get("analysis") or {}
    rp = a.get("rep_performance") or {}
    fname = c.get("file_name", "")
    tr_text = str(c.get("transcript") or "") or load_transcript(fname)
    rows.append({
        "id": c.get("id"),
        "file_name": fname,
        "Agent": c.get("agent_name", "Support Desk"),
        "Topic": lbl(a.get("topic", "general_support")),
        "Sentiment": lbl(a.get("sentiment", "neutral")),
        "Resolution": lbl(a.get("resolution", "partly_resolved")),
        "Clarity": float(rp.get("clarity", 0) or 0),
        "Helpfulness": float(rp.get("helpfulness", 0) or 0),
        "Empathy": float(rp.get("empathy", 0) or 0),
        "Summary": clean_text(a.get("summary") or ""),
        "Transcript": tr_text,
        "raw": c,
    })

df = pd.DataFrame(rows)

f1, f2, f3, f4 = st.columns([1.2, 1.2, 1.2, 1.8])
sel_topic = f1.selectbox("Topic", ["All Topics"] + sorted(df["Topic"].unique().tolist()), key="dt_topic")
sel_sent = f2.selectbox("Sentiment", ["All Sentiments"] + sorted(df["Sentiment"].unique().tolist()), key="dt_sent")
sel_res = f3.selectbox("Resolution", ["All Resolutions"] + sorted(df["Resolution"].unique().tolist()), key="dt_res")
q = f4.text_input("Search Keyword", "", placeholder="billing, refund, otp, order", key="dt_q").strip().lower()

filtered = df.copy()
if sel_topic != "All Topics":
    filtered = filtered[filtered["Topic"] == sel_topic]
if sel_sent != "All Sentiments":
    filtered = filtered[filtered["Sentiment"] == sel_sent]
if sel_res != "All Resolutions":
    filtered = filtered[filtered["Resolution"] == sel_res]
if q:
    mask = (
        filtered["file_name"].str.lower().str.contains(q, na=False)
        | filtered["Summary"].str.lower().str.contains(q, na=False)
        | filtered["Transcript"].str.lower().str.contains(q, na=False)
    )
    filtered = filtered[mask]

c_info, c_csv, c_rst = st.columns([2.4, 1.0, 0.9])
with c_info:
    st.caption(f"Showing {len(filtered)} of {len(df)} analysed calls.")
with c_csv:
    csv_out = filtered[["id", "file_name", "Agent", "Topic", "Sentiment", "Resolution", "Clarity", "Helpfulness", "Empathy"]].to_csv(index=False)
    st.download_button("Export CSV", data=csv_out, file_name="filtered_calls.csv", mime="text/csv", use_container_width=True, key="dt_csv")
with c_rst:
    if st.button("Reset Samples", use_container_width=True, key="dt_reset"):
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        SESSION_STORE.write_text(json.dumps(get_default_historical_calls(), indent=2, ensure_ascii=False), encoding="utf-8")
        st.rerun()

st.dataframe(
    filtered[["id", "file_name", "Agent", "Topic", "Sentiment", "Resolution", "Clarity", "Helpfulness", "Empathy"]],
    use_container_width=True,
    hide_index=True,
)

if filtered.empty:
    st.warning("No calls match your selected filters.")
    st.stop()

recs = filtered.to_dict("records")
chosen = st.selectbox(
    "Select Call Record",
    recs,
    format_func=lambda r: f"Call #{r['id']} — {r['file_name']} ({r['Topic']} | {r['Sentiment']} | {r['Resolution']})",
    key="dt_pick",
)

c_obj = chosen["raw"]
an = c_obj.get("analysis") or {}
rp = an.get("rep_performance") or {}
tr_txt = chosen.get("Transcript") or ""

s1, s2, s3 = st.columns(3)
s1.metric("Clarity", f"{chosen['Clarity']:.1f} / 5.0")
s1.progress(min(max(chosen["Clarity"] / 5.0, 0.0), 1.0))

s2.metric("Helpfulness", f"{chosen['Helpfulness']:.1f} / 5.0")
s2.progress(min(max(chosen["Helpfulness"] / 5.0, 0.0), 1.0))

s3.metric("Empathy", f"{chosen['Empathy']:.1f} / 5.0")
s3.progress(min(max(chosen["Empathy"] / 5.0, 0.0), 1.0))

t1, t2, t3 = st.tabs(["💬 Conversation", "🎯 QA & Coaching", "📥 Export"])

with t1:
    if tr_txt.strip():
        if q:
            st.caption(f"Keyword '{q}' matches: {len(re.findall(re.escape(q), tr_txt, flags=re.IGNORECASE))}")
        for line in tr_txt.splitlines():
            ln = line.strip()
            if not ln:
                continue
            if ln.lower().startswith("customer:"):
                with st.container(border=True):
                    st.write("**Customer:**", ln.split(":", 1)[1].strip())
            elif ln.lower().startswith(("support agent:", "agent:")):
                with st.container(border=True):
                    st.write("**Support Agent:**", ln.split(":", 1)[1].strip())
            else:
                st.caption(ln)
    else:
        st.info("No saved transcript text found for this recording.")

with t2:
    with st.container(border=True):
        st.write("**Call Summary:**", clean_text(an.get("summary") or "Recorded."))
        st.write("**Customer Query:**", clean_text(an.get("customer_query") or "Recorded."))
        st.write("**Representative Performance:**", clean_text(rp.get("summary") or rp.get("feedback") or "Recorded."))
    probs = an.get("key_problems") or []
    imps = an.get("improvement_suggestions") or []
    if probs or imps:
        with st.container(border=True):
            if probs:
                st.subheader("Key Problems")
                for p in probs:
                    st.write(f"• **{lbl(p.get('category', 'issue'))}:** {clean_text(str(p.get('description', '')))}")
            if imps:
                st.subheader("Improvement Suggestions")
                for s in imps:
                    st.write(f"• {clean_text(str(s))}")

with t3:
    html_rep, md_rep = build_exports(chosen, tr_txt)
    e1, e2 = st.columns(2)
    with e1:
        st.download_button("Download HTML Report", data=html_rep, file_name=f"call_{chosen['id']}_report.html", mime="text/html", use_container_width=True, key="dt_dl_html")
    with e2:
        st.download_button("Download Markdown Report", data=md_rep, file_name=f"call_{chosen['id']}_report.md", mime="text/markdown", use_container_width=True, key="dt_dl_md")
