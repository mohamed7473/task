def get_price(dish):

    menu = {"idli": 10, "dosa": 40, "vada": 12}
    
    return menu.get(dish.lower(), 0)
print(get_price("Dosa"))