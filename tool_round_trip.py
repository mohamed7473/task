from google import genai
import json
MODEL = "gemini-3.8-flash"
client = genai.Client()
TOOL = {"type": "function", "name": "get_price", "description": "Get the rupee price of one dish.", "parameters": {"type": "object", "properties": {"dish": {"type": "string"}}, "required": ["dish"]}}
interaction = client.interactions.create(model=MODEL, input="What is the price of one dosa?", tools=[TOOL])
call = next(s for s in interaction.steps if s.type == "function_call")
price = {"idli": 10, "dosa": 40, "vada": 12}.get(call.arguments["dish"], 0)
final = client.interactions.create(model=MODEL, previous_interaction_id=interaction.id, tools=[TOOL], input=[{"type": "function_result", "name": call.name, "call_id": call.id, "result": [{"type": "text", "text": json.dumps(price)}]}])
print(final.output_text)