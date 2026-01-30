import os
import requests
import webbrowser
import socket
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from dotenv import load_dotenv

# Load credentials from .env
load_dotenv()

CLIENT_ID = os.getenv("LINKEDIN_CLIENT_ID")
CLIENT_SECRET = os.getenv("LINKEDIN_CLIENT_SECRET")
REDIRECT_URI = "http://localhost:8080/callback"

if not CLIENT_ID or not CLIENT_SECRET:
    print("❌ Error: LINKEDIN_CLIENT_ID or LINKEDIN_CLIENT_SECRET missing in .env")
    exit(1)

class CallbackHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        query = urlparse(self.path).query
        params = parse_qs(query)
        
        if "code" in params:
            self.server.auth_code = params["code"][0]
            self.send_response(200)
            self.send_header("Content-type", "text/html")
            self.end_headers()
            self.wfile.write(b"<h1>Auth Successful!</h1><p>You can close this window. Check your terminal.</p>")
        else:
            self.send_response(400)
            self.end_headers()

def get_keys():
    print("🚀 Starting LinkedIn Key Retriever...")
    
    # Generate Auth URL
    auth_url = (
        f"https://www.linkedin.com/oauth/v2/authorization?"
        f"response_type=code&client_id={CLIENT_ID}&"
        f"redirect_uri={REDIRECT_URI}&"
        f"state=random_state&scope=openid%20profile%20email%20w_member_social"
    )
    
    # Start local server
    server = HTTPServer(("localhost", 8080), CallbackHandler)
    server.auth_code = None
    
    print(f"\n1. Opening your browser to authorize...")
    webbrowser.open(auth_url)
    
    print("2. Waiting for you to log in and authorize...")
    while not server.auth_code:
        server.handle_request()
    
    print("✅ Code received! Exchanging for token...")
    
    # Exchange code for token
    token_url = "https://www.linkedin.com/oauth/v2/accessToken"
    payload = {
        "grant_type": "authorization_code",
        "code": server.auth_code,
        "redirect_uri": REDIRECT_URI,
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET
    }
    
    resp = requests.post(token_url, data=payload)
    if resp.status_code != 200:
        print(f"❌ Failed to get token: {resp.text}")
        return

    access_token = resp.json().get("access_token")
    
    # Get User Sub (Profile ID)
    profile_resp = requests.get(
        "https://api.linkedin.com/v2/userinfo",
        headers={"Authorization": f"Bearer {access_token}"}
    )
    user_sub = profile_resp.json().get("sub")
    
    print("\n" + "="*50)
    print("🎉 SUCCESS! COPY THESE TO YOUR .env FILE:")
    print("="*50)
    print(f"LINKEDIN_ACCESS_TOKEN={access_token}")
    print(f"LINKEDIN_USER_SUB={user_sub}")
    print("="*50)
    print("\nPaste these into the .env file on your VM and restart the bot.")

if __name__ == "__main__":
    get_keys()
