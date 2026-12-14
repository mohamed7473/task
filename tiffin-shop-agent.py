import os
import os
import json
import re
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

# =====================================================
# 1. CONFIGURATION
# =====================================================

BASE_DIR = Path(__file__).resolve().parent

STOCK_FILE = BASE_DIR / "stock.json"
SALES_FILE = BASE_DIR / "sales.json"
SESSION_FILE = BASE_DIR / "session.json"
STOCK_HISTORY_FILE = BASE_DIR / "stock_history.json"

SHOP_NAME = "TIFFIN SHOP"
ASSISTANT_NAME = "Maya"

MENU = {
    "idli": 10,
    "dosa": 30,
    "pongal": 35,
    "poori": 40,
    "vada": 10,
    "upma": 25,
    "chapati": 15,
    "parotta": 20,
    "tea": 12,
    "coffee": 15
}

# =====================================================
# 2. GEMINI CONFIGURATION
# =====================================================

load_dotenv(BASE_DIR / ".env", override=True)

API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

client = None

if API_KEY:
    try:
        from google import genai
        client = genai.Client(api_key=API_KEY)
    except Exception as error:
        print("Gemini connection unavailable:", error)


# =====================================================
# 3. JSON FILE HELPERS
# =====================================================

def save_json(path, data):

    temp_path = path.with_suffix(".tmp")

    with open(temp_path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)

    temp_path.replace(path)


def load_json(path, default):

    if not path.exists():
        return default

    try:
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)

    except (json.JSONDecodeError, OSError):
        print(f"Warning: Could not read {path.name}.")
        return default


def safe_int(value, default=0):

    try:
        number = int(value)
        return number if number >= 0 else default

    except (ValueError, TypeError, OverflowError):
        return default


# =====================================================
# 4. STOCK DATA STRUCTURE
# =====================================================

def create_stock_item(
    opening=0,
    added=0,
    sold=0,
    adjustment=0,
    price=0
):

    try:
        adjustment = int(adjustment)
    except (ValueError, TypeError):
        adjustment = 0

    return {
        "opening_stock": safe_int(opening),
        "added": safe_int(added),
        "sold": safe_int(sold),
        "adjustment": adjustment,
        "price": safe_int(price)
    }


def normalize_stock(stock):

    if not isinstance(stock, dict):
        stock = {}

    normalized = {}

    for dish, value in stock.items():

        dish = str(dish).lower().strip()

        if not dish:
            continue

        # Old integer-based stock compatibility.
        if isinstance(value, (int, float)) and not isinstance(value, bool):

            normalized[dish] = create_stock_item(
                opening=value,
                price=MENU.get(dish, 0)
            )

        elif isinstance(value, dict):

            normalized[dish] = create_stock_item(
                opening=value.get("opening_stock", 0),
                added=value.get("added", 0),
                sold=value.get("sold", 0),
                adjustment=value.get("adjustment", 0),
                price=value.get("price", MENU.get(dish, 0))
            )

        else:

            normalized[dish] = create_stock_item(
                price=MENU.get(dish, 0)
            )

    for dish, price in MENU.items():

        if dish not in normalized:

            normalized[dish] = create_stock_item(
                opening=0,
                price=price
            )

        elif not normalized[dish]["price"]:

            normalized[dish]["price"] = price

    # Restore additional dishes.
    for dish, item in normalized.items():

        if dish not in MENU and item["price"] > 0:
            MENU[dish] = item["price"]

    return normalized


# =====================================================
# 5. INITIALIZE SHOP
# =====================================================

