import os
import requests
import logging
from typing import Optional, Dict
from urllib.parse import urlencode

logger = logging.getLogger(__name__)

class LinkedInManager:
    """Manages LinkedIn OAuth2 authentication and posting."""
    
    def __init__(self):
        self.client_id = os.getenv("LINKEDIN_CLIENT_ID")
        self.client_secret = os.getenv("LINKEDIN_CLIENT_SECRET")
        self.redirect_uri = os.getenv("LINKEDIN_REDIRECT_URI", "http://localhost:8080/callback")
        
        if not self.client_id or not self.client_secret:
            logger.warning("LINKEDIN_CLIENT_ID or LINKEDIN_CLIENT_SECRET not set. Authentication features will be disabled, but posting via token will still work.")
        
        self.auth_url = "https://www.linkedin.com/oauth/v2/authorization"
        self.token_url = "https://www.linkedin.com/oauth/v2/accessToken"
        self.api_base = "https://api.linkedin.com/v2"
        
    def get_auth_url(self, state: str = "random_state_string") -> str:
        """
        Generate the LinkedIn OAuth2 authorization URL.
        
        Args:
            state: Random string to prevent CSRF attacks
            
        Returns:
            Authorization URL for user to visit
        """
        params = {
            "response_type": "code",
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "state": state,
            "scope": "openid profile email w_member_social"
        }
        
        url = f"{self.auth_url}?{urlencode(params)}"
        logger.info(f"Generated auth URL: {url}")
        return url
    
    def get_access_token(self, code: str) -> Optional[str]:
        """
        Exchange authorization code for access token.
        
        Args:
            code: Authorization code from callback
            
        Returns:
            Access token or None if failed
        """
        payload = {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": self.redirect_uri,
            "client_id": self.client_id,
            "client_secret": self.client_secret
        }
        
        try:
            response = requests.post(self.token_url, data=payload, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            access_token = data.get("access_token")
            
            logger.info("Successfully obtained access token")
            return access_token
            
        except Exception as e:
            logger.error(f"Failed to get access token: {e}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Response: {e.response.text}")
            return None
    
    def get_user_profile(self, access_token: str) -> Optional[Dict]:
        """
        Fetch the authenticated user's profile information.
        
        Args:
            access_token: LinkedIn access token
            
        Returns:
            User profile data including URN
        """
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }
        
        try:
            # Get user info (new API endpoint)
            response = requests.get(
                "https://api.linkedin.com/v2/userinfo",
                headers=headers,
                timeout=30
            )
            response.raise_for_status()
            
            user_data = response.json()
            logger.info(f"Retrieved user profile: {user_data.get('sub')}")
            return user_data
            
        except Exception as e:
            logger.error(f"Failed to get user profile: {e}")
            return None
    
    def create_post(self, text: str, access_token: str, user_sub: str) -> Optional[str]:
        """
        Create a LinkedIn post on the user's profile.
        
        Args:
            text: Post content
            access_token: LinkedIn access token
            user_sub: User's sub ID from userinfo endpoint
            
        Returns:
            Post URL or None if failed
        """
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
            "X-Restli-Protocol-Version": "2.0.0"
        }
        
        # Create post payload using UGC Posts API
        payload = {
            "author": f"urn:li:person:{user_sub}",
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {
                        "text": text
                    },
                    "shareMediaCategory": "NONE"
                }
            },
            "visibility": {
                "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
            }
        }
        
        try:
            response = requests.post(
                f"{self.api_base}/ugcPosts",
                headers=headers,
                json=payload,
                timeout=30
            )
            response.raise_for_status()
            
            post_data = response.json()
            post_id = post_data.get("id")
            
            # Construct post URL (approximate, LinkedIn's URL structure)
            post_url = f"https://www.linkedin.com/feed/update/{post_id}/"
            
            logger.info(f"Successfully created post: {post_url}")
            return post_url
            
        except Exception as e:
            logger.error(f"Failed to create post: {e}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Response: {e.response.text}")
            return None
