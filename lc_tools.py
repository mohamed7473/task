def get_price(dish):
    return {"idli": 10, "dosa": 40}.get(dish, 0)
tools = {"get_price": get_price}
print(tools["get_price"]("dosa"))