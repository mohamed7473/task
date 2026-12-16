menu = {"idli": 10, "dosa": 40, "vada": 12}
price = menu.get("pizza")
print(price if price is not None else "Sorry, pizza is not on our menu.")