from gemini_setup import client
response = client.models.generate_content(model = "gemini-3.5-flash-lite", contents = "Hello Gemini!")
print(response.text)
