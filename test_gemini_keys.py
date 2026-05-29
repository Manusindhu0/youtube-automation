import os
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

def test_gemini_keys():
    keys = [
        os.getenv("GEMINI_API_KEY", ""),
        os.getenv("GEMINI_API_KEY_2", ""),
        os.getenv("GEMINI_API_KEY_3", ""),
        os.getenv("GEMINI_API_KEY_4", "")
    ]
    
    print("--- Testing Gemini API Keys ---")
    for i, key in enumerate(keys):
        if not key:
            print(f"Key {i+1}: MISSING")
            continue
            
        print(f"\nTesting Key {i+1} ({key[:10]}...):")
        try:
            genai.configure(api_key=key)
            # Try to get the flash model, which is fast and standard
            model = genai.GenerativeModel('gemini-2.5-flash', generation_config={"temperature": 0.7})
            
            # Simple content generation test
            response = model.generate_content("Write a 1-sentence mind-blowing fact about space.")
            
            if response.text:
                print(f"✅ Success! Content generated: \"{response.text.strip()}\"")
            else:
                print("❌ Failed: Returned empty response")
                
        except Exception as e:
            # Handle standard quota or invalid key errors
            error_str = str(e)
            if "API_KEY_INVALID" in error_str:
                print("❌ Failed: INVALID API KEY")
            elif "Quota" in error_str or "429" in error_str:
                print("⚠️ Failed: RATE LIMIT EXCEEDED (Wait a while)")
            else:
                print(f"❌ Failed: {e}")

if __name__ == "__main__":
    test_gemini_keys()
