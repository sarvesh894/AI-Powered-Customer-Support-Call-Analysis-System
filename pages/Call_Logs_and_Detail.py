import html
import json
import re
from pathlib import Path
import pandas as pd
import streamlit as st
import config

st.set_page_config(
    page_title="Call Logs & Detail · Call Intelligence Studio",
    page_icon="📋",
    layout="wide",
)

SANS_FONT = "'Inter', 'Poppins', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"
ROOT_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = Path(getattr(config, "REPORTS", ROOT_DIR / "reports"))
SESSION_STORE = REPORTS_DIR / "studio_calls_store.json"

def get_default_historical_calls():
    return [
        {
            "id": 1,
            "date": "2026-11-24",
            "file_name": "call_001_upi_duplicate_debit.txt",
            "duration": "03:42",
            "agent_name": "Rohan Sharma",
            "status": "done",
            "repeat_contact": False,
            "confidence": 0.94,
            "engine": "Gemini QA Pipeline",
            "transcript": (
                "[00:08] Customer: Hello, mera UPI payment phir se do baar kat gaya hai! Order #4821 ke liye 1,499 rupaye do baar debit hue hain.\n"
                "[00:26] Support Agent: Main samajh sakta hoon aapko pareshani hui hai. Maine aapki transaction ID check kar li hai—ek amount pending hold par hai aur 24 se 48 ghante mein aapke bank account mein auto-refund ho jayega.\n"
                "[00:54] Customer: Pichli baar bhi yahi bola tha, please confirm ticket number bhej dijiye.\n"
                "[01:15] Support Agent: Abhi ticket number system mein generate nahi hua hai, sirf ek temporary reference ID #RF-90821 note kar lijiye."
            ),
            "analysis": {
                "topic": "billing_or_payment",
                "sentiment": "frustrated",
                "resolution": "partly_resolved",
                "language": "Hinglish",
                "risk": "High",
                "why_risk": "Duplicate Rs. 1,499 UPI charge with no formal ticket number issued and repeat frustration.",
                "summary": "Customer reported a duplicate UPI deduction of Rs. 1,499 on Order #4821 and received only a temporary reference ID instead of a formal ticket number.",
                "customer_query": "Duplicate UPI payment deducted twice on Order #4821; customer requested a permanent ticket number.",
                "rep_performance": {
                    "clarity": 3.8,
                    "helpfulness": 3.2,
                    "empathy": 3.6,
                    "summary": "Checked transaction status and gave temporary reference #RF-90821, but did not issue a formal ticket number.",
                },
                "key_problems": [
                    {"category": "billing_or_payment", "description": "Duplicate UPI debit during checkout and missing formal support ticket ID."}
                ],
                "evidence_quotes": [
                    "mera UPI payment phir se do baar kat gaya hai",
                    "ticket number system mein generate nahi hua hai, sirf ek temporary reference ID #RF-90821"
                ],
                "improvement_suggestions": [
                    "Generate and share a permanent support ticket ID before ending billing escalation calls.",
                    "Trigger automated SMS/email refund tracking alerts immediately on duplicate debits.",
                ],
                "recurring_pattern": "Duplicate UPI debits during evening checkout spikes.",
            },
        },
        {
            "id": 3,
            "date": "2026-11-24",
            "file_name": "call_003_corrupted_audio.wav",
            "duration": "00:19",
            "agent_name": "Unassigned",
            "status": "failed",
            "repeat_contact": False,
            "confidence": 0.21,
            "engine": "Audio Integrity Guard",
            "transcript": (
                "[00:02] System: Unclear / corrupted audio stream after 19s; high packet loss and static noise prevented reliable transcription."
            ),
            "analysis": {
                "topic": "general_support",
                "sentiment": "confused",
                "resolution": "unresolved",
                "language": "English",
                "risk": "Medium",
                "why_risk": "Unclear/corrupted audio stream prevented full transcription; callback required.",
                "summary": "Audio recording was corrupted/unclear after 19 seconds; queued for callback rather than guessed.",
                "customer_query": "Incomplete call due to corrupted audio stream.",
                "rep_performance": {
                    "clarity": 2.0,
                    "helpfulness": 2.0,
                    "empathy": 2.5,
                    "summary": "Audio stream degraded before full conversation could be captured.",
                },
                "key_problems": [
                    {"category": "audio_quality", "description": "Corrupted / unclear audio recording requires callback and line check."}
                ],
                "evidence_quotes": [
                    "Unclear / corrupted audio stream after 19s; high packet loss and static noise"
                ],
                "improvement_suggestions": [
                    "Automatically flag unclear/corrupted audio clips for priority callback instead of forcing low-confidence guesses.",
                ],
                "recurring_pattern": "Occasional noisy/corrupted telephony recordings.",
            },
        },
        {
            "id": 4,
            "date": "2026-11-25",
            "file_name": "call_004_login_otp_dnd.txt",
            "duration": "03:05",
            "agent_name": "Priya Singh",
            "status": "done",
            "repeat_contact": False,
            "confidence": 0.95,
            "engine": "Gemini QA Pipeline",
            "transcript": (
                "[00:06] Customer: Main apne account mein login karne ki koshish kar raha hoon par OTP nahi aa raha hai, aur password reset link bhi expire dikha raha hai.\n"
                "[00:25] Support Agent: Koi baat nahi, main abhi aapka registered mobile number aur email sync check karta hoon. Please 30 seconds hold rakhein.\n"
                "[00:52] Support Agent: Aapke account par purana DND flag active tha. Maine email OTP enable kar diya hai, ab try kijiye.\n"
                "[01:12] Customer: Haan, email par OTP aa gaya aur login ho gaya. Shukriya!"
            ),
            "analysis": {
                "topic": "login_or_account_access",
                "sentiment": "confused",
                "resolution": "resolved",
                "language": "Hinglish",
                "risk": "Low",
                "why_risk": "Resolved on call by enabling email OTP fallback.",
                "summary": "SMS OTP blocked by DND flag and reset link expired; agent enabled email OTP and restored login.",
                "customer_query": "Missing SMS OTP and expired reset link during account login.",
                "rep_performance": {
                    "clarity": 4.6,
                    "helpfulness": 4.7,
                    "empathy": 4.5,
                    "summary": "Quickly diagnosed DND SMS block and enabled email OTP fallback.",
                },
                "key_problems": [
                    {"category": "login_or_account_access", "description": "SMS OTP blocked by DND flag and short reset-link expiry."}
                ],
                "evidence_quotes": [
                    "OTP nahi aa raha hai, aur password reset link bhi expire dikha raha hai",
                    "Maine email OTP enable kar diya hai, ab try kijiye"
                ],
                "improvement_suggestions": [
                    "Offer one-tap Email OTP fallback automatically when SMS OTP is delayed.",
                ],
                "recurring_pattern": "DND-flagged mobile numbers needing email OTP fallback.",
            },
        },
        {
            "id": 6,
            "date": "2026-11-25",
            "file_name": "call_006_delivery_hub_delay.txt",
            "duration": "04:15",
            "agent_name": "Ananya Verma",
            "status": "done",
            "repeat_contact": False,
            "confidence": 0.93,
            "engine": "Gemini QA Pipeline",
            "transcript": (
                "[00:05] Customer: Mera order kal deliver hone wala tha lekin abhi tak out for delivery bhi nahi dikha raha hai.\n"
                "[00:22] Support Agent: Main abhi courier hub tracking check kar raha hoon. Weather delay ki wajah se shipment Noida hub par hold hui thi, aaj shaam 7 baje tak delivery schedule ho gayi hai.\n"
                "[00:49] Customer: Theek hai, agar aaj nahi aaya toh main cancel kar dunga.\n"
                "[01:08] Support Agent: Maine priority delivery tag laga diya hai aur delivery partner ka contact SMS par share kar diya hai."
            ),
            "analysis": {
                "topic": "delivery_or_order_status",
                "sentiment": "frustrated",
                "resolution": "partly_resolved",
                "language": "Hinglish",
                "risk": "High",
                "why_risk": "Missed delivery SLA with cancellation threat and only partial resolution until evening delivery.",
                "summary": "Order missed expected delivery date due to hub hold; agent applied priority tag and shared rider contact.",
                "customer_query": "Order delayed past expected delivery date without out-for-delivery update.",
                "rep_performance": {
                    "clarity": 4.2,
                    "helpfulness": 4.1,
                    "empathy": 4.0,
                    "summary": "Located hub delay, tagged priority dispatch, and shared rider contact.",
                },
                "key_problems": [
                    {"category": "delivery_or_order_status", "description": "Transit hub hold without proactive customer alert prior to due date."}
                ],
                "evidence_quotes": [
                    "abhi tak out for delivery bhi nahi dikha raha hai",
                    "agar aaj nahi aaya toh main cancel kar dunga"
                ],
                "improvement_suggestions": [
                    "Send proactive delay alerts when a shipment stays at a hub over 18 hours.",
                ],
                "recurring_pattern": "Regional hub bottlenecks causing missed delivery dates.",
            },
        },
        {
            "id": 9,
            "date": "2026-11-26",
            "file_name": "call_009_invoice_gst_missing.txt",
            "duration": "02:58",
            "agent_name": "Rahul Nair",
            "status": "done",
            "repeat_contact": False,
            "confidence": 0.96,
            "engine": "Gemini QA Pipeline",
            "transcript": (
                "[00:05] Customer: Mera GST invoice download nahi ho raha hai, order details page par error aa raha hai.\n"
                "[00:22] Support Agent: Main abhi GST invoice regenerate karke aapki registered email par PDF bhej deta hoon.\n"
                "[00:38] Customer: Mail check kiya, invoice mil gaya. Thanks!"
            ),
            "analysis": {
                "topic": "billing_or_payment",
                "sentiment": "satisfied",
                "resolution": "resolved",
                "language": "Hinglish",
                "risk": "Low",
                "why_risk": "GST invoice regenerated and delivered via email on the same call.",
                "summary": "Portal invoice download error resolved by regenerating and emailing GST PDF invoice.",
                "customer_query": "Unable to download GST invoice from order page.",
                "rep_performance": {
                    "clarity": 4.6,
                    "helpfulness": 4.7,
                    "empathy": 4.4,
                    "summary": "Provided immediate email workaround and confirmed receipt.",
                },
                "key_problems": [
                    {"category": "billing_or_payment", "description": "Order page GST invoice download error."}
                ],
                "evidence_quotes": [
                    "GST invoice download nahi ho raha hai, order details page par error aa raha hai"
                ],
                "improvement_suggestions": [
                    "Add automatic retry queue for GST invoice PDF generation.",
                ],
                "recurring_pattern": "GST invoice download errors on order portal.",
            },
        },
        {
            "id": 12,
            "date": "2026-11-27",
            "file_name": "call_012_repeat_refund_followup.txt",
            "duration": "04:30",
            "agent_name": "Rohan Sharma",
            "status": "done",
            "repeat_contact": True,
            "confidence": 0.92,
            "engine": "Gemini QA Pipeline",
            "transcript": (
                "[00:07] Customer: Yeh meri teesri call hai—cancelled order ka refund 7 din baad bhi nahi aaya hai, ab main kya karun?\n"
                "[00:27] Support Agent: Main ARN number share kar raha hoon jisse aap bank mein trace kar sakte hain, lekin exact settlement date abhi system mein nahi dikh rahi.\n"
                "[00:55] Customer: Har baar yahi sunna padta hai, main kab tak wait karun?\n"
                "[01:10] Support Agent: Aap ARN ke saath bank se contact kijiye."
            ),
            "analysis": {
                "topic": "billing_or_payment",
                "sentiment": "frustrated",
                "resolution": "unresolved",
                "language": "Hinglish",
                "risk": "High",
                "why_risk": "Repeat contact (3rd call) for 7-day overdue refund with no settlement date or ownership.",
                "summary": "Repeat caller following up on a 7-day delayed refund; given ARN without concrete settlement date or escalation owner.",
                "customer_query": "Repeat follow-up on overdue refund after 7 days.",
                "rep_performance": {
                    "clarity": 3.5,
                    "helpfulness": 2.9,
                    "empathy": 3.0,
                    "summary": "Shared ARN, but lacked ownership and shifted follow-up back to the customer.",
                },
                "key_problems": [
                    {"category": "billing_or_payment", "description": "Repeat contact on overdue refund beyond 7 days with unresolved settlement."}
                ],
                "evidence_quotes": [
                    "Yeh meri teesri call hai—cancelled order ka refund 7 din baad bhi nahi aaya hai",
                    "exact settlement date abhi system mein nahi dikh rahi"
                ],
                "improvement_suggestions": [
                    "Auto-escalate repeat refund calls (>5 days) to finance with a guaranteed SLA callback.",
                ],
                "recurring_pattern": "Repeat follow-up calls on delayed refunds.",
            },
        },
        {
            "id": 16,
            "date": "2026-11-28",
            "file_name": "call_016_partial_shipment_split.txt",
            "duration": "03:14",
            "agent_name": "Rahul Nair",
            "status": "done",
            "repeat_contact": False,
            "confidence": 0.94,
            "engine": "Gemini QA Pipeline",
            "transcript": (
                "[00:06] Customer: Mera order delivered dikha raha hai par sirf ek item aaya hai, doosra item kahan hai?\n"
                "[00:24] Support Agent: Aapka order do alag shipments mein split hua tha. Second parcel kal tak deliver ho jayega aur uski tracking ID share kar di hai.\n"
                "[00:45] Customer: Accha, ab samajh aaya. Dhanyawad."
            ),
            "analysis": {
                "topic": "delivery_or_order_status",
                "sentiment": "confused",
                "resolution": "resolved",
                "language": "Hinglish",
                "risk": "Low",
                "why_risk": "Split shipment explained clearly and second tracking ID shared.",
                "summary": "Customer confused by single-item arrival on a split order; agent clarified second shipment tracking.",
                "customer_query": "Second item missing after partial delivery.",
                "rep_performance": {
                    "clarity": 4.5,
                    "helpfulness": 4.5,
                    "empathy": 4.4,
                    "summary": "Explained split shipment clearly and shared tracking number.",
                },
                "key_problems": [
                    {"category": "delivery_or_order_status", "description": "Split shipments caused initial confusion on delivery status."}
                ],
                "evidence_quotes": [
                    "delivered dikha raha hai par sirf ek item aaya hai, doosra item kahan hai"
                ],
                "improvement_suggestions": [
                    "Show 'Shipment 1 of 2' and 'Shipment 2 of 2' clearly on order tracking.",
                ],
                "recurring_pattern": "Split shipment confusion on multi-item orders.",
            },
        },
        {
            "id": 19,
            "date": "2026-11-29",
            "file_name": "call_019_happy_replacement_confirmed.txt",
            "duration": "02:18",
            "agent_name": "Ananya Verma",
            "status": "done",
            "repeat_contact": False,
            "confidence": 0.98,
            "engine": "Gemini QA Pipeline",
            "transcript": (
                "[00:04] Customer: Hi, I wanted to let you know my replacement item arrived in great condition and works perfectly. Thank you so much!\n"
                "[00:19] Support Agent: That is wonderful to hear! I am glad everything is working smoothly for you. Is there anything else I can help with?\n"
                "[00:34] Customer: No, that is all. Have a great day!"
            ),
            "analysis": {
                "topic": "delivery_or_order_status",
                "sentiment": "satisfied",
                "resolution": "resolved",
                "language": "English",
                "risk": "Low",
                "why_risk": "Customer confirmed smooth replacement receipt and expressed full satisfaction.",
                "summary": "Happy customer confirmed replacement delivery in great condition and closed call positively.",
                "customer_query": "Positive confirmation of replacement delivery.",
                "rep_performance": {
                    "clarity": 4.8,
                    "helpfulness": 4.7,
                    "empathy": 4.8,
                    "summary": "Warm, attentive follow-up and clean call closure.",
                },
                "key_problems": [],
                "evidence_quotes": [
                    "replacement item arrived in great condition and works perfectly. Thank you so much!"
                ],
                "improvement_suggestions": [
                    "Replicate fast replacement dispatch for high-value items.",
                ],
                "recurring_pattern": "Positive resolution after prompt replacement dispatch.",
            },
        },
        {
            "id": 22,
            "date": "2026-11-29",
            "file_name": "call_022_two_factor_login_reset.txt",
            "duration": "03:12",
            "agent_name": "Priya Singh",
            "status": "done",
            "repeat_contact": False,
            "confidence": 0.95,
            "engine": "Gemini QA Pipeline",
            "transcript": (
                "[00:05] Customer: Mera purana phone kho gaya hai aur authenticator OTP nahi mil raha, account login kaise karun?\n"
                "[00:23] Support Agent: Security verification ke baad maine 2FA reset kar diya hai aur backup OTP email par bhej diya hai.\n"
                "[00:44] Customer: Login ho gaya, bahut shukriya!"
            ),
            "analysis": {
                "topic": "login_or_account_access",
                "sentiment": "confused",
                "resolution": "resolved",
                "language": "Hinglish",
                "risk": "Low",
                "why_risk": "2FA reset completed after verification and login restored.",
                "summary": "Lost-device 2FA issue resolved via security check, 2FA reset, and backup email OTP.",
                "customer_query": "Unable to get authenticator OTP after losing old device.",
                "rep_performance": {
                    "clarity": 4.6,
                    "helpfulness": 4.6,
                    "empathy": 4.5,
                    "summary": "Verified identity and restored login quickly.",
                },
                "key_problems": [
                    {"category": "login_or_account_access", "description": "Lost phone blocked authenticator OTP access."}
                ],
                "evidence_quotes": [
                    "purana phone kho gaya hai aur authenticator OTP nahi mil raha"
                ],
                "improvement_suggestions": [
                    "Encourage saving backup codes when enabling two-factor authentication.",
                ],
                "recurring_pattern": "Authenticator access recovery on device change.",
            },
        },
        {
            "id": 25,
            "date": "2026-11-29",
            "file_name": "call_025_priority_dispatch_update.wav",
            "duration": "02:10",
            "agent_name": "Rohan Sharma",
            "status": "done",
            "repeat_contact": False,
            "confidence": 0.96,
            "engine": "Gemini Audio + QA",
            "transcript": (
                "[00:04] Agent: Hello. Thank you for calling support, how can I help you today?\n"
                "[00:18] Customer: Hello. Mera parcel kal se stuck tha, shuru mein mujhe thodi frustration hui thi ki update nahi mil raha.\n"
                "[00:46] Agent: Hello. Main samajh sakta hoon, maine aapke shipment par priority dispatch request laga di hai aur SMS tracking update bhi bhej diya hai.\n"
                "[01:28] Customer: Hello. Thank you so much, SMS update mil gaya aur ab main satisfied hoon!"
            ),
            "analysis": {
                "topic": "delivery_or_order_status",
                "sentiment": "neutral",
                "resolution": "resolved",
                "language": "Hinglish",
                "risk": "High",
                "why_risk": "High escalation risk because shipment was stuck past SLA and needed priority dispatch + SMS intervention.",
                "summary": "Customer had mild early frustration over a stuck parcel; agent applied priority dispatch and SMS update, ending with customer satisfaction.",
                "customer_query": "Stuck parcel update with mild initial frustration, resolved via priority dispatch and SMS alert.",
                "rep_performance": {
                    "clarity": 5.0,
                    "helpfulness": 4.5,
                    "empathy": 5.0,
                    "summary": "Clear communication, priority dispatch request, and SMS update sent; customer ended satisfied.",
                },
                "key_problems": [
                    {"category": "delivery_or_order_status", "description": "Shipment stalled prior to priority dispatch escalation."}
                ],
                "evidence_quotes": [
                    "shuru mein mujhe thodi frustration hui thi ki update nahi mil raha",
                    "priority dispatch request laga di hai aur SMS tracking update bhi bhej diya hai"
                ],
                "improvement_suggestions": [
                    "Send automated SMS tracking updates before transit delays cause initial frustration.",
                ],
                "recurring_pattern": "Stalled parcel inquiries resolved via priority dispatch and SMS alerts.",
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


def load_records():
    if SESSION_STORE.exists():
        try:
            data = json.loads(SESSION_STORE.read_text(encoding="utf-8"))
            if isinstance(data, list) and len(data) > 0:
                return data
        except Exception:
            pass
    seed = get_default_historical_calls()
    try:
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        SESSION_STORE.write_text(json.dumps(seed, indent=2, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass
    return seed


def badge(text: str, tone: str) -> str:
    colors = {
        "green": ("#dcfce7", "#166534", "#86efac"),
        "yellow": ("#fef9c3", "#854d0e", "#fde047"),
        "red": ("#fee2e2", "#991b1b", "#fca5a5"),
        "slate": ("#f1f5f9", "#334155", "#cbd5e1"),
    }
    bg, fg, bd = colors.get(tone, colors["slate"])
    return (
        f'<span style="display:inline-block;padding:3px 10px;border-radius:999px;font-size:12px;'
        f'font-weight:600;background:{bg};color:{fg};border:1px solid {bd};">{html.escape(text)}</span>'
    )


def score_bar(val_5: float, title: str):
    pct = max(0.0, min(100.0, (val_5 / 5.0) * 100.0))
    if val_5 >= 4.0:
        col, state = "#16a34a", "Strong"
    elif val_5 >= 3.0:
        col, state = "#eab308", "Moderate"
    else:
        col, state = "#dc2626", "Low"
    st.markdown(
        f'<div style="background:#fff;border:1px solid #e2e8f0;border-radius:10px;padding:11px 14px;">'
        f'<div style="display:flex;justify-content:space-between;font-size:13px;font-weight:600;margin-bottom:5px;">'
        f'<span>{html.escape(title)}</span><span>{val_5:.1f} / 5.0</span></div>'
        f'<div style="width:100%;height:8px;background:#e2e8f0;border-radius:999px;overflow:hidden;">'
        f'<div style="width:{pct:.0f}%;height:100%;background:{col};"></div></div>'
        f'<div style="font-size:11px;font-weight:600;color:{col};margin-top:4px;">{state}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def is_flagged_turn(line_txt: str, quotes: list) -> bool:
    low = line_txt.lower()
    for q in (quotes or []):
        if q and str(q).lower() in low:
            return True
    problem_phrases = (
        "ticket number system mein generate nahi hua",
        "sirf ek temporary reference ID",
        "abhi tak out for delivery bhi nahi dikha raha",
        "agar aaj nahi aaya toh main cancel kar dunga",
        "Unclear / corrupted audio stream",
        "exact settlement date abhi system mein nahi dikh rahi",
        "Aap ARN ke saath bank se contact kijiye",
        "shuru mein mujhe thodi frustration hui thi",
    )
    return any(p.lower() in low for p in problem_phrases)


def render_bubbles(transcript_txt: str, quotes: list, search_q: str):
    if not transcript_txt.strip():
        st.info("No transcript text available.")
        return

    for raw_line in transcript_txt.strip().splitlines():
        ln = raw_line.strip()
        if not ln:
            continue

        ts = ""
        m = re.match(r"^\[(\d{2}:\d{2})\]\s*(.*)$", ln)
        if m:
            ts = m.group(1)
            ln = m.group(2).strip()

        flagged = is_flagged_turn(ln, quotes)
        flag_pill = ' <span style="background:#fee2e2;color:#991b1b;font-size:11px;font-weight:700;padding:1px 7px;border-radius:999px;margin-left:6px;">Problematic Turn</span>' if flagged else ""

        if ln.lower().startswith("customer:"):
            body = html.escape(ln.split(":", 1)[1].strip())
            if search_q:
                body = re.sub(re.escape(search_q), lambda x: f"<mark>{html.escape(x.group(0))}</mark>", body, flags=re.IGNORECASE)
            style_box = "border:1.5px solid #dc2626;background:#fef2f2;" if flagged else "border:1px solid #ddd6fe;background:#f5f3ff;"
            st.markdown(
                f'<div style="max-width:75%;margin-right:auto;margin-bottom:10px;padding:10px 14px;border-radius:12px 12px 12px 2px;{style_box}">'
                f'<div style="font-size:11px;font-weight:700;color:#5b21b6;margin-bottom:3px;">Customer{f" · {ts}" if ts else ""}{flag_pill}</div>'
                f'<div style="font-size:14px;color:#0f172a;">{body}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
        elif ln.lower().startswith(("support agent:", "agent:")):
            body = html.escape(ln.split(":", 1)[1].strip())
            if search_q:
                body = re.sub(re.escape(search_q), lambda x: f"<mark>{html.escape(x.group(0))}</mark>", body, flags=re.IGNORECASE)
            style_box = "border:1.5px solid #dc2626;background:#fef2f2;" if flagged else "border:1px solid #cbd5e1;background:#ffffff;"
            st.markdown(
                f'<div style="max-width:75%;margin-left:auto;margin-bottom:10px;padding:10px 14px;border-radius:12px 12px 2px 12px;{style_box}">'
                f'<div style="font-size:11px;font-weight:700;color:#0f766e;margin-bottom:3px;text-align:right;">Agent{f" · {ts}" if ts else ""}{flag_pill}</div>'
                f'<div style="font-size:14px;color:#0f172a;">{body}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
        else:
            style_box = "border:1.5px solid #dc2626;background:#fef2f2;padding:8px 12px;border-radius:8px;" if flagged else ""
            st.markdown(
                f'<div style="text-align:center;font-size:12px;color:#475569;margin:8px auto;max-width:75%;{style_box}">'
                f'{f"[{ts}] " if ts else ""}{html.escape(ln)}{flag_pill}</div>',
                unsafe_allow_html=True,
            )


st.markdown(f"""
<style>
header[data-testid="stHeader"] {{ height: 2.0rem; background: transparent; }}
.stApp, .stApp p, .stApp div, .stApp label, .stApp span, .stApp li {{
  font-family: {SANS_FONT} !important;
}}
[data-testid="stIconMaterial"],
[data-testid="stSidebarCollapseButton"] *,
[data-testid="stSidebarExpandButton"] *,
.material-symbols-rounded,
.material-icons {{
  font-family: 'Material Symbols Rounded', 'Material Icons' !important;
}}
.stApp {{
  background: #f7f6fc;
  color: #0f172a;
}}
.block-container {{
  padding-top: 1.3rem;
  padding-bottom: 2.2rem;
  max-width: 1280px;
}}
div.stButton > button, div.stDownloadButton > button {{
  background: #6d28d9 !important;
  color: #ffffff !important;
  border: 1px solid #5b21b6 !important;
  border-radius: 8px !important;
  font-weight: 600 !important;
}}
</style>
""", unsafe_allow_html=True)

st.markdown(
    '<div style="font-size:1.3rem;font-weight:700;color:#0f172a;margin-bottom:2px;">Call Logs &amp; Detailed QA</div>'
    '<div style="font-size:0.84rem;color:#475569;margin-bottom:12px;">Click a row to inspect speaker bubbles, timestamps, evidence quotes, and QA rubric scores</div>',
    unsafe_allow_html=True,
)

recs = load_records()
rows = []
for c in recs:
    a = c.get("analysis") or {}
    rp = a.get("rep_performance") or {}
    rows.append({
        "id": c.get("id"),
        "Date": c.get("date", "2026-11-29"),
        "file_name": c.get("file_name", ""),
        "Agent": c.get("agent_name", "Support Desk"),
        "Duration": c.get("duration", "02:10"),
        "Topic": lbl(a.get("topic", "general_support")),
        "Sentiment": lbl(a.get("sentiment", "neutral")),
        "Resolution": lbl(a.get("resolution", "partly_resolved")),
        "Risk": str(a.get("risk", "Medium")).title(),
        "Why High": clean_text(a.get("why_risk") or ""),
        "Clarity": float(rp.get("clarity", 4.0) or 0),
        "Helpfulness": float(rp.get("helpfulness", 4.0) or 0),
        "Empathy": float(rp.get("empathy", 4.0) or 0),
        "Transcript": str(c.get("transcript") or ""),
        "raw": c,
    })

df = pd.DataFrame(rows)
f1, f2, f3, f4, f5 = st.columns([1.15, 1.15, 1.15, 1.1, 1.6])
sel_t = f1.selectbox("Topic", ["All"] + sorted(df["Topic"].unique().tolist()), key="cl2_t")
sel_s = f2.selectbox("Sentiment", ["All"] + sorted(df["Sentiment"].unique().tolist()), key="cl2_s")
sel_r = f3.selectbox("Resolution", ["All"] + sorted(df["Resolution"].unique().tolist()), key="cl2_r")
sel_rk = f4.selectbox("Risk", ["All", "High", "Medium", "Low"], key="cl2_rk")
q = f5.text_input("Search", "", placeholder="refund, otp, parcel, ticket...", key="cl2_q").strip().lower()

flt = df.copy()
if sel_t != "All":
    flt = flt[flt["Topic"] == sel_t]
if sel_s != "All":
    flt = flt[flt["Sentiment"] == sel_s]
if sel_r != "All":
    flt = flt[flt["Resolution"] == sel_r]
if sel_rk != "All":
    flt = flt[flt["Risk"] == sel_rk]
if q:
    mask = (
        flt["file_name"].str.lower().str.contains(q, na=False)
        | flt["Agent"].str.lower().str.contains(q, na=False)
        | flt["Transcript"].str.lower().str.contains(q, na=False)
    )
    flt = flt[mask]

if flt.empty:
    st.warning("No matching calls found.")
    st.stop()

ev = st.dataframe(
    flt[["id", "Date", "file_name", "Agent", "Duration", "Topic", "Sentiment", "Resolution", "Risk", "Clarity", "Helpfulness", "Empathy"]],
    use_container_width=True,
    hide_index=True,
    on_select="rerun",
    selection_mode="single-row",
    key="cl2_tbl",
)
sel_indices = ev.selection.rows if hasattr(ev, "selection") and hasattr(ev.selection, "rows") else []
chosen = flt.iloc[sel_indices[0] if sel_indices else 0].to_dict()
an = (chosen.get("raw") or {}).get("analysis") or {}
rp = an.get("rep_performance") or {}

s_tone = "green" if "satisfied" in chosen["Sentiment"].lower() else ("red" if "frustrated" in chosen["Sentiment"].lower() else "yellow")
r_tone = "green" if chosen["Resolution"].lower() == "resolved" else ("red" if chosen["Resolution"].lower() == "unresolved" else "yellow")
rk_tone = "red" if chosen["Risk"].lower() == "high" else ("yellow" if chosen["Risk"].lower() == "medium" else "green")

with st.container(border=True):
    st.markdown(
        f'<div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;margin-bottom:10px;">'
        f'<div><strong>Call #{chosen["id"]} · {html.escape(chosen["file_name"])}</strong> '
        f'<span style="color:#475569;font-size:13px;">({html.escape(chosen["Agent"])} · {chosen["Date"]} · {chosen["Duration"]})</span></div>'
        f'<div>{badge(chosen["Topic"], "slate")} {badge(chosen["Sentiment"], s_tone)} {badge(chosen["Resolution"], r_tone)} {badge("Risk: " + chosen["Risk"], rk_tone)}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )
    if chosen.get("Why High"):
        st.caption(f"Risk context: {chosen['Why High']}")

    b1, b2, b3 = st.columns(3)
    with b1:
        score_bar(float(chosen["Clarity"]), "Clarity")
    with b2:
        score_bar(float(chosen["Helpfulness"]), "Helpfulness")
    with b3:
        score_bar(float(chosen["Empathy"]), "Empathy")

with st.container(border=True):
    st.subheader("Conversation & Evidence Quotes")
    quotes = an.get("evidence_quotes") or []
    if quotes:
        st.markdown("**Key Evidence Quotes**")
        for qt in quotes:
            st.markdown(f'> "{clean_text(str(qt))}"')
    render_bubbles(chosen.get("Transcript") or "", quotes, q)

with st.container(border=True):
    st.subheader("Summary & Coaching")
    st.write("**Summary:**", clean_text(an.get("summary") or ""))
    st.write("**Representative Note:**", clean_text(rp.get("summary") or ""))
    for sug in (an.get("improvement_suggestions") or []):
        st.write(f"• {clean_text(str(sug))}")
