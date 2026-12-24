import io
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload



SCOPES = ["https://www.googleapis.com/auth/drive"]

SERVICE_ACCOUNT_FILE = 'credentials/drive.json'
PARENT_FOLDER_ID  = "1c3McCDg4T5GY_RWlZsbRkGtawtCdfH5G"


def test_upload():

    print("Loading credentials...")

    creds = service_account.Credentials.from_service_account_file(
        SERVICE_ACCOUNT_FILE,
        scopes=SCOPES
    )

    service = build("drive", "v3", credentials=creds)

    print("Creating test folder...")

    folder_metadata = {
        "name": "TEST_UPLOAD_FOLDER",
        "mimeType": "application/vnd.google-apps.folder",
        "parents": [PARENT_FOLDER_ID]
    }

    folder = service.files().create(
        body=folder_metadata,
        fields="id"
    ).execute()

    folder_id = folder["id"]

    print("Folder created:", folder_id)

    print("Preparing file...")

    file_content = io.BytesIO(b"Hello from Django CRM")

    media = MediaIoBaseUpload(
        file_content,
        mimetype="text/plain",
        resumable=True
    )

    file_metadata = {
        "name": "test_file.txt",
        "parents": [folder_id]
    }

    print("Uploading file...")

    uploaded = service.files().create(
        body=file_metadata,
        media_body=media,
        fields="id"
    ).execute()

    file_id = uploaded.get("id")

    print("File uploaded successfully!")
    print("File ID:", file_id)
    print("View URL:", f"https://drive.google.com/file/d/{file_id}/view")


if __name__ == "__main__":
    test_upload()