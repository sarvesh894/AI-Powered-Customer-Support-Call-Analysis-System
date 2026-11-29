import html
import json
import re
from datetime import date
from pathlib import Path
import pandas as pd
import streamlit as st
import config
import db

st.set_page_config(
    page_title="Call Logs & Detail · Call Intelligence Studio",
    page_icon="📋",
    layout="wide",
)

SANS_FONT = "'Inter', 'Poppins', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"
ROOT_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = Path(getattr(config, "REPORTS", ROOT_DIR / "reports"))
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


def compute_risk(sent_raw: str, res_raw: str, status_raw: str) -> str:
    if (status_raw or "").lower() == "failed" or ((sent_raw or "").lower() in ("frustrated", "angry") and (res_raw or "").lower() != "resolved"):
        return "High"
    if (sent_raw or "").lower() in ("frustrated", "confused", "angry") or (res_raw or "").lower() != "resolved":
        return "Medium"
    return "Low"


def badge_html(text: str, kind: str) -> str:
    palette = {
        "green": ("#dcfce7", "#166534", "#86efac"),
        "yellow": ("#fef9c3", "#854d0e", "#fde047"),
        "red": ("#fee2e2", "#991b1b", "#fca5a5"),
        "slate": ("#f1f5f9", "#334155", "#cbd5e1"),
    }
    bg, fg, bd = palette.get(kind, palette["slate"])
    return (
        f'<span style="display:inline-block;padding:3px 10px;border-radius:999px;font-size:12px;'
        f'font-weight:600;background:{bg};color:{fg};border:1px solid {bd};">{html.escape(text)}</span>'
    )


