import sys
import logging
import config
from google import genai
from google.genai import types
from modules.script_generator import _build_prompt

logging.basicConfig(level=logging.DEBUG)

client = genai.Client(api_key=config.GEMINI_API_KEY)
topic_data = {"topic": "Man builds a CUSTOM SUBMARINE to take his pet PARROT scuba diving 🥹", "context": "Topic details: focus on this."}
prompt = _build_prompt(topic_data, "facts", "engaging")

response = client.models.generate_content(
    model=config.GEMINI_MODEL,
    contents=prompt,
    config=types.GenerateContentConfig(
        temperature=0.9,
        top_p=0.95,
        max_output_tokens=2000,
        response_mime_type="application/json",
    ),
)
print("FINISH REASON:", response.candidates[0].finish_reason)
print("RAW TEXT:")
print(response.text)
