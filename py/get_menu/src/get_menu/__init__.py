import os

# for encoding/decoding messages in base64
from base64 import urlsafe_b64decode
from datetime import datetime

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

# Gmail API utils
from googleapiclient.discovery import build

# Request all access (permission to read/send/receive emails, manage the inbox, and more)
SCOPES = ["https://mail.google.com/"]


def gmail_authenticate():
    creds = None
    # the file token.json stores the user's access and refresh tokens, and is
    # created automatically when the authorization flow completes for the first time
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)
    # if there are no (valid) credentials availablle, let the user log in.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=0)
        # save the credentials for the next run
        with open("token.json", "w") as token:
            token.write(creds.to_json())
    return build("gmail", "v1", credentials=creds)


def main() -> None:
    service = gmail_authenticate()
    now = datetime.now()
    currentMonth = now.strftime("%B")
    print(currentMonth)
    messages = (
        service.users()
        .messages()
        .list(
            userId="me",
            labelIds=["INBOX"],
            maxResults=500,
            q='from:cw.mh@vitap.ac.in subject:"Mess Menu" has:attachment filename:xlsx',
        )
        .execute()
    )
    for messageID in messages.get("messages", []):
        _message = (
            service.users().messages().get(userId="me", id=messageID["id"]).execute()
        )

        if "payload" not in _message:
            continue
        parts = [_message["payload"]]
        while parts:
            part = parts.pop()
            if part.get("parts"):
                parts.extend(part["parts"])
            if part.get("filename") and part["filename"].lower().endswith(".xlsx"):
                if "data" in part["body"]:
                    file_data = urlsafe_b64decode(part["body"]["data"].encode("UTF-8"))
                    # self.stdout.write('FileData for %s, %s found! size: %s' % (_message['id'], part['filename'], part['size']))
                elif "attachmentId" in part["body"]:
                    attachment = (
                        service.users()
                        .messages()
                        .attachments()
                        .get(
                            userId="me",
                            messageId=_message["id"],
                            id=part["body"]["attachmentId"],
                        )
                        .execute()
                    )
                    file_data = urlsafe_b64decode(attachment["data"].encode("UTF-8"))
                    # self.stdout.write('FileData for %s, %s found! size: %s' % (_message['id'], part['filename'], attachment['size']))
                else:
                    file_data = None
                if file_data:
                    # do some staff, e.g.
                    path = "".join(["../MenuSpreadSheets/", part["filename"]])
                    with open(path, "wb") as f:
                        f.write(file_data)
