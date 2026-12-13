import json
raw = '```json\n{"dish": "idli", "qty": 2}\n```'
clean = raw.replace("```json", "").replace("```", "").strip()
data = json.loads(clean)
ok = "dish" in data and "qty" in data
print(ok)
