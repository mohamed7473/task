
from pathlib import Path
import os
from dotenv import load_dotenv
from google import genai

# Load the exact project .env file
load_dotenv(
    Path(__file__).resolve().parent / ".env",
    override=True
)

api_key = os.getenv("GEMINI_API_KEY", "").strip()

if not api_key:
    raise RuntimeError("GEMINI_API_KEY is missing")

client = genai.Client(api_key=api_key)

try:
    response = client.interactions.create(
        model="gemini-4-hydrogen",
        input="Reply with: Gemini connection successful"
    )

    print("SUCCESS!")
    print(response.output_text)

except Exception as error:
    print("GEMINI CONNECTION FAILED")
    print(type(error).__name__)
    print(str(error))
