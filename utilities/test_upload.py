import os
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.oauth2.credentials import Credentials

SCOPES = ["https://www.googleapis.com/auth/drive"]

creds = Credentials.from_authorized_user_file("token.json", SCOPES)

service = build("drive", "v3", credentials=creds)

# create a test file
with open("test.txt", "w") as f:
    f.write("Hello from Nyayastra CRM")

file_metadata = {
    "name": "test.txt"
}

media = MediaFileUpload("test.txt")

file = service.files().create(
    body=file_metadata,
    media_body=media,
    fields="id"
).execute()

print("Upload successful")
print("File ID:", file["id"])
print("URL:", f"https://drive.google.com/file/d/{file['id']}/view")