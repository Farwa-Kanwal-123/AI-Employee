#!/usr/bin/env python3
"""
LinkedIn MCP Server for FTE Silver Tier
Posts content to LinkedIn via API

Setup:
1. Create LinkedIn App: https://www.linkedin.com/developers/apps
2. Get Access Token with w_member_social permission
3. Token is loaded from .env file automatically

Usage:
    python server.py
"""

import os
import json
import logging
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import base64

# Load .env file manually
from pathlib import Path
env_file = Path(__file__).parent / ".env"
if env_file.exists():
    with open(env_file, 'r') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                os.environ[key.strip()] = value.strip()
    print(f"✓ Loaded .env file: {env_file}")
else:
    print(f"⚠️  .env file not found: {env_file}")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("LinkedIn-MCP")

# Configuration
LINKEDIN_API_BASE = "https://api.linkedin.com/v2"
ACCESS_TOKEN = os.getenv("LINKEDIN_ACCESS_TOKEN", "")
PERSON_URN = os.getenv("LINKEDIN_PERSON_URN", "")  # Your LinkedIn URN

class LinkedInMCPServer(BaseHTTPRequestHandler):
    """HTTP server for LinkedIn MCP operations."""
    
    def do_POST(self):
        """Handle MCP tool calls."""
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length).decode('utf-8')
        
        try:
            request_data = json.loads(body)
            tool_name = request_data.get('tool', '')
            params = request_data.get('parameters', {})
            
            logger.info(f"Tool called: {tool_name}")
            
            if tool_name == "post_to_linkedin":
                result = self.post_to_linkedin(
                    params.get('text', ''),
                    params.get('title', ''),
                    params.get('image_url', '')
                )
            elif tool_name == "get_profile":
                result = self.get_profile()
            else:
                result = {"error": f"Unknown tool: {tool_name}"}
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(result).encode())
            
        except Exception as e:
            logger.error(f"Error processing request: {e}")
            self.send_response(500)
            self.end_headers()
            self.wfile.write(json.dumps({"error": str(e)}).encode())
    
    def post_to_linkedin(self, text, title="", image_url=""):
        """
        Post content to LinkedIn using NEW LinkedIn API v2.
        
        Args:
            text: Post content (required)
            title: Post title (optional)
            image_url: Image URL to share (optional)
        
        Returns:
            dict: Post result with ID and URL
        """
        if not ACCESS_TOKEN:
            return {"error": "LINKEDIN_ACCESS_TOKEN not set"}
        
        # Get person URN if not provided
        person_urn = PERSON_URN or self._get_person_urn()
        
        if not person_urn:
            return {"error": "Could not get person URN"}
        
        # NEW: Use LinkedIn API v2 with correct format
        # This is the updated endpoint that works in 2026
        post_data = {
            "author": person_urn,
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {
                        "text": text
                    },
                    "shareMediaCategory": "IMAGE" if image_url else "NONE"
                }
            },
            "visibility": {
                "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
            }
        }
        
        # Make API call with NEW endpoint
        url = f"{LINKEDIN_API_BASE}/ugcPosts"
        headers = {
            "Authorization": f"Bearer {ACCESS_TOKEN}",
            "Content-Type": "application/json",
            "X-Restli-Protocol-Version": "2.0.0",
            "LinkedIn-Version": "202402"  # Use latest API version
        }
        
        logger.info(f"Posting to LinkedIn with API version 202402...")
        logger.info(f"Person URN: {person_urn}")
        
        try:
            req = Request(url, data=json.dumps(post_data).encode(), headers=headers)
            response = urlopen(req)
            result = json.loads(response.read().decode())
            
            post_id = result.get('id', 'unknown')
            logger.info(f"✓ Post created: {post_id}")
            
            return {
                "success": True,
                "post_id": post_id,
                "message": "Successfully posted to LinkedIn"
            }
            
        except HTTPError as e:
            error_body = e.read().decode()
            logger.error(f"LinkedIn API error: {e.code}")
            logger.error(f"Response: {error_body}")
            
            # Provide helpful error messages
            error_msg = f"LinkedIn API error: {e.code}"
            if e.code == 403:
                error_msg += "\n\nPossible causes:"
                error_msg += "\n1. Token doesn't have 'w_member_social' permission"
                error_msg += "\n2. Token expired - generate new one"
                error_msg += "\n3. App not approved for API access"
                error_msg += "\n\nSolution: Use browser automation instead (linkedin_post_browser.py)"
            
            return {
                "success": False,
                "error": error_msg,
                "details": error_body
            }
    
    def _get_person_urn(self):
        """Get the authenticated user's LinkedIn URN."""
        url = f"{LINKEDIN_API_BASE}/me"
        headers = {"Authorization": f"Bearer {ACCESS_TOKEN}"}
        
        try:
            req = Request(url, headers=headers)
            response = urlopen(req)
            result = json.loads(response.read().decode())
            return result.get('id', '')
        except Exception as e:
            logger.error(f"Failed to get person URN: {e}")
            return ""
    
    def get_profile(self):
        """Get current user's LinkedIn profile info."""
        if not ACCESS_TOKEN:
            return {"error": "LINKEDIN_ACCESS_TOKEN not set"}
        
        url = f"{LINKEDIN_API_BASE}/me"
        headers = {"Authorization": f"Bearer {ACCESS_TOKEN}"}
        
        try:
            req = Request(url, headers=headers)
            response = urlopen(req)
            result = json.loads(response.read().decode())
            return {
                "success": True,
                "profile": result
            }
        except Exception as e:
            return {"error": str(e)}
    
    def log_message(self, format, *args):
        """Override to customize logging."""
        logger.info("%s - %s" % (self.address_string(), format % args))


def main():
    """Start the LinkedIn MCP server."""
    port = int(os.getenv("PORT", "3001"))
    server = HTTPServer(('localhost', port), LinkedInMCPServer)
    
    print("=" * 60)
    print("LinkedIn MCP Server Started")
    print("=" * 60)
    print(f"Port: {port}")
    print(f"Endpoint: http://localhost:{port}")
    print("\nAvailable Tools:")
    print("  - post_to_linkedin: Create a LinkedIn post")
    print("  - get_profile: Get current user profile")
    print("\nPress Ctrl+C to stop\n")
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down LinkedIn MCP Server...")
        server.shutdown()


if __name__ == "__main__":
    main()
