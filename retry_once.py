import json
import json
replies = ["Sorry, I cannot help.", '{"dish": "idli", "qty": 2}']
for attempt in range(2):
    text = replies[attempt]
    try:
        data = json.loads(text)
        break
    except json.JSONDecodeError:
        print("not JSON, retrying")
print(data)