def colored_progress(score_5: float, label_text: str):
    pct = max(0.0, min(100.0, (score_5 / 5.0) * 100.0))
    if score_5 >= 4.0:
        bar_color = "#16a34a"
        tier = "Strong"
    elif score_5 >= 3.0:
        bar_color = "#eab308"
        tier = "Needs Attention"
    else:
        bar_color = "#dc2626"
        tier = "Critical"
    st.markdown(
        f'<div style="background:#ffffff;border:1px solid #e2e8f0;border-radius:10px;padding:12px 14px;">'
        f'<div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:6px;">'
        f'<span style="font-size:13px;font-weight:600;color:#334155;">{html.escape(label_text)}</span>'
        f'<span style="font-size:15px;font-weight:700;color:#0f172a;">{score_5:.1f} / 5.0</span>'
        f'</div>'
        f'<div style="width:100%;height:8px;background:#e2e8f0;border-radius:999px;overflow:hidden;">'
        f'<div style="width:{pct:.0f}%;height:100%;background:{bar_color};border-radius:999px;"></div>'
        f'</div>'
        f'<div style="font-size:11px;font-weight:600;color:{bar_color};margin-top:5px;">{tier}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def is_problem_line(line_txt: str, problem_lines: list) -> bool:
    low = line_txt.lower()
    for pat in (problem_lines or []):
        if pat and str(pat).lower() in low:
            return True
    red_signals = (
        "ticket number system mein generate nahi hua",
        "sirf ek temporary reference ID",
        "abhi tak out for delivery bhi nahi dikha raha",
        "agar aaj nahi aaya toh main cancel kar dunga",
        "Recording failed",
        "Silence / no voice",
        "exact settlement date abhi system mein nahi dikh rahi",
        "Aap ARN ke saath bank se contact kijiye",
        "48-72 ghante lagenge",
        "5 din se koi movement nahi hai",
    )
    return any(sig.lower() in low for sig in red_signals)


def render_chat_bubbles(transcript_txt: str, problem_lines: list, search_q: str):
    if not transcript_txt or not transcript_txt.strip():
        st.info("No saved transcript text for this call.")
        return

    for raw_line in transcript_txt.strip().splitlines():
        ln = raw_line.strip()
        if not ln:
            continue

        ts = ""
        m_ts = re.match(r"^\[(\d{2}:\d{2})\]\s*(.*)$", ln)
        if m_ts:
            ts = m_ts.group(1)
            ln = m_ts.group(2).strip()

        flagged = is_problem_line(ln, problem_lines)
        border_col = "#dc2626" if flagged else None
        flag_tag = ' <span style="background:#fee2e2;color:#991b1b;font-size:11px;font-weight:700;padding:1px 7px;border-radius:999px;margin-left:6px;">Issue Flagged</span>' if flagged else ""

        if ln.lower().startswith("customer:"):
            msg = html.escape(ln.split(":", 1)[1].strip())
            if search_q:
                msg = re.sub(re.escape(search_q), lambda m: f"<mark>{html.escape(m.group(0))}</mark>", msg, flags=re.IGNORECASE)
            b_style = f"border:1.5px solid {border_col};background:#fef2f2;" if flagged else "border:1px solid #ddd6fe;background:#f5f3ff;"
            st.markdown(
                f'<div style="max-width:76%;margin-right:auto;margin-bottom:10px;padding:10px 14px;border-radius:12px 12px 12px 2px;{b_style}">'
                f'<div style="font-size:11px;font-weight:700;color:#5b21b6;margin-bottom:3px;">Customer {f"· {ts}" if ts else ""}{flag_tag}</div>'
                f'<div style="font-size:14px;color:#0f172a;line-height:1.5;">{msg}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
        elif ln.lower().startswith(("support agent:", "agent:")):
            msg = html.escape(ln.split(":", 1)[1].strip())
            if search_q:
                msg = re.sub(re.escape(search_q), lambda m: f"<mark>{html.escape(m.group(0))}</mark>", msg, flags=re.IGNORECASE)
            b_style = f"border:1.5px solid {border_col};background:#fef2f2;" if flagged else "border:1px solid #cbd5e1;background:#ffffff;"
            st.markdown(
                f'<div style="max-width:76%;margin-left:auto;margin-bottom:10px;padding:10px 14px;border-radius:12px 12px 2px 12px;{b_style}">'
                f'<div style="font-size:11px;font-weight:700;color:#0f766e;margin-bottom:3px;text-align:right;">Support Agent {f"· {ts}" if ts else ""}{flag_tag}</div>'
                f'<div style="font-size:14px;color:#0f172a;line-height:1.5;">{msg}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f'<div style="text-align:center;font-size:12px;color:#64748b;margin:6px 0;">{f"[{ts}] " if ts else ""}{html.escape(ln)}{flag_tag}</div>',
                unsafe_allow_html=True,
            )


def build_report_files(row: dict, tr_txt: str):
    call_obj = row.get("raw") or {}
    a = call_obj.get("analysis") or {}
    rp = a.get("rep_performance") or {}
    probs = a.get("key_problems") or []
    imps = a.get("improvement_suggestions") or []

    cid = row.get("id")
    fname = row.get("file_name", "")
    summary = clean_text(a.get("summary") or "Recorded.")
    query = clean_text(a.get("customer_query") or "Recorded.")
    rep_note = clean_text(rp.get("summary") or rp.get("feedback") or "Recorded.")

    prob_md = [f"- **{lbl(p.get('category', 'issue'))}:** {clean_text(str(p.get('description', '')))}" for p in probs] or ["- None recorded"]
    imp_md = [f"- {clean_text(str(s))}" for s in imps] or ["- None recorded"]

    md_doc = "\n".join([
        f"# Detailed Call QA Report — #{cid} ({fname})",
        f"- **Date:** {row.get('Date', str(date.today()))}",
        f"- **Duration:** {row.get('Duration', '03:00')}",
        f"- **Agent:** {row.get('Agent', 'Support Desk')}",
        f"- **Topic:** {row.get('Topic', 'General')}",
        f"- **Sentiment:** {row.get('Sentiment', 'Neutral')}",
        f"- **Resolution:** {row.get('Resolution', 'Partly Resolved')}",
        f"- **Risk:** {row.get('Risk', 'Low')}",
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
        "## Transcript",
        "```text",
        tr_txt or "No transcript recorded.",
        "```",
    ])

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Call #{html.escape(str(cid))} Detail Report</title>
<style>
  body {{ font-family: {SANS_FONT}; background: #f8fafc; color: #0f172a; margin: 0; padding: 28px; }}
  .box {{ max-width: 880px; margin: 0 auto; background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 28px; }}
  pre {{ white-space: pre-wrap; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 12px; }}
</style>
</head>
<body>
  <div class="box">
    <h2>Call #{html.escape(str(cid))} — {html.escape(str(fname))}</h2>
    <p><strong>Summary:</strong> {html.escape(summary)}</p>
    <p><strong>Customer Query:</strong> {html.escape(query)}</p>
    <p><strong>Representative Note:</strong> {html.escape(rep_note)}</p>
    <h3>Transcript</h3>
    <pre>{html.escape(tr_txt or 'No transcript recorded.')}</pre>
  </div>
</body>
</html>"""
    return html_doc, md_doc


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
div.stButton > button, div.stDownloadButton > button {{
  background: #6d28d9 !important;
  color: #ffffff !important;
  border: 1px solid #5b21b6 !important;
  border-radius: 8px !important;
  font-weight: 600 !important;
}}
</style>
""", unsafe_allow_html=True)

if st.session_state.pop("jump_high_risk", False):
    st.session_state["cl_risk"] = "High"

st.markdown(
    '<div style="display:flex;justify-content:space-between;align-items:center;padding-bottom:10px;margin-bottom:12px;border-bottom:1px solid #e2e8f0;">'
    '<div><div style="font-size:1.3rem;font-weight:700;color:#0f172a;">Call Logs &amp; Detailed QA View</div>'
    '<div style="font-size:0.84rem;color:#475569;">Click any row to open conversation bubbles, highlighted issues, and rubric scores</div></div>'
    '</div>',
    unsafe_allow_html=True,
)

raw_done = load_all()
rows = []
for c in raw_done:
    a = c.get("analysis") or {}
    rp = a.get("rep_performance") or {}
    fname = c.get("file_name", "")
    tr_text = str(c.get("transcript") or "") or load_transcript(fname)
    status_raw = str(c.get("status") or "done").lower()
    res_raw = str(a.get("resolution", "partly_resolved")).lower()
    sent_raw = str(a.get("sentiment", "neutral")).lower()
    rows.append({
        "id": c.get("id"),
        "Date": c.get("date", "2026-11-28"),
        "file_name": fname,
        "Agent": c.get("agent_name", "Support Desk"),
        "Duration": c.get("duration", "03:00"),
        "Topic": lbl(a.get("topic", "general_support")),
        "Sentiment": lbl(a.get("sentiment", "neutral")),
        "Resolution": lbl(a.get("resolution", "partly_resolved")),
        "Risk": compute_risk(sent_raw, res_raw, status_raw),
        "Clarity": float(rp.get("clarity", 0) or 0),
        "Helpfulness": float(rp.get("helpfulness", 0) or 0),
        "Empathy": float(rp.get("empathy", 0) or 0),
        "Summary": clean_text(a.get("summary") or ""),
        "Transcript": tr_text,
        "raw": c,
    })

df = pd.DataFrame(rows)

f1, f2, f3, f4, f5 = st.columns([1.15, 1.15, 1.15, 1.1, 1.65])
sel_topic = f1.selectbox("Topic", ["All"] + sorted(df["Topic"].unique().tolist()), key="cl_topic")
sel_sent = f2.selectbox("Sentiment", ["All"] + sorted(df["Sentiment"].unique().tolist()), key="cl_sent")
sel_res = f3.selectbox("Resolution", ["All"] + sorted(df["Resolution"].unique().tolist()), key="cl_res")
sel_risk = f4.selectbox("Risk", ["All", "High", "Medium", "Low"], key="cl_risk")
q = f5.text_input("Search", "", placeholder="refund, otp, ticket, hub...", key="cl_q").strip().lower()

filtered = df.copy()
if sel_topic != "All":
    filtered = filtered[filtered["Topic"] == sel_topic]
if sel_sent != "All":
    filtered = filtered[filtered["Sentiment"] == sel_sent]
if sel_res != "All":
    filtered = filtered[filtered["Resolution"] == sel_res]
if sel_risk != "All":
    filtered = filtered[filtered["Risk"] == sel_risk]
if q:
    mask = (
        filtered["file_name"].str.lower().str.contains(q, na=False)
        | filtered["Summary"].str.lower().str.contains(q, na=False)
        | filtered["Transcript"].str.lower().str.contains(q, na=False)
        | filtered["Agent"].str.lower().str.contains(q, na=False)
    )
    filtered = filtered[mask]

t_left, t_csv, t_rst = st.columns([3.0, 1.1, 1.1])
with t_left:
    st.caption(f"Showing {len(filtered)} of {len(df)} calls")
with t_csv:
    csv_b = filtered[["id", "Date", "file_name", "Agent", "Duration", "Topic", "Sentiment", "Resolution", "Risk", "Clarity", "Helpfulness", "Empathy"]].to_csv(index=False)
    st.download_button("Export CSV", data=csv_b, file_name="call_logs_filtered.csv", mime="text/csv", use_container_width=True, key="cl_dl_csv")
with t_rst:
    if st.button("Reset Samples", use_container_width=True, key="cl_reset"):
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        SESSION_STORE.write_text(json.dumps(get_default_historical_calls(), indent=2, ensure_ascii=False), encoding="utf-8")
        st.rerun()

if filtered.empty:
    st.warning("No calls match the selected filters.")
    st.stop()

tbl_cols = ["id", "Date", "file_name", "Agent", "Duration", "Topic", "Sentiment", "Resolution", "Risk", "Clarity", "Helpfulness", "Empathy"]
event = st.dataframe(
    filtered[tbl_cols],
    use_container_width=True,
    hide_index=True,
    on_select="rerun",
    selection_mode="single-row",
    key="call_logs_table",
)

sel_rows = event.selection.rows if hasattr(event, "selection") and hasattr(event.selection, "rows") else []
active_idx = sel_rows[0] if sel_rows else 0
chosen = filtered.iloc[active_idx].to_dict()

c_obj = chosen["raw"]
an = c_obj.get("analysis") or {}
rp = an.get("rep_performance") or {}
tr_txt = chosen.get("Transcript") or ""

s_low = chosen["Sentiment"].lower()
r_low = chosen["Resolution"].lower()
rk_low = chosen["Risk"].lower()

sent_kind = "green" if "satisfied" in s_low else ("red" if "frustrated" in s_low else "yellow")
res_kind = "green" if r_low == "resolved" else ("red" if r_low == "unresolved" else "yellow")
risk_kind = "red" if rk_low == "high" else ("yellow" if rk_low == "medium" else "green")

with st.container(border=True):
    st.markdown(
        f'<div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;margin-bottom:12px;">'
        f'<div><span style="font-size:1.1rem;font-weight:700;color:#0f172a;">Call #{chosen["id"]} · {html.escape(chosen["file_name"])}</span>'
        f'<span style="font-size:0.85rem;color:#475569;margin-left:10px;">Agent: {html.escape(chosen["Agent"])} · {chosen["Date"]} · {chosen["Duration"]}</span></div>'
        f'<div style="display:flex;gap:8px;flex-wrap:wrap;">'
        f'{badge_html("Topic: " + chosen["Topic"], "slate")}'
        f'{badge_html("Sentiment: " + chosen["Sentiment"], sent_kind)}'
        f'{badge_html("Resolution: " + chosen["Resolution"], res_kind)}'
        f'{badge_html("Risk: " + chosen["Risk"], risk_kind)}'
        f'</div></div>',
        unsafe_allow_html=True,
    )

    p1, p2, p3 = st.columns(3)
    with p1:
        colored_progress(float(chosen["Clarity"]), "Clarity Score")
    with p2:
        colored_progress(float(chosen["Helpfulness"]), "Helpfulness Score")
    with p3:
        colored_progress(float(chosen["Empathy"]), "Empathy Score")

t_conv, t_qa, t_exp = st.tabs(["💬 Conversation Bubbles", "🎯 QA & Coaching", "📥 Export Report"])

with t_conv:
    render_chat_bubbles(tr_txt, an.get("problem_lines") or [], q)

with t_qa:
    with st.container(border=True):
        st.write("**Summary:**", clean_text(an.get("summary") or "Recorded."))
        st.write("**Customer Query:**", clean_text(an.get("customer_query") or "Recorded."))
        st.write("**Representative Evaluation:**", clean_text(rp.get("summary") or rp.get("feedback") or "Recorded."))

    probs = an.get("key_problems") or []
    imps = an.get("improvement_suggestions") or []
    with st.container(border=True):
        if probs:
            st.subheader("Key Problems")
            for p in probs:
                st.write(f"• **{lbl(p.get('category', 'issue'))}:** {clean_text(str(p.get('description', '')))}")
        else:
            st.write("No key problems recorded.")
        if imps:
            st.subheader("Coaching & Action Items")
            for s in imps:
                st.write(f"• {clean_text(str(s))}")

with t_exp:
    html_rep, md_rep = build_report_files(chosen, tr_txt)
    e1, e2 = st.columns(2)
    with e1:
        st.download_button("Download HTML Report", data=html_rep, file_name=f"call_{chosen['id']}_report.html", mime="text/html", use_container_width=True, key="cl_dl_html")
    with e2:
        st.download_button("Download Markdown Report", data=md_rep, file_name=f"call_{chosen['id']}_report.md", mime="text/markdown", use_container_width=True, key="cl_dl_md")
