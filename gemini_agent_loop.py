from google import genai
MODEL = "gemini-3.8-flash"
client = genai.Client()
log = []
for turn in range(3):
    reply = client.interactions.create(model=MODEL, input="You are a tiffin order agent. Give one small action for order: 2 Idli. End with DONE when the order is complete.")
    text = reply.output_text
    log.append(text)
    print(text)
    if "DONE" in text:
        break
