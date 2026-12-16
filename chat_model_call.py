
from langchain_google_genai import ChatGoogleGenerativeAI

MODEL = "gemini-3.5-flash-lite"
model = ChatGoogleGenerativeAI(model=MODEL)

reply = model.invoke(
    "Say hello to the tiffin shop in one short line."
)

content = reply.content

if isinstance(content, str):
    print(content)

elif isinstance(content, list):
    for item in content:
        if isinstance(item, dict) and item.get("type") == "text":
            print(item.get("text", ""))
