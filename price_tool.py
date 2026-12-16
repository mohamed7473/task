# Import LangChain's tool decorator.
from langchain.tools import tool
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
# Call the tool once with a test dish.
print(get_price.invoke({"dish": "dosa"}))