def get_price(dish):
    return 10 if dish == "idli" else 40
call = {"name": "get_price", "args": {"dish": "idli"}}
if call["name"] == "get_price":
    print(get_price(call["args"]["dish"]))