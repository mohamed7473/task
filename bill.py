
menu = { "Idli": 10, "Dosa": 40, "vada": 10, "pongal": 35}


def make_bill(order):
    total = 0
    for item, qty in order.items():
        if item in menu:
            total += menu[item] * qty
        else:
            print("Sorry, no", item)
    return total

print("Total: Rs", make_bill({"pongal": 2}))
