import os
from pathlib import Path
from dotenv import load_dotenv
env_file = Path(__file__).resolve().parent / ".env"
print("Project folder:", Path(__file__).resolve().parent)
load_dotenv(env_file, override=True)
key = os.getenv("GEMINI_API_KEY", "").strip()
print("API key loaded:", bool(key))
print("API key length:", len(key))
print("Placeholder detected:", key == "")
if not key:
    raise SystemExit("ERROR: API key is missing.")
if key == "YOUR_NEW_KEY":
    raise SystemExit("ERROR: Replace the placeholder with your real key.")
print("Configuration loaded successfully.")
