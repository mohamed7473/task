from dotenv import load_dotenv
from dotenv import load_dotenv
from google import genai
import os
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("API KEY NOT FOUND! Check your .env file.")
client = genai.Client(api_key=api_key)
print("Gemini client connected successfully!")
