#!/usr/bin/env python3
"""
Gmail Business Listing Analyzer
Fetches unread Gmail messages and uses Claude to identify business-for-sale
listings in Connecticut or Western Massachusetts with net income >= $150,000
that may qualify for an SBA loan.
"""

import base64
import os
import sys
from datetime import datetime
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
import anthropic

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
SCRIPT_DIR = Path(__file__).parent
CREDENTIALS_FILE = SCRIPT_DIR / "credentials.json"
TOKEN_FILE = SCRIPT_DIR / "token.json"
MAX_EMAILS = 50


def get_gmail_service():
    creds = None
    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not CREDENTIALS_FILE.exists():
                print(f"ERROR: {CREDENTIALS_FILE} not found.")
                print("Download OAuth 2.0 credentials from Google Cloud Console and save as credentials.json")
                sys.exit(1)
            flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_FILE), SCOPES)
            creds = flow.run_local_server(port=0)

        TOKEN_FILE.write_text(creds.to_json())

    return build("gmail", "v1", credentials=creds)


def decode_body(data: str) -> str:
    return base64.urlsafe_b64decode(data + "==").decode("utf-8", errors="replace")


def extract_text(payload: dict) -> str:
    """Recursively extract plain text from a Gmail message payload."""
    mime_type = payload.get("mimeType", "")
    body_data = payload.get("body", {}).get("data", "")

    if mime_type == "text/plain" and body_data:
        return decode_body(body_data)

    if mime_type == "text/html" and body_data:
        # Fall back to HTML if no plain text found
        return decode_body(body_data)

    for part in payload.get("parts", []):
        text = extract_text(part)
        if text:
            return text

    return ""


def get_header(headers: list, name: str) -> str:
    for h in headers:
        if h["name"].lower() == name.lower():
            return h["value"]
    return ""


def fetch_unread_emails(service) -> list[dict]:
    result = service.users().messages().list(
        userId="me",
        q="is:unread in:inbox",
        maxResults=MAX_EMAILS
    ).execute()

    messages = result.get("messages", [])
    emails = []

    for msg in messages:
        full = service.users().messages().get(
            userId="me",
            id=msg["id"],
            format="full"
        ).execute()

        headers = full.get("payload", {}).get("headers", [])
        body = extract_text(full.get("payload", {}))

        emails.append({
            "subject": get_header(headers, "Subject"),
            "from": get_header(headers, "From"),
            "date": get_header(headers, "Date"),
            "body": body[:3000],  # cap per email to manage token usage
        })

    return emails


def analyze_listings(emails: list[dict]) -> str:
    if not emails:
        return "No unread emails found."

    email_blocks = []
    for i, e in enumerate(emails, 1):
        email_blocks.append(
            f"--- Email {i} ---\n"
            f"From: {e['from']}\n"
            f"Date: {e['date']}\n"
            f"Subject: {e['subject']}\n"
            f"Body:\n{e['body']}\n"
        )

    combined = "\n".join(email_blocks)

    prompt = f"""You are a business acquisition analyst. Review the following emails and identify any business-for-sale listings that meet ALL of these criteria:

1. **Location**: The business is located in Connecticut OR Western Massachusetts (Berkshire, Franklin, Hampshire, or Hampden counties).
2. **SBA Loan Eligibility**: The business appears eligible for an SBA loan — it is a for-profit US-based business that meets general SBA size standards (typically under $5M–$7.5M in revenue or fewer than 500 employees, depending on industry).
3. **Net Income**: The business earns (or can reasonably be projected to earn) at least **$150,000 per year in net income after taxes and expenses**.

For each qualifying listing found, provide a concise summary with:
- Business name / type
- Location (city, state)
- Asking price (if mentioned)
- Gross revenue (if mentioned)
- Net income / cash flow (if mentioned)
- SBA eligibility notes
- Source email subject and date

If no qualifying listings are found, clearly state: "No qualifying business listings found in these emails."

Do not include businesses outside the target geography. Do not speculate about income if no financial data is provided.

---
EMAILS TO ANALYZE:

{combined}
"""

    client = anthropic.Anthropic()
    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2048,
        messages=[{"role": "user", "content": prompt}]
    )
    return message.content[0].text


def main():
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("ERROR: ANTHROPIC_API_KEY environment variable is not set.")
        sys.exit(1)

    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Connecting to Gmail...")
    service = get_gmail_service()

    print("Fetching unread emails...")
    emails = fetch_unread_emails(service)
    print(f"Found {len(emails)} unread email(s). Analyzing for business listings...\n")

    report = analyze_listings(emails)

    print("=" * 60)
    print("BUSINESS LISTING ANALYSIS REPORT")
    print("=" * 60)
    print(report)
    print("=" * 60)
    print(f"Emails scanned: {len(emails)} | Run at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


if __name__ == "__main__":
    main()