def initialize_shop():

    now = datetime.now()
    today = now.strftime("%Y-%m-%d")

    session = load_json(SESSION_FILE, {})

    if not isinstance(session, dict):
        session = {}

    if session.get("date") != today:

        session = {
            "date": today,
            "opened_at": now.isoformat(timespec="seconds")
        }

        save_json(SESSION_FILE, session)

    elif not session.get("opened_at"):

        session["opened_at"] = now.isoformat(timespec="seconds")
        save_json(SESSION_FILE, session)

    stock = normalize_stock(
        load_json(STOCK_FILE, {})
    )

    sales = load_json(SALES_FILE, [])

    if not isinstance(sales, list):
        sales = []

    history = load_json(STOCK_HISTORY_FILE, [])

    if not isinstance(history, list):
        history = []

    save_json(STOCK_FILE, stock)
    save_json(SALES_FILE, sales)
    save_json(STOCK_HISTORY_FILE, history)

    print("\n===================================")
    print("          TIFFIN SHOP")
    print("===================================")
    print("Shop opened:", session["opened_at"])
    print("Stock database initialized.")
    print("===================================")

    return session, stock, sales, history


# =====================================================
# 6. MENU DISPLAY
# =====================================================

def show_menu():

    print("\n========== TIFFIN SHOP MENU ==========")

    for index, (dish, price) in enumerate(
        MENU.items(), start=1
    ):

        print(
            f"{index:2}. {dish.title():15} Rs. {price}"
        )

    print("======================================")

    print(
        f"\n{ASSISTANT_NAME}: "
        "Welcome! What would you like to order?"
    )

    print(
        f"{ASSISTANT_NAME}: "
        "You can order multiple dishes together."
    )


# =====================================================
# 7. STOCK CALCULATION
# =====================================================

def remaining_stock(stock, dish):

    item = stock.get(dish, {})

    opening = safe_int(item.get("opening_stock", 0))
    added = safe_int(item.get("added", 0))
    sold = safe_int(item.get("sold", 0))

    try:
        adjustment = int(item.get("adjustment", 0))
    except (ValueError, TypeError):
        adjustment = 0

    return max(
        0,
        opening + added + adjustment - sold
    )


# =====================================================
# 8. ORDER PARSING
# =====================================================

def understand_order(message):

    message = message.lower().strip()

    if client:

        prompt = f"""
You are an order parser for an Indian tiffin shop.

Available menu:
{json.dumps(MENU)}

Customer message:
{message}

Return ONLY valid JSON:

{{
  "items": [
    {{"dish": "idli", "quantity": 2}}
  ]
}}

Rules:
- Extract every dish and quantity.
- Use only available menu dishes.
- Do not invent dishes.
- If quantity is missing, use 1.
- Ignore customer-supplied prices.
- Return empty items if not an order.
"""

        try:

            from google.genai import types

            response = client.models.generate_content(
                model=MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json"
                )
            )

            result = json.loads(response.text)

            items = {}

            for item in result.get("items", []):

                dish = str(
                    item.get("dish", "")
                ).lower().strip()

                quantity = safe_int(
                    item.get("quantity", 0)
                )

                if dish in MENU and 0 < quantity <= 1000:

                    items[dish] = (
                        items.get(dish, 0) + quantity
                    )

            return items

        except Exception:
            print("Gemini parsing unavailable. Using local parser.")

    # Local fallback parser.
    items = {}

    for dish in MENU:

        pattern = (
            r"(\d+)\s*(?:x\s*)?"
            + re.escape(dish)
            + r"s?\b"
        )

        matches = re.findall(pattern, message)

        if matches:

            items[dish] = sum(
                int(value) for value in matches
            )

        elif re.search(
            r"\b" + re.escape(dish) + r"s?\b",
            message
        ):

            items[dish] = 1

    return items


# =====================================================
# 9. CHECK STOCK
# =====================================================

def check_order_stock(items, stock):

    for dish, quantity in items.items():

        available = remaining_stock(stock, dish)

        if quantity > available:

            print(
                f"\nSorry! Only {available} "
                f"{dish.title()} available."
            )

            return False

    return True


# =====================================================
# 10. COMPLETE CUSTOMER ORDER
# =====================================================

