from flask import Flask, request
import os
import requests
from dotenv import load_dotenv
from doc_parse import parse_document
from extract import extract_resume_details
from spreadsheet import append_resume_data
import json


app = Flask(__name__)

load_dotenv()

VERIFY_TOKEN = "zigmebot"
ACCESS_TOKEN = os.getenv("WHATSAPP_TOKEN")
PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_ID")

DOWNLOAD_DIR = "downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

processed_messages = set()

@app.route("/webhook", methods=["GET"])
def verify():
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")

    if mode == "subscribe" and token == VERIFY_TOKEN:
        print("Webhook verified")
        return challenge, 200
    return "Verification failed", 403

@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.get_json()
    if not data:
        return "No data", 400

    for entry in data.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            messages = value.get("messages", [])
            if not messages:
                continue

            msg = messages[0]
            msg_id = msg.get("id")

            if msg_id in processed_messages:
                print(f"Skipping duplicate message: {msg_id}")
                continue
            processed_messages.add(msg_id)

            from_id = msg.get("from")

            # If text message
            if "text" in msg:
                text = msg["text"]["body"]
                print(f"Text from {from_id}: {text}")
                details = extract_resume_details(text)
                print(f"Extracted Details: {details}")
                if "message" in details and "```json" in details["message"]:
                    # Parse the JSON string from the message
                    try:
                        json_str = details["message"].replace("```json", "").replace("```", "").strip()
                        details = json.loads(json_str)
                    except json.JSONDecodeError:
                        details = {"message": "Failed to parse resume details"}

                if details.get("message") == "Message received, no resume details found.":
                    send_text(from_id, json_to_pretty(details))
                    continue        

                append_resume_data(from_id, details)
                send_text(from_id, json_to_pretty(details))
                continue

            # If document message
            if "document" in msg:
                doc = msg["document"]
                file_id = doc["id"]
                file_name = doc.get("filename", f"resume_{file_id}")
                file_path = os.path.join(DOWNLOAD_DIR, file_name)

                download_file(file_id, file_path)
                text_content = parse_document(file_path)
                details = extract_resume_details(text_content)
                print(f"Extracted Details from document: {details}")
                if "message" in details and "```json" in details["message"]:
                    # Parse the JSON string from the message
                    try:
                        json_str = details["message"].replace("```json", "").replace("```", "").strip()
                        details = json.loads(json_str)
                    except json.JSONDecodeError:
                        details = {"message": "Failed to parse resume details"}
                append_resume_data(from_id, details)
                send_text(from_id, f"CV Details Extracted:\n{json_to_pretty(details)}")

    return "OK", 200


def json_to_pretty(data):
    if isinstance(data, dict):
        return "\n".join([f"{k}: {v}" for k, v in data.items()])
    return str(data)


def download_file(file_id, file_path):

    url_metadata = f"https://graph.facebook.com/v17.0/{file_id}"
    headers = {"Authorization": f"Bearer {ACCESS_TOKEN}"}

    metadata_response = requests.get(url_metadata, headers=headers)
    metadata_response.raise_for_status()
    file_download_url = metadata_response.json().get("url")

    if not file_download_url:
        raise Exception("File download URL missing")

    file_response = requests.get(file_download_url, headers=headers)
    file_response.raise_for_status()

    with open(file_path, "wb") as f:
        f.write(file_response.content)
    print(f"Saved file: {file_path}")


def send_text(to, message):

    url = f"https://graph.facebook.com/v17.0/{PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json",
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": message[:4000]},  # limit to WA text length
    }

    r = requests.post(url, headers=headers, json=payload)
    print(f"Sent to {to} | Status: {r.status_code}")


if __name__ == "__main__":
    print("Flask WhatsApp bot running on port 5000...")
    app.run(port=5000)
