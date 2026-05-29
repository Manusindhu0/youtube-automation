import os
from dotenv import load_dotenv
import requests

load_dotenv()

def test_pexels():
    key = os.getenv("PEXELS_API_KEY", "")
    if not key:
        return "MISSING"
    try:
        r = requests.get("https://api.pexels.com/v1/search?query=nature&per_page=1", headers={"Authorization": key})
        if r.status_code == 200:
            return "OK"
        return f"ERROR {r.status_code}"
    except Exception as e:
        return f"FAILED {str(e)}"

def test_pixabay():
    key = os.getenv("PIXABAY_API_KEY", "")
    if not key:
        return "MISSING"
    try:
        r = requests.get(f"https://pixabay.com/api/?key={key}&q=nature&image_type=photo")
        if r.status_code == 200:
            return "OK"
        return f"ERROR {r.status_code} ({r.text[:50]})"
    except Exception as e:
        return f"FAILED {str(e)}"

def test_giphy():
    key = os.getenv("GIPHY_API_KEY", "")
    if not key:
        return "MISSING"
    try:
        r = requests.get(f"https://api.giphy.com/v1/gifs/search?api_key={key}&q=funny&limit=1")
        if r.status_code == 200:
            return "OK"
        return f"ERROR {r.status_code} ({r.text[:50]})"
    except Exception as e:
        return f"FAILED {str(e)}"

print("--- API Key Check ---")
print(f"Pexels : {test_pexels()}")
print(f"Pixabay: {test_pixabay()}")
print(f"Giphy  : {test_giphy()}")
print("---------------------")