def complete_order(items, stock, sales):

    if not items:

        print(
            f"{ASSISTANT_NAME}: "
            "Sorry, I couldn't understand your order."
        )

        return

    if not check_order_stock(items, stock):
        return

    total = 0
    order_items = []

    print("\n========== ORDER BILL ==========")

    for dish, quantity in items.items():

        price = MENU[dish]
        subtotal = price * quantity

        total += subtotal

        order_items.append({
            "dish": dish,
            "quantity": quantity,
            "unit_price": price,
            "subtotal": subtotal
        })

        print(
            f"{dish.title():15} "
            f"{quantity:3} x Rs.{price:3} "
            f"= Rs.{subtotal}"
        )

    print("--------------------------------")
    print(f"TOTAL BILL: Rs. {total}")
    print("================================")

    confirm = input(
        "\nConfirm this order? (yes/no): "
    ).strip().lower()

    if confirm not in ("yes", "y"):

        print("Order cancelled.")
        return

    now = datetime.now()

    # Deduct confirmed orders.
    for dish, quantity in items.items():

        stock[dish]["sold"] += quantity

    sales.append({
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M:%S"),
        "items": order_items,
        "total": total
    })

    save_json(STOCK_FILE, stock)
    save_json(SALES_FILE, sales)

    print("\nORDER SUCCESSFULLY COMPLETED!")

    print(
        f"{ASSISTANT_NAME}: Thank you! Visit again."
    )

    print("\nUpdated remaining stock:")

    for dish in items:

        print(
            dish.title(),
            "remaining:",
            remaining_stock(stock, dish)
        )

# =====================================================
# 11. LIVE STOCK REPORT
# =====================================================

def live_stock_report(stock):

    print("\n" + "=" * 83)
    print("             TIFFIN SHOP LIVE STOCK REPORT")
    print("=" * 83)

    print(
        f"{'Dish':15}"
        f"{'Opening':10}"
        f"{'Added':10}"
        f"{'Adjusted':11}"
        f"{'Sold':10}"
        f"{'Remaining':12}"
    )

    print("-" * 83)

    totals = {
        "opening": 0,
        "added": 0,
        "adjustment": 0,
        "sold": 0,
        "remaining": 0
    }

    for dish in MENU:

        item = stock[dish]

        opening = safe_int(item["opening_stock"])
        added = safe_int(item["added"])
        sold = safe_int(item["sold"])

        adjustment = int(item.get("adjustment", 0))
        remaining = remaining_stock(stock, dish)

        totals["opening"] += opening
        totals["added"] += added
        totals["adjustment"] += adjustment
        totals["sold"] += sold
        totals["remaining"] += remaining

        print(
            f"{dish.title():15}"
            f"{opening:<10}"
            f"{added:<10}"
            f"{adjustment:<11}"
            f"{sold:<10}"
            f"{remaining:<12}"
        )

    print("-" * 83)

    print(
        f"{'TOTAL':15}"
        f"{totals['opening']:<10}"
        f"{totals['added']:<10}"
        f"{totals['adjustment']:<11}"
        f"{totals['sold']:<10}"
        f"{totals['remaining']:<12}"
    )

    print("=" * 83)

    print("\nSTOCK FORMULA:")
    print("Opening + Added + Adjusted - Sold = Remaining")

    print("Total dishes:", len(MENU))
    print(
        "Total remaining quantity:",
        totals["remaining"]
    )


# =====================================================
# 12. STOCK HISTORY
# =====================================================

def record_stock_history(
    history,
    action,
    dish,
    quantity,
    details=""
):

    history.append({
        "date": datetime.now().strftime("%Y-%m-%d"),
        "time": datetime.now().strftime("%H:%M:%S"),
        "action": action,
        "dish": dish,
        "quantity": quantity,
        "details": details
    })


