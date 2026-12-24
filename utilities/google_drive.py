import os
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload
from google.oauth2.credentials import Credentials

SCOPES = ["https://www.googleapis.com/auth/drive"]
TOKEN_PATH = "token.json"

# utilities/google_drive.py  (add these)

def find_or_create_folder(name, parent_id=None):
    """Find a folder by name under parent, or create it."""
    service = get_drive_service()
    query = f"mimeType='application/vnd.google-apps.folder' and name='{name}' and trashed=false"
    if parent_id:
        query += f" and '{parent_id}' in parents"

    results = service.files().list(q=query, fields="files(id, name)").execute()
    files = results.get("files", [])
    if files:
        return files[0]["id"]

    return create_folder(name, parent_id)


def upload_file_return_ids(file_obj, folder_id):
    """Same as upload_file but also returns the raw file_id (needed for deletes)."""
    service = get_drive_service()

    file_metadata = {"name": file_obj.name, "parents": [folder_id]}
    media = MediaIoBaseUpload(file_obj, mimetype=file_obj.content_type, resumable=True)

    uploaded = service.files().create(
        body=file_metadata, media_body=media, fields="id"
    ).execute()

    file_id = uploaded["id"]

    # Make it viewable via link (optional, if your Drive isn't already shared org-wide)
    service.permissions().create(
        fileId=file_id,
        body={"type": "anyone", "role": "reader"},
    ).execute()

    return file_id, f"https://drive.google.com/file/d/{file_id}/view"
    
# drive_utils.py
def delete_file(file_id):
    service = get_drive_service()
    service.files().delete(fileId=file_id).execute()

def get_drive_service():
    creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)
    service = build("drive", "v3", credentials=creds)
    return service

import re

def extract_file_id(file_url):
    match = re.search(r'/d/([a-zA-Z0-9_-]+)/', file_url)
    return match.group(1) if match else None

def create_folder(folder_name, parent_id=None):
    service = get_drive_service()

    metadata = {
        "name": folder_name,
        "mimeType": "application/vnd.google-apps.folder",
    }

    if parent_id:
        metadata["parents"] = [parent_id]

    folder = service.files().create(
        body=metadata,
        fields="id"
    ).execute()

    return folder["id"]


def upload_file(file_obj, folder_id):
    service = get_drive_service()

    file_metadata = {
        "name": file_obj.name,
        "parents": [folder_id]
    }

    media = MediaIoBaseUpload(
        file_obj,
        mimetype=file_obj.content_type,
        resumable=True
    )

    uploaded = service.files().create(
        body=file_metadata,
        media_body=media,
        fields="id"
    ).execute()

    file_id = uploaded["id"]

    return f"https://drive.google.com/file/d/{file_id}/view"