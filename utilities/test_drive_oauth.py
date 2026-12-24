import os
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/drive"]

flow = InstalledAppFlow.from_client_secrets_file(
    "credentials/client_secret1.json",
    SCOPES
)

creds = flow.run_local_server(port=0)

print("Saving token...")

with open("token.json", "w") as token:
    token.write(creds.to_json())