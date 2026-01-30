from time import sleep
import os
import json
import requests
import argparse
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

BASE_URL = "https://api.apticode.in/p/api/v1"
# Assuming standard auth structure; user can modify if needed
LOGIN_URL = f"{BASE_URL}/auth/login"
BLOG_URL = f"{BASE_URL}/blog"

def login(email, password):
    """authenticate and return token"""
    print(f"Authenticating as {email}...")
    try:
        response = requests.post(LOGIN_URL, json={"email": email, "password": password})
        
        if response.status_code != 200:
            print(f"Login failed: {response.status_code}")
            print(response.text)
            return None
            
        token = response.cookies.get('access_token')
        
        if not token:
            print(f"Token not found in cookies. Headers: {response.headers}")
            # Fallback check just in case
            data = response.json()
            if isinstance(data, dict):
                 token = data.get("token") or data.get("accessToken")
            
        return token
        
    except Exception as e:
        print(f"Login error: {e}")
        return None

import shutil
import sys
# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))
from blog_post_ai.notifications import send_telegram_message

def upload_blogs(directory):
    email = os.getenv("ADMIN_EMAIL")
    password = os.getenv("ADMIN_PASSWORD")
    
    if not email or not password:
        print("❌ Error: ADMIN_EMAIL and ADMIN_PASSWORD must be set in .env file")
        return

    token = login(email, password)
    if not token:
        print("❌ Authentication failed. Cannot proceed.")
        return

    # Use Cookie header as per reference implementation
    headers = {
        "Cookie": f"access_token={token}",
        "Content-Type": "application/json"
    }

    dir_path = Path(directory)
    if not dir_path.exists():
        print(f"❌ Directory not found: {directory}")
        return

    # Create uploaded directory
    uploaded_dir = dir_path.parent / "uploaded-blogs"
    uploaded_dir.mkdir(exist_ok=True)

    files = list(dir_path.glob("*.json"))
    if not files:
        print(f"No JSON files found in {directory}")
        return

    print(f"\nFound {len(files)} blog posts. Starting upload...\n")

    success_count = 0
    uploaded_titles = []
    
    for file_path in files:
        print(f"📤 Processing {file_path.name}...")
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                blog_data = json.load(f)

            response = requests.post(BLOG_URL, json=blog_data, headers=headers)
            
            if response.status_code in [200, 201]:
                title = blog_data.get('title', 'Unknown')
                print(f"✅ Success: Uploaded '{title}'")
                success_count += 1
                uploaded_titles.append(title)
                
                # Move successful upload
                shutil.move(str(file_path), str(uploaded_dir / file_path.name))
            else:
                print(f"⚠️ Failed: {response.status_code} - {response.text}")
            sleep(3)
        except json.JSONDecodeError:
            print(f"❌ Error: {file_path.name} is not valid JSON.")
        except Exception as e:
            print(f"❌ Error uploading {file_path.name}: {e}")
            
    print(f"\nUpload Job Complete. {success_count}/{len(files)} uploaded successfully.")

    # Send Notification
    if success_count > 0:
        titles_list = "\n".join([f"- {t}" for t in uploaded_titles])
        msg = f"*🚀 Blog Upload Success*\n\nUploaded {success_count} posts:\n{titles_list}"
        send_telegram_message(msg)
    elif len(files) > 0:
        send_telegram_message(f"⚠️ *Blog Upload Warning*\n\nFound {len(files)} files but failed to upload any.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Upload generated blogs to API")
    parser.add_argument("--dir", type=str, default="blog-posts", help="Directory containing JSON blog files")
    
    args = parser.parse_args()
    upload_blogs(args.dir)
