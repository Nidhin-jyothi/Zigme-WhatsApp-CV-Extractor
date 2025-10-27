import os
import json
from datetime import datetime
from google.oauth2 import service_account
from googleapiclient.discovery import build

# ---------------- CONFIG ----------------
SHEET_ID = os.getenv("GOOGLE_SHEET_ID")  
CREDENTIALS_FILE = "credentials.json"    
SHEET_NAME = "Sheet1"

# Headers for the sheet
HEADERS = [
    "Timestamp",
    "Sender Number",
    "First Name",
    "Last Name",
    "Email Address",
    "Phone Number",
    "Education History",
    "Work Experience Summary",
    "Skills",
    "Current Position",
    "Total Years of Experience"
]

# ---------------- SETUP ----------------
def get_sheets_service():
    """Authenticate and return Google Sheets service."""
    creds = service_account.Credentials.from_service_account_file(
        CREDENTIALS_FILE,
        scopes=["https://www.googleapis.com/auth/spreadsheets"]
    )
    service = build("sheets", "v4", credentials=creds)
    return service.spreadsheets()


def init_sheet():
    """Ensure headers are set in Google Sheet (runs only once)."""
    service = get_sheets_service()
    result = service.values().get(
        spreadsheetId=SHEET_ID,
        range=f"{SHEET_NAME}!A1:K1"
    ).execute()
    if not result.get("values"):
        service.values().update(
            spreadsheetId=SHEET_ID,
            range=f"{SHEET_NAME}!A1:K1",
            valueInputOption="RAW",
            body={"values": [HEADERS]}
        ).execute()
        print("Header row initialized in Google Sheet.")
    else:
        print("Google Sheet already initialized.")


# ---------------- HELPERS ----------------
def safe_json(value):
    """Convert lists/dicts to readable JSON text."""
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False, indent=2)
    return value if value is not None else "Not Available"


# ---------------- MAIN FUNCTION ----------------
def append_resume_data(sender: str, details: dict):
    """Append extracted resume data to Google Sheet."""
    init_sheet()
    service = get_sheets_service()

    row = [
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        sender,
        safe_json(details.get("First Name")),
        safe_json(details.get("Last Name")),
        safe_json(details.get("Email Address")),
        safe_json(details.get("Phone Number")),
        safe_json(details.get("Education History")),
        safe_json(details.get("Work Experience Summary")),
        safe_json(details.get("Skills")),
        safe_json(details.get("Current Position")),
        safe_json(details.get("Total Years of Experience")),
    ]

    service.values().append(
        spreadsheetId=SHEET_ID,
        range=f"{SHEET_NAME}!A:K",
        valueInputOption="RAW",
        insertDataOption="INSERT_ROWS",
        body={"values": [row]},
    ).execute()

    print(f"Successfully appended resume for {sender} to Google Sheet!")
