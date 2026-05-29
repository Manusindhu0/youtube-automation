import config
from instagrapi import Client
import logging
import os

logging.basicConfig(level=logging.INFO)

print("\n📸 Testing Instagram Login...")

if not config.INSTAGRAM_USERNAME or not config.INSTAGRAM_PASSWORD:
    print("❌ ERROR: Instagram credentials not found in .env file!")
    exit(1)

cl = Client()

# Very important: reuse the same device settings so Instagram stops blocking us
if os.path.exists("instagram_session.json"):
    print("Loading existing device session...")
    cl.load_settings("instagram_session.json")
else:
    print("Creating new virtual device...")
    # Generate and save settings so they stay the same next time
    cl.dump_settings("instagram_session.json")

try:
    print(f"Attempting to log in as: {config.INSTAGRAM_USERNAME}")
    cl.login(config.INSTAGRAM_USERNAME, config.INSTAGRAM_PASSWORD)
    print("\n✅ SUCCESS! logged into Instagram.")
    
    # Save the full authenticated session
    cl.dump_settings("instagram_session.json")
    print("Session saved. You are good to go!")
    
except Exception as e:
    print(f"\n❌ ERROR logging in: {e}")
    if "challenge" in str(e).lower():
        print("--> Instagram sent a security challenge! Check your EMAIL OR PHONE for a code, or open the Instagram app to press 'This was me'.")
    elif "password" in str(e).lower():
        print("--> Incorrect password.")

