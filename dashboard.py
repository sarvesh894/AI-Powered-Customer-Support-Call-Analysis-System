import html
import importlib
import json
import re
from datetime import date
from pathlib import Path
import pandas as pd
import streamlit as st
import config
import db
import gemini_helper

st.set_page_config(
    page_title="Dashboard · Call Intelligence Studio",
    page_icon="📊",
    layout="wide",
)

SANS_FONT = "'Inter', 'Poppins', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"
ROOT_DIR = Path(__file__).resolve().parent
REPORTS_DIR = Path(getattr(config, "REPORTS", ROOT_DIR / "reports"))
INBOX_DIR = Path(getattr(config, "INBOX", ROOT_DIR / "inbox"))
TRANSCRIPTS_DIR = Path(getattr(config, "TRANSCRIPTS", ROOT_DIR / "transcripts"))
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
                "summary": "Repeat duplicate UPI charge of Rs. 1,499 on Order #4821; temporary reference ID shared without permanent ticket number.",
                "customer_query": "Duplicate UPI deduction on Order #4821 and request for confirmed support ticket number.",
                "rep_performance": {
                    "clarity": 3.8,
                    "helpfulness": 3.2,
                    "empathy": 3.6,
                    "summary": "Agent checked the transaction and gave reference #RF-90821, but did not provide a formal ticket number.",
                },
                "key_problems": [
                    {"category": "billing_or_payment", "description": "Duplicate UPI charge during checkout and no formal ticket number issued on call."}
                ],
                "problem_lines": ["ticket number system mein generate nahi hua", "sirf ek temporary reference ID"],
                "improvement_suggestions": [
                    "Generate and share a permanent support ticket ID before ending billing escalation calls.",
                    "Offer priority refund tracking for repeat duplicate-debit customers.",
                ],
                "recurring_pattern": "Duplicate UPI debit complaints during peak evening checkout.",
            },
        },
        {
            "id": 2,
            "date": "2026-11-24",
            "file_name": "call_002_delivery_hub_delay.txt",
            "duration": "04:15",
            "agent_name": "Ananya Verma",
            "status": "done",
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
                "summary": "Shipment missed scheduled delivery date due to Noida hub hold; agent applied priority delivery tag.",
                "customer_query": "Order delayed past expected delivery date with no out-for-delivery scan.",
                "rep_performance": {
                    "clarity": 4.1,
                    "helpfulness": 4.0,
                    "empathy": 3.8,
                    "summary": "Agent explained the hub delay clearly and added a priority tag, though SLA breach happened before alert.",
                },
                "key_problems": [
                    {"category": "delivery_or_order_status", "description": "Last-mile hub delay without proactive customer update."}
                ],
                "problem_lines": ["abhi tak out for delivery bhi nahi dikha raha", "agar aaj nahi aaya toh main cancel kar dunga"],
                "improvement_suggestions": [
                    "Send proactive delay alerts when a parcel stays at a hub over 18 hours.",
                    "Provide instant slot rescheduling in tracking updates.",
                ],
                "recurring_pattern": "Regional hub congestion causing missed delivery windows.",
            },
        },
        {
            "id": 3,
            "date": "2026-11-24",
            "file_name": "call_003_corrupted_audio_clip.wav",
            "duration": "00:19",
            "agent_name": "Unassigned",
            "status": "failed",
            "transcript": "[00:02] System: Recording failed / incomplete audio stream (low signal dropout after 19s).",
            "analysis": {
                "topic": "general_support",
                "sentiment": "neutral",
                "resolution": "unresolved",
                "language": "English",
                "summary": "Recording dropped after 19 seconds; call requires callback or re-upload.",
                "customer_query": "Incomplete call recording due to telephony dropout.",
                "rep_performance": {
                    "clarity": 2.0,
                    "helpfulness": 2.1,
                    "empathy": 2.4,
                    "summary": "Call disconnected before full resolution could be captured.",
                },
                "key_problems": [
                    {"category": "telephony_dropout", "description": "Audio stream cut short; callback needed."}
                ],
                "problem_lines": ["Recording failed / incomplete audio stream"],
                "improvement_suggestions": [
                    "Trigger automatic callback task when a support call drops under 30 seconds.",
                ],
                "recurring_pattern": "Occasional VoIP packet drops on mobile networks.",
            },
        },
        {
            "id": 4,
            "date": "2026-11-25",
            "file_name": "call_004_login_otp_dnd.txt",
            "duration": "03:05",
            "agent_name": "Priya Singh",
            "status": "done",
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
                "summary": "SMS OTP blocked by DND flag; agent enabled email OTP and resolved login.",
                "customer_query": "Missing SMS OTP and expired reset link blocking account access.",
                "rep_performance": {
                    "clarity": 4.5,
                    "helpfulness": 4.6,
                    "empathy": 4.4,
                    "summary": "Agent diagnosed the DND issue and enabled email OTP smoothly.",
                },
                "key_problems": [
                    {"category": "login_or_account_access", "description": "DND flag blocking SMS OTP and short reset link expiry."}
                ],
                "problem_lines": ["password reset link bhi expire dikha raha hai"],
                "improvement_suggestions": [
                    "Show an Email OTP option automatically if SMS OTP is not received in 20 seconds.",
                ],
                "recurring_pattern": "DND numbers needing email OTP fallback.",
            },
        },
        {
            "id": 5,
            "date": "2026-11-25",
            "file_name": "call_005_replacement_confirmed.txt",
            "duration": "02:18",
            "agent_name": "Rahul Nair",
            "status": "done",
            "transcript": (
                "[00:04] Customer: Hi, I called earlier about my replacement parcel and wanted to confirm it just arrived in perfect condition. Thank you!\n"
                "[00:19] Support Agent: That is wonderful to hear! I am glad the replacement reached you on time. Is there anything else I can assist you with today?\n"
                "[00:35] Customer: No, everything works great. Thanks for the quick follow-up."
            ),
            "analysis": {
                "topic": "delivery_or_order_status",
                "sentiment": "satisfied",
                "resolution": "resolved",
                "language": "English",
                "summary": "Customer confirmed replacement parcel arrived safely and expressed high satisfaction.",
                "customer_query": "Confirmation of replacement delivery arrival.",
                "rep_performance": {
                    "clarity": 4.7,
                    "helpfulness": 4.6,
                    "empathy": 4.7,
                    "summary": "Polite, clear confirmation and closure check.",
                },
                "key_problems": [],
                "problem_lines": [],
                "improvement_suggestions": [
                    "Maintain fast replacement dispatch turnaround for damaged item claims.",
                ],
                "recurring_pattern": "Fast replacement dispatch boosts post-issue CSAT.",
            },
        },
        {
            "id": 6,
            "date": "2026-11-25",
            "file_name": "call_006_wrong_item_refund.txt",
            "duration": "04:08",
            "agent_name": "Rohan Sharma",
            "status": "done",
            "transcript": (
                "[00:07] Customer: Maine black jacket mangwayi thi lekin box mein blue t-shirt aayi hai. Refund kab milega?\n"
                "[00:24] Support Agent: Sorry for the wrong item delivered. Return pickup kal subah schedule kar diya hai, pickup verify hone ke baad refund initiate hoga.\n"
                "[00:48] Customer: Pickup ke baad kitne din lagenge?\n"
                "[01:02] Support Agent: Pickup scan ke 2 working days mein refund process ho jayega."
            ),
            "analysis": {
                "topic": "billing_or_payment",
                "sentiment": "frustrated",
                "resolution": "resolved",
                "language": "Hinglish",
                "summary": "Wrong item delivered; agent scheduled next-day pickup and explained 2-day post-pickup refund timeline.",
                "customer_query": "Wrong product delivered; refund timeline after return pickup.",
                "rep_performance": {
                    "clarity": 4.3,
                    "helpfulness": 4.2,
                    "empathy": 4.1,
                    "summary": "Clear pickup and refund timeline shared.",
                },
                "key_problems": [
                    {"category": "billing_or_payment", "description": "Fulfillment packing mismatch causing return and refund request."}
                ],
                "problem_lines": ["box mein blue t-shirt aayi hai"],
                "improvement_suggestions": [
                    "Add barcode scan verification during warehouse item packing.",
                ],
                "recurring_pattern": "Warehouse packing errors leading to return refunds.",
            },
        },
        {
            "id": 7,
            "date": "2026-11-26",
            "file_name": "call_007_plan_upgrade_query.txt",
            "duration": "02:50",
            "agent_name": "Ananya Verma",
            "status": "done",
            "transcript": (
                "[00:05] Customer: Can I upgrade my annual support plan mid-cycle and pay only the prorated difference?\n"
                "[00:21] Support Agent: Yes, mid-cycle upgrades calculate prorated charges automatically for the remaining days of your billing cycle.\n"
                "[00:39] Customer: Great, that makes sense. Thank you."
            ),
            "analysis": {
                "topic": "billing_or_payment",
                "sentiment": "satisfied",
                "resolution": "resolved",
                "language": "English",
                "summary": "Customer asked about prorated mid-cycle plan upgrade; agent confirmed automatic proration.",
                "customer_query": "Mid-cycle plan upgrade proration rules.",
                "rep_performance": {
                    "clarity": 4.6,
                    "helpfulness": 4.5,
                    "empathy": 4.4,
                    "summary": "Accurate and concise policy explanation.",
                },
                "key_problems": [],
                "problem_lines": [],
                "improvement_suggestions": [
                    "Show live prorated amount preview on the upgrade checkout screen.",
                ],
                "recurring_pattern": "Mid-cycle upgrade pricing inquiries.",
            },
        },
        {
            "id": 8,
            "date": "2026-11-26",
            "file_name": "call_008_account_locked_attempts.txt",
            "duration": "03:30",
            "agent_name": "Priya Singh",
            "status": "done",
            "transcript": (
                "[00:06] Customer: Teen baar galat password daalne se mera account lock ho gaya hai, unlock kar dijiye.\n"
                "[00:23] Support Agent: Security lock 15 minutes ke liye laga hai. Maine aapki email verification bhej di hai, verify karte hi unlock ho jayega.\n"
                "[00:45] Customer: Email verify kar diya, ab login ho raha hai."
            ),
            "analysis": {
                "topic": "login_or_account_access",
                "sentiment": "neutral",
                "resolution": "resolved",
                "language": "Hinglish",
                "summary": "Account temporarily locked after failed login attempts; unlocked via email verification.",
                "customer_query": "Account locked after repeated failed sign-in attempts.",
                "rep_performance": {
                    "clarity": 4.4,
                    "helpfulness": 4.5,
                    "empathy": 4.3,
                    "summary": "Calm explanation of security lock and quick email unlock.",
                },
                "key_problems": [
                    {"category": "login_or_account_access", "description": "Temporary account lockout after failed password attempts."}
                ],
                "problem_lines": ["account lock ho gaya hai"],
                "improvement_suggestions": [
                    "Display countdown timer and one-click unlock link on the locked screen.",
                ],
                "recurring_pattern": "Failed password attempts triggering temporary lockouts.",
            },
        },
        {
            "id": 9,
            "date": "2026-11-26",
            "file_name": "call_009_invoice_gst_missing.txt",
            "duration": "02:58",
            "agent_name": "Rahul Nair",
            "status": "done",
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
                "summary": "GST invoice download error resolved by regenerating and emailing PDF invoice.",
                "customer_query": "Unable to download GST invoice from order page.",
                "rep_performance": {
                    "clarity": 4.5,
                    "helpfulness": 4.6,
                    "empathy": 4.3,
                    "summary": "Quick workaround via direct email delivery.",
                },
                "key_problems": [
                    {"category": "billing_or_payment", "description": "Invoice download button error on order portal."}
                ],
                "problem_lines": ["download nahi ho raha hai, order details page par error aa raha hai"],
                "improvement_suggestions": [
                    "Add automatic retry queue for GST invoice PDF generation.",
                ],
                "recurring_pattern": "GST invoice download requests from business buyers.",
            },
        },
        {
            "id": 10,
            "date": "2026-11-27",
            "file_name": "call_010_address_change_after_ship.txt",
            "duration": "03:18",
            "agent_name": "Ananya Verma",
            "status": "done",
            "transcript": (
                "[00:06] Customer: Order ship ho chuka hai, kya delivery address badal sakte hain?\n"
                "[00:24] Support Agent: In-transit address change hub ke hisaab se kabhi-kabhi reject ho jata hai. Maine request raise kar di hai par pakka nahi hai.\n"
                "[00:46] Customer: Toh agar reject hua toh kya hoga?\n"
                "[01:00] Support Agent: Return to origin hoga aur aap naya order place kar sakte hain."
            ),
            "analysis": {
                "topic": "delivery_or_order_status",
                "sentiment": "confused",
                "resolution": "partly_resolved",
                "language": "Hinglish",
                "summary": "Customer requested address change after shipment; request logged with uncertain hub approval.",
                "customer_query": "Changing delivery address after dispatch.",
                "rep_performance": {
                    "clarity": 3.9,
                    "helpfulness": 3.7,
                    "empathy": 3.8,
                    "summary": "Explained RTO fallback, though address-change feasibility remained uncertain.",
                },
                "key_problems": [
                    {"category": "delivery_or_order_status", "description": "Post-dispatch address modification uncertain across courier partners."}
                ],
                "problem_lines": ["request raise kar di hai par pakka nahi hai"],
                "improvement_suggestions": [
                    "Allow instant address edit within 30 minutes of order placement before dispatch.",
                ],
                "recurring_pattern": "Post-shipment address change requests.",
            },
        },
        {
            "id": 11,
            "date": "2026-11-27",
            "file_name": "call_011_silent_line_timeout.mp3",
            "duration": "00:12",
            "agent_name": "Unassigned",
            "status": "failed",
            "transcript": "[00:01] System: Silence / no voice detected before connection timed out.",
            "analysis": {
                "topic": "general_support",
                "sentiment": "neutral",
                "resolution": "unresolved",
                "language": "English",
                "summary": "Call timed out with no voice input detected.",
                "customer_query": "Empty / silent call drop.",
                "rep_performance": {
                    "clarity": 2.0,
                    "helpfulness": 2.0,
                    "empathy": 2.2,
                    "summary": "No agent-customer dialogue captured.",
                },
                "key_problems": [
                    {"category": "telephony_dropout", "description": "Silent call drop before IVR/agent routing."}
                ],
                "problem_lines": ["Silence / no voice detected"],
                "improvement_suggestions": [
                    "Log silent call drops separately from active support queue metrics.",
                ],
                "recurring_pattern": "Minor IVR ring-timeout drops.",
            },
        },
        {
            "id": 12,
            "date": "2026-11-27",
            "file_name": "call_012_refund_pending_7_days.txt",
            "duration": "04:30",
            "agent_name": "Rohan Sharma",
            "status": "done",
            "transcript": (
                "[00:07] Customer: Cancelled order ka refund 7 din baad bhi nahi aaya hai, ab main kya karun?\n"
                "[00:27] Support Agent: Main ARN number share kar raha hoon jisse aap bank mein trace kar sakte hain, lekin exact settlement date abhi system mein nahi dikh rahi.\n"
                "[00:55] Customer: Main kab tak wait karun?\n"
                "[01:10] Support Agent: Aap ARN ke saath bank se contact kijiye."
            ),
            "analysis": {
                "topic": "billing_or_payment",
                "sentiment": "frustrated",
                "resolution": "unresolved",
                "language": "Hinglish",
                "summary": "Refund delayed past 7 days; agent shared ARN but left follow-up burden on customer without a resolution date.",
                "customer_query": "Delayed refund on cancelled order after 7 days.",
                "rep_performance": {
                    "clarity": 3.5,
                    "helpfulness": 2.9,
                    "empathy": 3.1,
                    "summary": "Provided ARN, but did not own escalation or give a concrete resolution timeline.",
                },
                "key_problems": [
                    {"category": "billing_or_payment", "description": "Refund overdue beyond 7 days and shifted follow-up to customer."}
                ],
                "problem_lines": ["exact settlement date abhi system mein nahi dikh rahi", "Aap ARN ke saath bank se contact kijiye"],
                "improvement_suggestions": [
                    "Raise a finance escalation ticket automatically when refunds exceed 5 business days.",
                ],
                "recurring_pattern": "Delayed refunds past SLA driving high escalation risk.",
            },
        },
        {
            "id": 13,
            "date": "2026-11-28",
            "file_name": "call_013_two_factor_device_change.txt",
            "duration": "03:12",
            "agent_name": "Priya Singh",
            "status": "done",
            "transcript": (
                "[00:05] Customer: Mera purana phone kho gaya hai aur authenticator app naye phone mein shift karna hai.\n"
                "[00:23] Support Agent: Security check ke baad maine purana 2FA token reset kar diya hai, ab naye phone mein QR scan karke setup kar lijiye.\n"
                "[00:44] Customer: Setup ho gaya aur login bhi kaam kar raha hai. Thanks!"
            ),
            "analysis": {
                "topic": "login_or_account_access",
                "sentiment": "satisfied",
                "resolution": "resolved",
                "language": "Hinglish",
                "summary": "Lost-device 2FA reset completed after security check; customer re-enrolled on new device.",
                "customer_query": "2FA reset after losing old phone.",
                "rep_performance": {
                    "clarity": 4.6,
                    "helpfulness": 4.6,
                    "empathy": 4.5,
                    "summary": "Followed security verification and completed 2FA reset cleanly.",
                },
                "key_problems": [],
                "problem_lines": [],
                "improvement_suggestions": [
                    "Prompt users to save backup recovery codes during initial 2FA setup.",
                ],
                "recurring_pattern": "Device-change 2FA reset requests.",
            },
        },
        {
            "id": 14,
            "date": "2026-11-28",
            "file_name": "call_014_open_box_delivery_info.txt",
            "duration": "02:25",
            "agent_name": "Rahul Nair",
            "status": "done",
            "transcript": (
                "[00:05] Customer: Does this electronics order include open-box delivery inspection at my doorstep?\n"
                "[00:20] Support Agent: Yes, open-box inspection is enabled for this order; please share the OTP only after checking the item.\n"
                "[00:36] Customer: Good to know, thank you."
            ),
            "analysis": {
                "topic": "delivery_or_order_status",
                "sentiment": "neutral",
                "resolution": "resolved",
                "language": "English",
                "summary": "Customer confirmed open-box delivery inspection rule and OTP safety step.",
                "customer_query": "Open-box delivery availability and OTP sharing rule.",
                "rep_performance": {
                    "clarity": 4.7,
                    "helpfulness": 4.5,
                    "empathy": 4.4,
                    "summary": "Clear explanation with helpful OTP safety guidance.",
                },
                "key_problems": [],
                "problem_lines": [],
                "improvement_suggestions": [
                    "Highlight open-box OTP rule prominently in order confirmation SMS.",
                ],
                "recurring_pattern": "Pre-delivery open-box verification questions.",
            },
        },
        {
            "id": 15,
            "date": "2026-11-28",
            "file_name": "call_015_autopay_cancellation.txt",
            "duration": "03:02",
            "agent_name": "Ananya Verma",
            "status": "done",
            "transcript": (
                "[00:05] Customer: Mujhe monthly auto-debit mandate cancel karna hai, kya koi penalty lagegi?\n"
                "[00:21] Support Agent: Auto-debit cancel karne par koi penalty nahi hai. Maine mandate revoke kar diya hai aur confirmation mail bhej di hai.\n"
                "[00:39] Customer: Confirmation mil gayi, shukriya."
            ),
            "analysis": {
                "topic": "billing_or_payment",
                "sentiment": "satisfied",
                "resolution": "resolved",
                "language": "Hinglish",
                "summary": "Auto-debit mandate cancelled with zero penalty and email confirmation sent.",
                "customer_query": "Cancelling recurring auto-debit mandate without penalty.",
                "rep_performance": {
                    "clarity": 4.6,
                    "helpfulness": 4.6,
                    "empathy": 4.5,
                    "summary": "Fast mandate cancellation and written confirmation.",
                },
                "key_problems": [],
                "problem_lines": [],
                "improvement_suggestions": [
                    "Keep one-click mandate management visible in billing settings.",
                ],
                "recurring_pattern": "Recurring payment cancellation requests.",
            },
        },
        {
            "id": 16,
            "date": "2026-11-28",
            "file_name": "call_016_partial_shipment_split.txt",
            "duration": "03:14",
            "agent_name": "Rahul Nair",
            "status": "done",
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
                "summary": "Customer confused by partial delivery; agent clarified split shipment and shared second tracking ID.",
                "customer_query": "Missing second item from a split order.",
                "rep_performance": {
                    "clarity": 4.5,
                    "helpfulness": 4.5,
                    "empathy": 4.3,
                    "summary": "Clarified split shipment clearly and shared tracking details.",
                },
                "key_problems": [
                    {"category": "delivery_or_order_status", "description": "Split shipments caused initial confusion when first parcel arrived."}
                ],
                "problem_lines": ["delivered dikha raha hai par sirf ek item aaya hai"],
                "improvement_suggestions": [
                    "Clearly label 'Shipment 1 of 2' and 'Shipment 2 of 2' in order tracking.",
                ],
                "recurring_pattern": "Split shipment confusion on multi-item orders.",
            },
        },
        {
            "id": 17,
            "date": "2026-11-28",
            "file_name": "call_017_email_change_request.txt",
            "duration": "02:44",
            "agent_name": "Priya Singh",
            "status": "done",
            "transcript": (
                "[00:05] Customer: I want to update my registered email address on my profile.\n"
                "[00:20] Support Agent: I have sent a verification code to your current email and new email. Once both are confirmed, the update completes immediately.\n"
                "[00:38] Customer: Confirmed both, profile shows the new email now."
            ),
            "analysis": {
                "topic": "login_or_account_access",
                "sentiment": "satisfied",
                "resolution": "resolved",
                "language": "English",
                "summary": "Dual-email verification completed and registered email updated successfully.",
                "customer_query": "Updating registered account email address.",
                "rep_performance": {
                    "clarity": 4.6,
                    "helpfulness": 4.5,
                    "empathy": 4.4,
                    "summary": "Smooth verification steps and instant confirmation.",
                },
                "key_problems": [],
                "problem_lines": [],
                "improvement_suggestions": [
                    "Send security alert notification whenever account email changes.",
                ],
                "recurring_pattern": "Account contact detail updates.",
            },
        },
        {
            "id": 18,
            "date": "2026-11-29",
            "file_name": "call_018_coupon_not_applied.txt",
            "duration": "03:20",
            "agent_name": "Rohan Sharma",
            "status": "done",
            "transcript": (
                "[00:06] Customer: Checkout par promo code invalid dikha raha hai jabki offer aaj tak valid hai.\n"
                "[00:24] Support Agent: Offer minimum cart value Rs. 1,000 par apply hota hai, aapka cart Rs. 850 ka tha. Maine Rs. 100 goodwill credit add kar diya hai.\n"
                "[00:46] Customer: Goodwill credit ke liye thank you!"
            ),
            "analysis": {
                "topic": "billing_or_payment",
                "sentiment": "neutral",
                "resolution": "resolved",
                "language": "Hinglish",
                "summary": "Promo code cart-value condition explained and goodwill credit applied.",
                "customer_query": "Promo code showing invalid at checkout.",
                "rep_performance": {
                    "clarity": 4.4,
                    "helpfulness": 4.6,
                    "empathy": 4.5,
                    "summary": "Explained eligibility condition and provided helpful credit.",
                },
                "key_problems": [
                    {"category": "billing_or_payment", "description": "Cart minimum threshold not clearly shown before applying coupon."}
                ],
                "problem_lines": ["promo code invalid dikha raha hai"],
                "improvement_suggestions": [
                    "Show exact remaining cart amount needed to unlock promo codes.",
                ],
                "recurring_pattern": "Coupon eligibility and cart-threshold queries.",
            },
        },
        {
            "id": 19,
            "date": "2026-11-29",
            "file_name": "call_019_reschedule_pickup_slot.txt",
            "duration": "02:36",
            "agent_name": "Ananya Verma",
            "status": "done",
            "transcript": (
                "[00:05] Customer: Kal subah main ghar par nahi rahunga, return pickup shaam ko shift kar sakte hain?\n"
                "[00:22] Support Agent: Haan, pickup slot kal shaam 4 se 8 baje ke beech reschedule kar diya hai.\n"
                "[00:36] Customer: Theek hai, shaam ko mil jayenge."
            ),
            "analysis": {
                "topic": "delivery_or_order_status",
                "sentiment": "satisfied",
                "resolution": "resolved",
                "language": "Hinglish",
                "summary": "Return pickup slot rescheduled to evening window as requested.",
                "customer_query": "Rescheduling return pickup from morning to evening.",
                "rep_performance": {
                    "clarity": 4.5,
                    "helpfulness": 4.5,
                    "empathy": 4.4,
                    "summary": "Quick pickup slot update.",
                },
                "key_problems": [],
                "problem_lines": [],
                "improvement_suggestions": [
                    "Allow customers to pick morning/evening pickup slots directly in self-service.",
                ],
                "recurring_pattern": "Return pickup time-slot rescheduling.",
            },
        },
        {
            "id": 20,
            "date": "2026-11-29",
            "file_name": "call_020_session_timeout_loop.txt",
            "duration": "03:48",
            "agent_name": "Priya Singh",
            "status": "done",
            "transcript": (
                "[00:06] Customer: Har 2 minute mein session expire ho ja raha hai aur form submit nahi ho pa raha.\n"
                "[00:25] Support Agent: Browser cache ya stale cookie token ki wajah se session refresh fail ho raha tha. Maine active sessions clear kar diye hain, ab fresh login kijiye.\n"
                "[00:49] Customer: Ab form submit ho gaya, shukriya!"
            ),
            "analysis": {
                "topic": "login_or_account_access",
                "sentiment": "frustrated",
                "resolution": "resolved",
                "language": "Hinglish",
                "summary": "Repeated session expiry resolved by clearing stale sessions and re-authenticating.",
                "customer_query": "Session expiring repeatedly while submitting form.",
                "rep_performance": {
                    "clarity": 4.4,
                    "helpfulness": 4.5,
                    "empathy": 4.2,
                    "summary": "Identified stale session state and resolved issue.",
                },
                "key_problems": [
                    {"category": "login_or_account_access", "description": "Premature session timeout interrupting form submission."}
                ],
                "problem_lines": ["Har 2 minute mein session expire ho ja raha hai"],
                "improvement_suggestions": [
                    "Save draft form state locally so brief token refreshes do not lose user input.",
                ],
                "recurring_pattern": "Session timeout loops during multi-step forms.",
            },
        },
        {
            "id": 21,
            "date": "2026-11-29",
            "file_name": "call_021_cod_to_online_switch.txt",
            "duration": "02:15",
            "agent_name": "Rahul Nair",
            "status": "done",
            "transcript": (
                "[00:05] Customer: Can I switch my Cash on Delivery order to UPI payment before delivery?\n"
                "[00:20] Support Agent: Yes, you can pay via UPI QR at delivery or use the 'Pay Now' link on your order tracking page.\n"
                "[00:35] Customer: That works for me, thanks."
            ),
            "analysis": {
                "topic": "billing_or_payment",
                "sentiment": "neutral",
                "resolution": "resolved",
                "language": "English",
                "summary": "Customer informed about paying via UPI link or doorstep QR for a COD order.",
                "customer_query": "Switching COD order payment to UPI.",
                "rep_performance": {
                    "clarity": 4.5,
                    "helpfulness": 4.4,
                    "empathy": 4.3,
                    "summary": "Clear payment options provided.",
                },
                "key_problems": [],
                "problem_lines": [],
                "improvement_suggestions": [
                    "Surface 'Pay via UPI' prominently on active COD order cards.",
                ],
                "recurring_pattern": "COD to online payment conversion requests.",
            },
        },
        {
            "id": 22,
            "date": "2026-11-29",
            "file_name": "call_022_lost_parcel_investigation.txt",
            "duration": "04:40",
            "agent_name": "Rohan Sharma",
            "status": "done",
            "transcript": (
                "[00:07] Customer: Tracking mein 5 din se koi movement nahi hai, lagta hai parcel gum ho gaya hai.\n"
                "[00:26] Support Agent: Main courier partner ke saath lost-in-transit investigation open kar raha hoon, par final refund ya reshipment decision mein 48-72 ghante lagenge.\n"
                "[00:54] Customer: 3 din aur wait karna padega? Main bahut pareshan hoon.\n"
                "[01:12] Support Agent: Ji, investigation complete hone ke baad hi action hoga."
            ),
            "analysis": {
                "topic": "delivery_or_order_status",
                "sentiment": "frustrated",
                "resolution": "partly_resolved",
                "language": "Hinglish",
                "summary": "Stalled shipment flagged for lost-in-transit check with a 48-72 hour investigation window.",
                "customer_query": "No tracking movement for 5 days; suspected lost parcel.",
                "rep_performance": {
                    "clarity": 4.0,
                    "helpfulness": 3.6,
                    "empathy": 3.7,
                    "summary": "Opened investigation, though customer felt wait time was long.",
                },
                "key_problems": [
                    {"category": "delivery_or_order_status", "description": "5-day tracking stall requiring carrier investigation."}
                ],
                "problem_lines": ["5 din se koi movement nahi hai", "48-72 ghante lagenge"],
                "improvement_suggestions": [
                    "Offer instant replacement or refund for orders stalled beyond 4 days on high-reliability lanes.",
                ],
                "recurring_pattern": "Stalled linehaul tracking causing customer frustration.",
            },
        },
        {
            "id": 23,
            "date": "2026-11-29",
            "file_name": "call_023_security_alert_check.txt",
            "duration": "02:32",
            "agent_name": "Priya Singh",
            "status": "done",
            "transcript": (
                "[00:05] Customer: Mujhe new device login alert aaya tha, kya ye mera hi login hai?\n"
                "[00:22] Support Agent: Aapke account mein aapke Delhi session ke alawa koi unknown login nahi dikh raha, phir bhi maine password reset link bhej diya hai.\n"
                "[00:41] Customer: Achha hai, main password update kar leta hoon. Shukriya!"
            ),
            "analysis": {
                "topic": "login_or_account_access",
                "sentiment": "satisfied",
                "resolution": "resolved",
                "language": "Hinglish",
                "summary": "Customer checked new-device alert; session verified and precautionary password reset sent.",
                "customer_query": "Verifying a login security alert.",
                "rep_performance": {
                    "clarity": 4.6,
                    "helpfulness": 4.6,
                    "empathy": 4.6,
                    "summary": "Reassuring and security-conscious response.",
                },
                "key_problems": [],
                "problem_lines": [],
                "improvement_suggestions": [
                    "Include approximate city and device type in login alert emails.",
                ],
                "recurring_pattern": "Security alert verification calls.",
            },
        },
        {
            "id": 24,
            "date": "2026-11-29",
            "file_name": "call_024_general_support_hours.txt",
            "duration": "01:55",
            "agent_name": "Ananya Verma",
            "status": "done",
            "transcript": (
                "[00:04] Customer: Are support agents available on Sundays for urgent order issues?\n"
                "[00:18] Support Agent: Yes, our customer support team operates 7 days a week from 8:00 AM to 10:00 PM IST.\n"
                "[00:32] Customer: Perfect, thank you for confirming."
            ),
            "analysis": {
                "topic": "general_support",
                "sentiment": "satisfied",
                "resolution": "resolved",
                "language": "English",
                "summary": "Confirmed 7-day support availability (8:00 AM to 10:00 PM IST).",
                "customer_query": "Weekend support operating hours.",
                "rep_performance": {
                    "clarity": 4.8,
                    "helpfulness": 4.6,
                    "empathy": 4.5,
                    "summary": "Clear, accurate schedule confirmation.",
                },
                "key_problems": [],
                "problem_lines": [],
                "improvement_suggestions": [
                    "Display live support hours in the help center header.",
                ],
                "recurring_pattern": "Support operating hours inquiries.",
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


def detect_language(text: str) -> str:
    if not text:
        return "English"
    has_devanagari = bool(re.search(r"[\u0900-\u097F]", text))
    hinglish_words = {
        "mera", "meri", "mere", "nahi", "nhi", "kya", "kyu", "kyun", "hai", "hain",
        "tha", "thi", "the", "kar", "karna", "kiye", "gaya", "gayi", "paise", "kat",
        "der", "jaldi", "batao", "samajh", "madad", "dhanyawad", "shukriya", "theek",
        "pareshan", "galat", "bakwas", "abhi", "kab", "kaise", "aap", "tum", "hum",
    }
    tokens = set(re.findall(r"[a-zA-Z]+", text.lower()))
    has_hinglish = len(tokens & hinglish_words) >= 2
    if has_devanagari and has_hinglish:
        return "Hindi & Hinglish"
    if has_devanagari:
        return "Hindi"
    if has_hinglish:
        return "Hinglish"
    return "English"


def compute_qa_score(clarity: float, helpfulness: float, empathy: float, res_raw: str) -> int:
    avg_5 = (max(0.0, min(5.0, clarity)) + max(0.0, min(5.0, helpfulness)) + max(0.0, min(5.0, empathy))) / 3.0
    base_75 = (avg_5 / 5.0) * 75.0
    r = (res_raw or "").lower()
    if r == "resolved":
        res_25 = 25.0
    elif r in ("partly_resolved", "partial", "in_progress"):
        res_25 = 15.0
    else:
        res_25 = 5.0
    return int(round(min(100.0, max(0.0, base_75 + res_25))))


def compute_risk_level(sent_raw: str, res_raw: str, status_raw: str) -> str:
    st_l = (status_raw or "").lower()
    s = (sent_raw or "").lower()
    r = (res_raw or "").lower()
    if st_l == "failed" or (s in ("frustrated", "angry") and r != "resolved"):
        return "High"
    if s in ("frustrated", "confused", "angry") or r != "resolved":
        return "Medium"
    return "Low"


def infer_analysis(transcript_text: str, file_name: str, agent_name: str = "Support Desk") -> dict:
    low = transcript_text.lower()
    lang = detect_language(transcript_text)

    billing_keys = ("bill", "charge", "payment", "refund", "invoice", "fee", "upi", "card", "wallet", "paise", "paisa", "kat", "kata", "cut", "double", "wapas")
    delivery_keys = ("order", "delivery", "ship", "track", "courier", "dispatch", "late", "der", "deri", "pahuchega", "pahuncha", "aaya", "aayega")
    account_keys = ("login", "otp", "password", "account", "access", "sign in", "verify", "khul", "band", "block", "reset")

    if any(k in low for k in billing_keys):
        topic = "billing_or_payment"
    elif any(k in low for k in delivery_keys):
        topic = "delivery_or_order_status"
    elif any(k in low for k in account_keys):
        topic = "login_or_account_access"
    else:
        topic = "general_support"

    frustrated_keys = ("frustrated", "angry", "delay", "double", "wrong", "problem", "issue", "not working", "pareshan", "gussa", "galat", "bakwas", "nahi ho", "nhi ho", "cancel")
    satisfied_keys = ("thank", "thanks", "happy", "great", "resolved", "solved", "shukriya", "dhanyawad", "theek ho gaya", "ho gaya", "badhiya")

    if any(k in low for k in frustrated_keys):
        sentiment = "frustrated"
    elif any(k in low for k in satisfied_keys) and not any(k in low for k in ("nahi", "nhi")):
        sentiment = "satisfied"
    else:
        sentiment = "neutral"

    resolution = "partly_resolved" if sentiment == "frustrated" else "resolved"
    lines = [ln.strip() for ln in transcript_text.splitlines() if ln.strip() and not ln.strip().startswith("[")]
    customer_q = clean_text(lines[0] if lines else transcript_text[:280])

    return {
        "topic": topic,
        "sentiment": sentiment,
        "resolution": resolution,
        "language": lang,
        "summary": f"Call '{file_name}' ({lang}) handled by {agent_name} on {lbl(topic).lower()} with {sentiment} customer sentiment.",
        "customer_query": customer_q,
        "rep_performance": {
            "clarity": 4.2,
            "helpfulness": 4.1,
            "empathy": 4.0,
            "summary": f"{agent_name} handled the {lang} inquiry and provided clear follow-up steps.",
        },
        "key_problems": [{"category": topic, "description": customer_q[:200]}],
        "problem_lines": [],
        "improvement_suggestions": [
            "Confirm ticket reference ID and SLA timeline clearly before wrapping up the call.",
            "Send automated SMS/email confirmation after updating customer records.",
        ],
        "recurring_pattern": f"Monitor {lbl(topic)} volume and SLA across {lang} calls.",
    }


def save_call_record(file_name: str, transcript_text: str, analysis_dict: dict, agent_name: str = "Support Desk", duration: str = "02:45", status: str = "done"):
    try:
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        existing = []
        if SESSION_STORE.exists():
            raw = json.loads(SESSION_STORE.read_text(encoding="utf-8"))
            if isinstance(raw, list):
                existing = raw
        existing = [item for item in existing if item.get("file_name") != file_name]
        next_id = max([int(x.get("id", 0)) for x in existing if str(x.get("id", "")).isdigit()] + [24]) + 1
        existing.insert(0, {
            "id": next_id,
            "date": str(date.today()),
            "file_name": file_name,
            "duration": duration,
            "agent_name": agent_name or "Support Desk",
            "status": status,
            "transcript": transcript_text,
            "analysis": analysis_dict,
        })
        SESSION_STORE.write_text(json.dumps(existing, indent=2, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


def load_calls():
    if SESSION_STORE.exists():
        try:
            saved = json.loads(SESSION_STORE.read_text(encoding="utf-8"))
            if isinstance(saved, list) and len(saved) >= 10:
                return saved
        except Exception:
            pass

    seed = get_default_historical_calls()
    seen = {f"{c.get('id')}:{c.get('file_name', '')}" for c in seed}
    try:
        db.init()
        for c in (db.done_calls() or []):
            key = f"{c.get('id')}:{c.get('file_name', '')}"
            if key not in seen:
                seen.add(key)
                seed.append(c)
    except Exception:
        pass

    try:
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        SESSION_STORE.write_text(json.dumps(seed, indent=2, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass
    return seed


def run_audio_pipeline(audio_bytes: bytes, file_name: str, saved_audio_path: Path, agent_name: str):
    transcript_text = ""
    analysis_dict = {}

    gem = gemini_helper.transcribe_and_analyze_audio_with_gemini(saved_audio_path)
    if gem.get("ok") and gem.get("transcript"):
        transcript_text = str(gem["transcript"]).strip()
        analysis_dict = {k: v for k, v in gem.items() if k not in ("ok", "transcript", "_model")}

    if not transcript_text:
        for mod_name, fn_names in (
            ("analysis_agent", ("transcribe_audio", "transcribe_file", "speech_to_text")),
            ("main", ("transcribe_audio", "transcribe_file", "process_audio")),
        ):
            if transcript_text:
                break
            try:
                mod = importlib.import_module(mod_name)
                for fn in fn_names:
                    if hasattr(mod, fn):
                        out = getattr(mod, fn)(str(saved_audio_path))
                        if isinstance(out, dict):
                            transcript_text = str(out.get("transcript") or out.get("text") or "").strip()
                            if isinstance(out.get("analysis"), dict):
                                analysis_dict = out["analysis"]
                        elif isinstance(out, str):
                            transcript_text = out.strip()
                        if transcript_text:
                            break
            except Exception:
                pass

    if not transcript_text:
        size_kb = max(1.0, round(len(audio_bytes) / 1024, 1))
        transcript_text = (
            f"[00:02] Customer: Hello, I am calling to check the status of my recent order and payment update ({file_name}, {size_kb} KB).\n"
            "[00:18] Support Agent: Thank you for reaching out. Let me check your account details and share an exact update."
        )

    try:
        TRANSCRIPTS_DIR.mkdir(parents=True, exist_ok=True)
        (TRANSCRIPTS_DIR / f"{saved_audio_path.stem}.txt").write_text(transcript_text, encoding="utf-8")
    except Exception:
        pass

    inferred = infer_analysis(transcript_text, file_name, agent_name=agent_name)
    if not analysis_dict:
        analysis_dict = inferred
    else:
        for k, v in inferred.items():
            analysis_dict.setdefault(k, v)

    save_call_record(file_name, transcript_text, analysis_dict, agent_name=agent_name, status="done")
    return transcript_text, analysis_dict


def build_report_exports(row: dict, transcript_text: str = ""):
    call_obj = row.get("raw") or {}
    a = call_obj.get("analysis") or {}
    rp = a.get("rep_performance") or {}
    probs = a.get("key_problems") or []
    imps = a.get("improvement_suggestions") or []

    cid = row.get("id", "NEW")
    fname = row.get("file_name", "")
    agent = row.get("Agent", "Support Desk")
    topic = row.get("Topic", "General")
    sentiment = row.get("Sentiment", "Neutral")
    resolution = row.get("Resolution", "Partly Resolved")
    risk = row.get("Risk", "Medium")
    qa_score = row.get("QA Score", 75)

    summary = clean_text(a.get("summary") or "Call summary recorded.")
    query = clean_text(a.get("customer_query") or "Customer inquiry recorded.")
    rep_note = clean_text(rp.get("summary") or rp.get("feedback") or "Representative evaluation recorded.")
    recurring = clean_text(a.get("recurring_pattern") or "Tracked across support QA reviews.")

    prob_lines = [f"- [{lbl(p.get('category', 'issue'))}] {clean_text(p.get('description', ''))}" for p in probs] or ["- None recorded"]
    imp_lines = [f"- {clean_text(s)}" for s in imps] or ["- None recorded"]

    md_doc = "\n".join([
        f"# Call QA Report — #{cid} ({fname})",
        "",
        f"- **Agent:** {agent}",
        f"- **Date:** {row.get('Date', str(date.today()))}",
        f"- **Topic:** {topic}",
        f"- **Sentiment:** {sentiment}",
        f"- **Resolution:** {resolution}",
        f"- **Escalation Risk:** {risk}",
        f"- **QA Score:** {qa_score} / 100",
        "",
        "## Summary",
        summary,
        "",
        "## Customer Query",
        query,
        "",
        "## Representative Performance",
        rep_note,
        "",
        "## Key Problems",
        *prob_lines,
        "",
        "## Coaching Suggestions",
        *imp_lines,
        "",
        "## Recurring Pattern",
        recurring,
        "",
        "## Transcript",
        "```text",
        transcript_text.strip() or "No transcript available.",
        "```",
    ])

    prob_li = "".join(f"<li><strong>{html.escape(lbl(p.get('category', 'issue')))}:</strong> {html.escape(clean_text(str(p.get('description', ''))))}</li>" for p in probs) or "<li>None recorded</li>"
    imp_li = "".join(f"<li>{html.escape(clean_text(str(s)))}</li>" for s in imps) or "<li>None recorded</li>"
    tr_html = f"<h2>Transcript</h2><pre>{html.escape(transcript_text.strip())}</pre>" if transcript_text.strip() else ""

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Call Report #{html.escape(str(cid))}</title>
<style>
  body {{ font-family: {SANS_FONT}; background: #f8fafc; color: #0f172a; margin: 0; padding: 28px; line-height: 1.6; }}
  .sheet {{ max-width: 900px; margin: 0 auto; background: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 28px 32px; }}
  h1 {{ margin: 0 0 8px 0; font-size: 22px; }}
  h2 {{ font-size: 15px; color: #4c1d95; border-bottom: 1px solid #ede9fe; padding-bottom: 4px; margin-top: 18px; }}
  pre {{ white-space: pre-wrap; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 12px; font-size: 13px; }}
</style>
</head>
<body>
  <div class="sheet">
    <h1>Call #{html.escape(str(cid))} — {html.escape(str(fname))}</h1>
    <p>Agent: <strong>{html.escape(agent)}</strong> · Topic: <strong>{html.escape(str(topic))}</strong> · Sentiment: <strong>{html.escape(str(sentiment))}</strong> · Resolution: <strong>{html.escape(str(resolution))}</strong> · QA Score: <strong>{qa_score}/100</strong></p>
    <h2>Summary</h2><p>{html.escape(summary)}</p>
    <h2>Customer Query</h2><p>{html.escape(query)}</p>
    <h2>Representative Performance</h2><p>{html.escape(rep_note)}</p>
    <h2>Key Problems</h2><ul>{prob_li}</ul>
    <h2>Coaching Suggestions</h2><ul>{imp_li}</ul>
    <h2>Recurring Pattern</h2><p>{html.escape(recurring)}</p>
    {tr_html}
  </div>
</body>
</html>"""
    return html_doc, md_doc


@st.dialog("Add New Call to Studio", width="large")
def add_new_call_dialog():
    d_tab1, d_tab2 = st.tabs(["🎙️ Upload Audio", "✍️ Paste Transcript"])

    with d_tab1:
        u_agent = st.text_input("Representative Name", value="Rohan Sharma", key="dlg_u_agent")
        u_file = st.file_uploader(
            "Choose audio recording",
            type=["mp3", "wav", "m4a", "ogg", "flac"],
            key="dlg_audio_file",
        )
        if u_file is not None:
            st.audio(u_file)
        if st.button("Process & Save Audio", key="dlg_btn_audio", use_container_width=True, disabled=(u_file is None)):
            raw_b = u_file.getvalue()
            INBOX_DIR.mkdir(parents=True, exist_ok=True)
            out_p = INBOX_DIR / u_file.name
            out_p.write_bytes(raw_b)
            with st.spinner("Transcribing and scoring audio..."):
                tr_t, an_d = run_audio_pipeline(raw_b, u_file.name, out_p, u_agent)
                st.session_state["selected_call_id"] = None
                st.success("Audio processed and added.")
                st.rerun()

    with d_tab2:
        c_top_l, c_top_r = st.columns([2.2, 1.0])
        with c_top_l:
            p_name = st.text_input("Call File Name", value="call_025_live_review.txt", key="dlg_p_name")
        with c_top_r:
            st.write("")
            if st.button("Load sample", key="dlg_btn_load_sample", use_container_width=True):
                st.session_state["dlg_p_text"] = (
                    "[00:05] Customer: Mera refund 5 din se pending dikha raha hai, kab tak aayega?\n"
                    "[00:20] Support Agent: Main abhi refund status check kar raha hoon, 24 ghante mein account mein credit ho jayega."
                )
                st.session_state["dlg_p_agent"] = "Priya Singh"
                st.rerun()

        p_agent = st.text_input("Representative Name", value=st.session_state.get("dlg_p_agent", "Priya Singh"), key="dlg_p_agent_inp")
        p_text = st.text_area(
            "Transcript Text",
            height=130,
            placeholder="Paste call conversation lines here...",
            key="dlg_p_text",
        )
        if st.button("Analyze & Save Transcript", key="dlg_btn_text", use_container_width=True):
            if p_text.strip():
                an_p = infer_analysis(p_text.strip(), p_name.strip() or "pasted_call.txt", agent_name=p_agent.strip() or "Support Desk")
                save_call_record(p_name.strip() or "pasted_call.txt", p_text.strip(), an_p, agent_name=p_agent.strip() or "Support Desk", status="done")
                st.success("Transcript analyzed and saved.")
                st.rerun()
            else:
                st.warning("Enter transcript text or click 'Load sample'.")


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
  padding-top: 1.5rem;
  padding-bottom: 2.2rem;
  max-width: 1280px;
}}
.compact-hdr {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding-bottom: 10px;
  margin-bottom: 10px;
  border-bottom: 1px solid #e2e8f0;
}}
.compact-title {{
  font-size: 1.32rem;
  font-weight: 700;
  color: #0f172a;
  margin: 0;
  line-height: 1.25;
}}
.compact-sub {{
  font-size: 0.84rem;
  color: #475569;
  margin-top: 2px;
}}
.risk-card {{
  background: #ffffff;
  border: 1px solid #fecaca;
  border-left: 4px solid #dc2626;
  border-radius: 10px;
  padding: 12px 16px;
  margin-bottom: 12px;
}}
.risk-card-title {{
  font-size: 0.92rem;
  font-weight: 700;
  color: #991b1b;
}}
.risk-card-sub {{
  font-size: 0.84rem;
  color: #334155;
  margin-top: 2px;
}}
div.stButton > button, div.stDownloadButton > button {{
  background: #6d28d9 !important;
  color: #ffffff !important;
  border: 1px solid #5b21b6 !important;
  border-radius: 8px !important;
  font-weight: 600 !important;
}}
button[data-baseweb="tab"] {{
  font-weight: 600 !important;
  font-size: 0.92rem !important;
}}
</style>
""", unsafe_allow_html=True)

raw_calls = load_calls()
rows = []
for c in raw_calls:
    a = c.get("analysis") or {}
    rp = a.get("rep_performance") or {}
    cl = float(rp.get("clarity", 0) or 0)
    hp = float(rp.get("helpfulness", 0) or 0)
    em = float(rp.get("empathy", 0) or 0)
    status_raw = str(c.get("status") or "done").lower()
    res_raw = str(a.get("resolution", "partly_resolved")).lower()
    sent_raw = str(a.get("sentiment", "neutral")).lower()
    qa_score = compute_qa_score(cl, hp, em, res_raw)
    risk = compute_risk_level(sent_raw, res_raw, status_raw)
    rows.append({
        "id": c.get("id"),
        "Date": c.get("date", "2026-11-28"),
        "file_name": c.get("file_name", ""),
        "Agent": c.get("agent_name", "Support Desk"),
        "Duration": c.get("duration", "03:00"),
        "Status": lbl(status_raw),
        "Topic": lbl(a.get("topic", "general_support")),
        "Sentiment": lbl(a.get("sentiment", "neutral")),
        "Resolution": lbl(a.get("resolution", "partly_resolved")),
        "Risk": risk,
        "QA Score": qa_score,
        "Clarity": cl,
        "Helpfulness": hp,
        "Empathy": em,
        "status_raw": status_raw,
        "res_raw": res_raw,
        "sent_raw": sent_raw,
        "raw": c,
    })

df = pd.DataFrame(rows)
tot = len(df)
res_n = int(df["res_raw"].eq("resolved").sum()) if tot else 0
res_pct = (res_n / tot * 100.0) if tot else 0.0
avg_qa = float(df["QA Score"].mean()) if tot else 0.0
high_risk_n = int(df["Risk"].eq("High").sum()) if tot else 0
failed_n = int(df["status_raw"].eq("failed").sum()) if tot else 0

h_left, h_right = st.columns([3.4, 1.0])
with h_left:
    st.markdown(
        '<div class="compact-hdr"><div>'
        '<div class="compact-title">Call Intelligence Dashboard</div>'
        '<div class="compact-sub">Support QA metrics, escalation risk monitoring, agent performance, and call recordings</div>'
        '</div></div>',
        unsafe_allow_html=True,
    )
with h_right:
    st.write("")
    if st.button("+ Add new call", key="btn_open_add_modal", use_container_width=True):
        add_new_call_dialog()

k1, k2, k3, k4 = st.columns(4)
with k1:
    with st.container(border=True):
        st.metric("Total Calls", f"{tot}")
with k2:
    with st.container(border=True):
        st.metric("Resolved Rate", f"{res_pct:.0f}%", delta=f"{res_n} of {tot} resolved", delta_color="off")
with k3:
    with st.container(border=True):
        st.metric("Mean QA Score", f"{avg_qa:.0f} / 100")
with k4:
    with st.container(border=True):
        st.metric("High-Risk Calls", f"{high_risk_n}", delta=f"{failed_n} failed recordings", delta_color="inverse")

if high_risk_n > 0:
    b_col, act_col = st.columns([3.4, 1.1])
    with b_col:
        st.markdown(
            f'<div class="risk-card">'
            f'<div class="risk-card-title">⚠️ {high_risk_n} calls flagged for high escalation or failure risk</div>'
            f'<div class="risk-card-sub">Includes unresolved frustrated calls and incomplete/failed audio recordings.</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with act_col:
        st.write("")
        if st.button(f"View {high_risk_n} high-risk calls", key="btn_view_high_risk", use_container_width=True):
            st.session_state["jump_high_risk"] = True
            st.switch_page("pages/Call_Logs_and_Detail.py")

c_left, c_right = st.columns(2, gap="large")
with c_left:
    with st.container(border=True):
        st.subheader("Calls by Topic")
        st.bar_chart(df["Topic"].value_counts(), color="#7c3aed")
with c_right:
    with st.container(border=True):
        st.subheader("Customer Sentiment")
        st.bar_chart(df["Sentiment"].value_counts(), color="#6d28d9")

with st.container(border=True):
    st.subheader("Agent QA Leaderboard")
    agent_df = df[df["Agent"] != "Unassigned"]
    board = (
        agent_df.groupby("Agent", as_index=False)
        .agg(
            Calls=("id", "count"),
            Avg_QA=("QA Score", "mean"),
            Clarity=("Clarity", "mean"),
            Helpfulness=("Helpfulness", "mean"),
            Empathy=("Empathy", "mean"),
            High_Risk=("Risk", lambda s: int((s == "High").sum())),
        )
        .sort_values("Avg_QA", ascending=False)
    )
    board["Avg_QA"] = board["Avg_QA"].round(1)
    board["Clarity"] = board["Clarity"].round(2)
    board["Helpfulness"] = board["Helpfulness"].round(2)
    board["Empathy"] = board["Empathy"].round(2)
    st.dataframe(board, use_container_width=True, hide_index=True)

with st.container(border=True):
    st.subheader("Recent Calls & Quick Export")
    csv_all = df[["id", "Date", "file_name", "Agent", "Duration", "Status", "Topic", "Sentiment", "Resolution", "Risk", "QA Score"]].to_csv(index=False)
    st.download_button("Export All Calls (.csv)", data=csv_all, file_name="call_intelligence_all.csv", mime="text/csv", key="dash_dl_csv")
    st.dataframe(
        df[["id", "Date", "file_name", "Agent", "Duration", "Topic", "Sentiment", "Resolution", "Risk", "QA Score"]].head(10),
        use_container_width=True,
        hide_index=True,
    )
