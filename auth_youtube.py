"""
Run this script ONCE to authenticate YouTube.
It will open your browser so you can log in and grant permissions.
After that, the bot will upload automatically without asking again.
"""
import logging
from modules import youtube_uploader

logging.basicConfig(level=logging.INFO)

if __name__ == "__main__":
    print("\n🎬 Authenticating YouTube...")
    try:
        youtube_uploader.authenticate()
        print("\n✅ Authentication successful! The token has been saved.")
        print("You can now safely delete this file if you want, and run AutoContentBot.")
    except Exception as e:
        print(f"\n❌ Error during authentication: {e}")
