# Import the agent builder.
from langchain.agents import create_agent
# Import the Gemini chat model adapter.
from langchain_google_genai import ChatGoogleGenerativeAI
# Import LangChain's tool decorator.
from langchain.tools import tool
# The free Flash model we use for the whole course.
MODEL = "gemini-3.8-flash"
# Menu prices in rupees.
MENU = {"idli": 10, "dosa": 40, "vada": 12}
# Mark the function below as a callable tool.
@tool
# Define the price tool function.
def get_price(dish: str) -> int:
    # Tell the model what this tool does.
    """Return the rupee price of one dish."""
    # Return the menu price for the dish.
    return MENU.get(dish.lower(), 0)
# Create the chat model. It reads GEMINI_API_KEY from .env.
model = ChatGoogleGenerativeAI(model=MODEL)
# Create the agent with the model and our tool.
agent = create_agent(model=model, tools=[get_price], system_prompt="You are a tiffin order clerk. Be brief.")
# Send one customer order to the agent.

# Run the agent
result = agent.invoke({
    "messages": [
        {"role": "user", "content": "What is the price of 2 dosa?"}
    ]
})

# Get the final AI message
final_message = result["messages"][-1]

# Extract only the text
content = final_message.content

if isinstance(content, str):
    print(content)

elif isinstance(content, list):
    for block in content:
        if isinstance(block, dict) and block.get("type") == "text":
            print(block["text"])
