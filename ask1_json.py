import json
import json
from gemini_setup import client
MODEL = "gemini-3.5-flash-lite"
prompt = 'Reply ONLY as JSON with keys "dish" and "qty". Customer: 2 Idli Please'
response = client.models.generate_content(model=MODEL, contents=prompt)
data = json.loads(response.text)
print(json.dumps(data))