def show_stock_history(history):

    print("\n========== STOCK HISTORY ==========")

    if not history:

        print("No stock history available.")
        return

    for entry in history:

        print(
            f"{entry.get('date', '')} "
            f"{entry.get('time', '')} | "
            f"{entry.get('action', '')} | "
            f"{entry.get('dish', '')} | "
            f"{entry.get('quantity', 0)} | "
            f"{entry.get('details', '')}"
        )

    print("=" * 80)


# =====================================================
# 13. MULTIPLE STOCK ADDITION
# =====================================================

def add_multiple_stock(stock, history):

    print("\n========== MULTIPLE STOCK ADDITION ==========")

    print("Example: idli=50, dosa=30, pongal=20")

    message = input(
        "\nEnter stock additions: "
    ).strip().lower()

    if message in ("cancel", "exit") or not message:
        return

    entries = re.split(r"[,;\n]+", message)

    updates = {}
    errors = []

    for entry in entries:

        entry = entry.strip()

        if not entry:
            continue

        match = re.fullmatch(
            r"([a-zA-Z][a-zA-Z ]*)\s*=\s*(\d+)",
            entry
        )

        if not match:

            errors.append(entry)
            continue

        dish = match.group(1).strip().lower()
        quantity = int(match.group(2))

        if dish not in MENU:

            errors.append(f"{dish} (unknown dish)")
            continue

        if quantity <= 0 or quantity > 100000:

            errors.append(f"{dish} (invalid quantity)")
            continue

        updates[dish] = updates.get(dish, 0) + quantity

    if errors:

        print("\nInvalid entries:")

        for error in errors:
            print("-", error)

        print("No stock was changed.")
        return

    if not updates:
        print("No valid stock additions.")
        return

    print("\nStock addition summary:")

    for dish, quantity in updates.items():

        print(
            f"{dish.title():15} "
            f"+{quantity} "
            f"New remaining: "
            f"{remaining_stock(stock, dish) + quantity}"
        )

    confirm = input(
        "\nConfirm all additions? (yes/no): "
    ).strip().lower()

    if confirm not in ("yes", "y"):

        print("Stock addition cancelled.")
        return

    for dish, quantity in updates.items():

        stock[dish]["added"] += quantity

        record_stock_history(
            history,
            "STOCK ADDED",
            dish,
            quantity,
            "Multiple stock addition"
        )

    save_json(STOCK_FILE, stock)
    save_json(STOCK_HISTORY_FILE, history)

    print("\nAll stock additions completed!")

    live_stock_report(stock)


# =====================================================
# 14. MULTIPLE STOCK UPDATES
# =====================================================

def update_multiple_stock(stock, history):

    print("\n========== MULTIPLE STOCK UPDATE ==========")

    print("Enter the NEW CURRENT remaining quantity.")
    print("Example: idli=100, dosa=50, pongal=40")

    message = input(
        "\nEnter updated quantities: "
    ).strip().lower()

    if message in ("cancel", "exit") or not message:
        return

    entries = re.split(r"[,;\n]+", message)

    updates = {}
    errors = []

    for entry in entries:

        entry = entry.strip()

        if not entry:
            continue

        match = re.fullmatch(
            r"([a-zA-Z][a-zA-Z ]*)\s*=\s*(\d+)",
            entry
        )

        if not match:

            errors.append(entry)
            continue

        dish = match.group(1).strip().lower()
        quantity = int(match.group(2))

        if dish not in MENU:

            errors.append(f"{dish} (unknown dish)")
            continue

        if quantity > 100000:

            errors.append(f"{dish} (quantity too large)")
            continue

        updates[dish] = quantity

    if errors:

        print("\nInvalid entries:")

        for error in errors:
            print("-", error)

        print("No stock was changed.")
        return

    if not updates:
        print("No valid updates.")
        return

    print("\nUpdate summary:")

    for dish, target in updates.items():

        current = remaining_stock(stock, dish)

        print(
            f"{dish.title():15} "
            f"Current: {current} "
            f"New: {target}"
        )

    confirm = input(
        "\nConfirm all stock updates? (yes/no): "
    ).strip().lower()

    if confirm not in ("yes", "y"):

        print("Stock update cancelled.")
        return

    for dish, target in updates.items():

        item = stock[dish]

        previous = remaining_stock(stock, dish)

        base = (
            item["opening_stock"]
            + item["added"]
            - item["sold"]
        )

        item["adjustment"] = target - base

        record_stock_history(
            history,
            "STOCK UPDATED",
            dish,
            target - previous,
            f"Previous: {previous}, New: {target}"
        )

    save_json(STOCK_FILE, stock)
    save_json(STOCK_HISTORY_FILE, history)

    print("\nAll stock updates completed!")

    live_stock_report(stock)


