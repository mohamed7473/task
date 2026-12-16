from google import genai
MODEL = "gemini-3.8-flash"
client = genai.Client()
TOOL = {"type": "function", "name": "get_price", "description": "Get the rupee price of one dish.", "parameters": {"type": "object", "properties": {"dish": {"type": "string"}}, "required": ["dish"]}}
interaction = client.interactions.create(model=MODEL, input="What is the price of one dosa?", tools=[TOOL])
call = next(s for s in interaction.steps if s.type == "function_call")
print(call.name, call.arguments)