import os
import io
import webbrowser
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

# If modifying these scopes, delete the file token.json.
SCOPES = ['https://www.googleapis.com/auth/drive.readonly']
CREDENTIALS_FILE = 'credentials.json'

class GoogleDriveManager:
    def __init__(self):
        self.creds = None
        self.service = None

    def authenticate(self):
        """Authenticates the user using Google OAuth."""
        if os.path.exists('token.json'):
            self.creds = Credentials.from_authorized_user_file('token.json', SCOPES)
        
        # If there are no (valid) credentials available, let the user log in.
        if not self.creds or not self.creds.valid:
            if self.creds and self.creds.expired and self.creds.refresh_token:
                self.creds.refresh(Request())
            else:
                current_dir = os.path.dirname(os.path.abspath(__file__))
                cred_path = os.path.join(current_dir, CREDENTIALS_FILE)
                if not os.path.exists(cred_path):
                    print(f"\\n[Error] {CREDENTIALS_FILE} not found in {current_dir}.")
                    print("Please follow the setup instructions to get the credentials file.")
                    return False
                flow = InstalledAppFlow.from_client_secrets_file(cred_path, SCOPES)
                self.creds = flow.run_local_server(port=0)
            # Save the credentials for the next run
            with open('token.json', 'w') as token:
                token.write(self.creds.to_json())
                
        try:
            self.service = build('drive', 'v3', credentials=self.creds)
            return True
        except Exception as e:
            print(f"[Drive Error]: {e}")
            return False

    def search_file(self, query_string):
        """Searches for a file by name."""
        if not self.service:
            if not self.authenticate():
                return None
                
        try:
            # Escape single quotes
            query_string = query_string.replace("'", "\\'")
            # Truncate string around common words if needed, but direct match is fine
            results = self.service.files().list(
                q=f"name contains '{query_string}'",
                pageSize=5,
                fields="nextPageToken, files(id, name, mimeType, webViewLink, webContentLink)"
            ).execute()
            items = results.get('files', [])

            if not items:
                return []
            
            return items
        except Exception as e:
            print(f"[Google Drive API Error]: {e}")
            return None

    def open_or_download(self, item, download_folder=None):
        """Opens Google Workspace files in browser, downloads other files."""
        mime_type = item.get('mimeType')
        name = item.get('name')
        
        if mime_type.startswith('application/vnd.google-apps.'):
            # It's a Google Doc/Sheet/Slide etc. Just open the link.
            link = item.get('webViewLink')
            print(f"[Drive] Opening Google Workspace file in browser: {name}")
            if link:
                webbrowser.open(link)
                return f"Opened {name} in your web browser."
            return f"Could not find a link to open {name}."
        else:
            # Download it
            if not download_folder:
                download_folder = os.path.join(os.path.expanduser('~'), 'Downloads')
                
            file_id = item.get('id')
            try:
                request = self.service.files().get_media(fileId=file_id)
                file_path = os.path.join(download_folder, name)
                
                print(f"[Drive] Downloading {name}...")
                with io.FileIO(file_path, 'wb') as fh:
                    downloader = MediaIoBaseDownload(fh, request)
                    done = False
                    while done is False:
                        status, done = downloader.next_chunk()
                return f"Downloaded {name} to your Downloads folder."
            except Exception as e:
                # If there's no download link or an error, try webViewLink
                link = item.get('webViewLink')
                if link:
                    webbrowser.open(link)
                    return f"Opened {name} in your browser (could not download directly)."
                return f"Failed to retrieve {name}."