# =====================================================
# 15. INSERT NEW DISH
# =====================================================

def insert_new_dish(stock, history):

    print("\n========== INSERT NEW DISH ==========")

    dish = input(
        "Enter new dish name: "
    ).strip().lower()

    if not dish:

        print("Dish name cannot be empty.")
        return

    if not re.fullmatch(r"[a-zA-Z][a-zA-Z ]*", dish):

        print("Invalid dish name.")
        return

    if dish in MENU:

        print("This dish already exists.")
        return

    try:

        price = int(input("Enter selling price (Rs.): "))
        opening = int(input("Enter opening stock quantity: "))

        if price <= 0 or opening < 0:

            print("Invalid price or stock quantity.")
            return

    except ValueError:

        print("Please enter valid numbers.")
        return

    confirm = input(
        "\nAdd this dish to menu? (yes/no): "
    ).strip().lower()

    if confirm not in ("yes", "y"):

        print("Insertion cancelled.")
        return

    MENU[dish] = price

    stock[dish] = create_stock_item(
        opening=opening,
        price=price
    )

    record_stock_history(
        history,
        "NEW DISH INSERTED",
        dish,
        opening,
        f"Price: Rs.{price}"
    )

    save_json(STOCK_FILE, stock)
    save_json(STOCK_HISTORY_FILE, history)

    print("\nNew dish inserted successfully!")

    print("Dish:", dish.title())
    print("Price: Rs.", price)
    print("Opening stock:", opening)
    print("Remaining stock:", remaining_stock(stock, dish))


# =====================================================
# 16. STOCK MANAGEMENT MENU
# =====================================================

def stock_management(stock, history):

    while True:

        print("\n====================================")
        print("          STOCK MANAGEMENT")
        print("====================================")

        print("1. Live stock report")
        print("2. Add stock to multiple dishes")
        print("3. Update multiple dish quantities")
        print("4. Insert new dish")
        print("5. View stock history")
        print("6. Return to main menu")

        print("====================================")

        choice = input("\nChoose option: ").strip()

        if choice == "1":

            live_stock_report(stock)

        elif choice == "2":

            add_multiple_stock(stock, history)

        elif choice == "3":

            update_multiple_stock(stock, history)

        elif choice == "4":

            insert_new_dish(stock, history)

        elif choice == "5":

            show_stock_history(history)

        elif choice == "6":

            break

        else:

            print("Invalid option. Try again.")


# =====================================================
# 17. TOTAL SALES SINCE SHOP OPENING
# =====================================================

def total_sales_report(session, sales):

    opening_time = datetime.fromisoformat(
        session["opened_at"]
    )

    total_revenue = 0
    total_quantity = 0
    dish_summary = {}

    for sale in sales:

        try:

            sale_time = datetime.strptime(
                sale["date"] + " " + sale["time"],
                "%Y-%m-%d %H:%M:%S"
            )

        except (KeyError, ValueError, TypeError):

            continue

        if sale_time < opening_time:
            continue

        total_revenue += float(
            sale.get("total", 0)
        )

        for item in sale.get("items", []):

            dish = item.get("dish", "Unknown")
            quantity = safe_int(item.get("quantity", 0))

            total_quantity += quantity

            dish_summary[dish] = (
                dish_summary.get(dish, 0) + quantity
            )

    print("\n========== TOTAL SALES REPORT ==========")

    print("Shop:", SHOP_NAME)
    print("Opening time:", session["opened_at"])

    print("\nDish-wise sales:")

    for dish, quantity in dish_summary.items():

        print(f"{dish.title():15} {quantity} plates")

    print("----------------------------------------")

    print("Total items sold:", total_quantity)

    print(f"Total revenue: Rs. {total_revenue:.2f}")

    print("========================================")

    return total_revenue, total_quantity


# =====================================================
# 18. GEMINI BUSINESS ANALYSIS
# =====================================================

def ai_analysis(session, sales, stock):

    revenue, quantity = total_sales_report(
        session, sales
    )

    if not client:

        print(
            "\nGemini unavailable. "
            "Sales report shown above."
        )

        return

    report = {
        "revenue": revenue,
        "quantity_sold": quantity,
        "stock": stock,
        "sales": sales
    }

    prompt = f"""
You are an experienced Indian tiffin shop business analyst.

Analyze this actual shop data:

{json.dumps(report, indent=2)}

Provide:
1. Best-selling dishes.
2. Slow-selling dishes.
3. Total sales and revenue.
4. Current remaining stock.
5. Suggestions for tomorrow's preparation.

Use only supplied data.
Do not confuse revenue with profit.
"""

    try:

        response = client.models.generate_content(
            model=MODEL,
            contents=prompt
        )

        print(
            "\n========== MAYA'S BUSINESS ANALYSIS =========="
        )

        print(response.text)

    except Exception as error:

        print("Gemini analysis error:", error)


# =====================================================
# 19. CUSTOMER ORDER MODE
# =====================================================

def customer_mode(stock, sales):

    show_menu()

    while True:

        message = input(
            "\nCustomer order (or done/cancel): "
        ).strip()

        if message.lower() in (
            "done", "cancel", "exit"
        ):

            print("Customer session completed.")
            break

        if not message:
            continue

        items = understand_order(message)

        if not items:

            print(
                f"{ASSISTANT_NAME}: "
                "Please tell me your dish and quantity."
            )

            continue

        complete_order(items, stock, sales)


# =====================================================
# 20. MAIN PROGRAM
# =====================================================

def main():

    session, stock, sales, history = initialize_shop()

    print(f"\nWELCOME TO {SHOP_NAME}")
    print(f"YOUR AI ASSISTANT IS {ASSISTANT_NAME}")

    while True:

        print("\n========== MAIN MENU ==========")

        print("1. Start customer ordering")
        print("2. Show food menu")
        print("3. Live stock report")
        print("4. Stock management")
        print("5. Total sales since opening")
        print("6. Gemini business analysis")
        print("7. Exit")

        print("===============================")

        choice = input(
            "\nChoose option: "
        ).strip()

        if choice == "1":

            customer_mode(stock, sales)

        elif choice == "2":

            show_menu()

        elif choice == "3":

            live_stock_report(stock)

        elif choice == "4":

            stock_management(stock, history)

        elif choice == "5":

            total_sales_report(session, sales)

        elif choice == "6":

            ai_analysis(session, sales, stock)

        elif choice == "7":

            print("\nFINAL SHOP REPORT")

            total_sales_report(session, sales)

            live_stock_report(stock)

            print("\nThank you for using TIFFIN SHOP!")

            break

        else:

            print("Invalid option. Try again.")


# =====================================================
# 21. START APPLICATION
# =====================================================

if __name__ == "__main__":

    try:

        main()

    except KeyboardInterrupt:

        print("\nApplication stopped.")

    except Exception as error:

        print("\nApplication error:", error)

    finally:

        if client:

            try:
                client.close()
            except Exception:
                pass
