import os
import os
import csv
import json
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
from google import genai
from google.genai import types

# ==================================================
# 1. CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parent

SALES_FILE = BASE_DIR / "sales.csv"
SESSION_FILE = BASE_DIR / "store_session.json"

load_dotenv(BASE_DIR / ".env", override=True)

API_KEY = os.getenv("GEMINI_API_KEY", "").strip()

if not API_KEY:
    raise ValueError("GEMINI_API_KEY missing in .env")

client = genai.Client(api_key=API_KEY)

# Use the model that worked in your connection test.
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")


# ==================================================
# 2. STORE OPENING SESSION
# ==================================================

def initialize_store():

    today = datetime.now().strftime("%Y-%m-%d")

    if SESSION_FILE.exists():

        with open(SESSION_FILE, "r") as file:
            session = json.load(file)

        if session.get("date") == today:
            print("Existing store session restored.")
            return session

    session = {
        "date": today,
        "opened_at": datetime.now().isoformat(
            timespec="seconds"
        )
    }

    with open(SESSION_FILE, "w") as file:
        json.dump(session, file, indent=4)

    print("New store session started.")
    print("Opening time:", session["opened_at"])

    return session


# ==================================================
# 3. CREATE SALES DATABASE
# ==================================================

def initialize_database():

    if not SALES_FILE.exists():

        with open(
            SALES_FILE,
            "w",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.writer(file)

            writer.writerow([
                "Date",
                "Time",
                "Dish",
                "Quantity",
                "Unit_Price",
                "Total"
            ])


# ==================================================
# 4. GEMINI UNDERSTANDS SALES INPUT
# ==================================================

def understand_sales(user_message):

    prompt = f"""
You are a hotel sales recording agent.

Convert the cashier's sales message into JSON.

Cashier message:
{user_message}

Return ONLY valid JSON in this format:

{{
  "sales": [
    {{
      "dish": "Idli",
      "quantity": 20,
      "unit_price": 10
    }}
  ],
  "needs_clarification": false,
  "question": ""
}}

Rules:
1. Extract every dish mentioned.
2. Never invent quantities or prices.
3. Quantity must be a positive integer.
4. Unit price must be a non-negative number.
5. If the price or quantity is missing or ambiguous,
   set needs_clarification to true.
6. Do not record incomplete sales.
7. Ignore requests that are not sales updates.
"""

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json"
        )
    )

    return json.loads(response.text)


# ==================================================
# 5. APPEND SALES TO DATABASE
# ==================================================

def append_sales(sales):

    now = datetime.now()

    with open(
        SALES_FILE,
        "a",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.writer(file)

        for sale in sales:

            dish = str(sale["dish"]).strip()
            quantity = int(sale["quantity"])
            price = float(sale["unit_price"])

            if not dish or quantity <= 0 or price < 0:
                raise ValueError("Invalid sales information.")

            total = quantity * price

            writer.writerow([
                now.strftime("%Y-%m-%d"),
                now.strftime("%H:%M:%S"),
                dish,
                quantity,
                price,
                total
            ])

            print(
                f"Recorded: {quantity} x {dish} "
                f"= Rs. {total:.2f}"
            )


# ==================================================
# 6. CALCULATE SALES FROM STORE OPENING
# ==================================================


def calculate_sales(session):

    opening_time = datetime.fromisoformat(
        session["opened_at"]
    )

    dish_sales = {}
    total_quantity = 0
    total_revenue = 0.0

    with open(
        SALES_FILE,
        "r",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:

            sale_time = datetime.strptime(
                row["Date"].strip() + " " + row["Time"].strip(),
                "%Y-%m-%d %H:%M:%S"
            )

            if sale_time < opening_time:
                continue

            dish = row["Dish"].strip()
            quantity = int(row["Quantity"])

            # Support old and new CSV formats
            if row.get("Total", "").strip():
                amount = float(row["Total"])
            else:
                price = row.get("Unit_Price", "").strip()

                if not price:
                    price = row.get("Price", "").strip()

                if not price:
                    raise ValueError(
                        "Price column missing in sales.csv"
                    )

                amount = quantity * float(price)

            if dish not in dish_sales:
                dish_sales[dish] = {
                    "quantity": 0,
                    "revenue": 0.0
                }

            dish_sales[dish]["quantity"] += quantity
            dish_sales[dish]["revenue"] += amount

            total_quantity += quantity
            total_revenue += amount

    return dish_sales, total_quantity, total_revenue



# ==================================================
# 7. PRINT LIVE SALES REPORT
# ==================================================

def print_report(session):

    sales, quantity, revenue = calculate_sales(session)

    print("\n" + "=" * 48)
    print("          HOTEL SALES REPORT")
    print("=" * 48)

    print("Date:", session["date"])
    print("Store opened:", session["opened_at"])

    print("-" * 48)

    if not sales:
        print("No sales recorded since opening.")

    for dish, data in sales.items():

        print(
            f"{dish:<20} "
            f"{data['quantity']:>5} plates "
            f"Rs. {data['revenue']:.2f}"
        )

    print("-" * 48)

    print("TOTAL FOOD SOLD:", quantity, "plates")
    print(f"TOTAL REVENUE: Rs. {revenue:.2f}")

    print("=" * 48)

    return sales, quantity, revenue


# ==================================================
# 8. GEMINI SALES ANALYSIS
# ==================================================

def ai_sales_analysis(session):

    sales, quantity, revenue = calculate_sales(session)

    if not sales:
        print("No sales available for AI analysis.")
        return

    prompt = f"""
You are an experienced hotel business analyst.

Analyze these actual sales recorded since store opening.

Dish-wise sales:
{json.dumps(sales, indent=2)}

Total food sold: {quantity}
Total revenue: Rs. {revenue:.2f}

Give:
1. Best-selling dish.
2. Lowest-selling dish.
3. Dish-wise sales observations.
4. Total revenue summary.
5. Suggestions for tomorrow's food preparation.

Do not invent any sales figures.
Do not confuse revenue with profit.
"""

    print("\nGemini is analyzing your hotel sales...")

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt
    )

    print("\n" + "=" * 48)
    print("          GEMINI AI ANALYSIS")
    print("=" * 48)
    print(response.text)
    print("=" * 48)


# ==================================================
# 9. MAIN GEMINI AGENT LOOP
# ==================================================

def main():

    initialize_database()

    session = initialize_store()

    print("\nGEMINI HOTEL SALES AGENT STARTED")

    while True:

        print("\n1. Enter sales")
        print("2. Print total sales since opening")
        print("3. Gemini AI sales analysis")
        print("4. Exit")

        choice = input("\nEnter choice: ").strip()

        if choice == "1":

            message = input("Enter sales update: ").strip()

            if not message:
                continue

            try:

                print("Gemini is understanding sales...")

                result = understand_sales(message)

                if result.get("needs_clarification"):
                    print("Please clarify:", result.get("question"))
                    continue

                sales = result.get("sales", [])

                if not sales:
                    print("No valid sales found.")
                    continue

                append_sales(sales)

                print("Sales saved successfully!")

            except Exception as error:
                print("Sales error:", error)

        elif choice == "2":

            print_report(session)

        elif choice == "3":

            try:
                ai_sales_analysis(session)

            except Exception as error:
                print("AI analysis error:", error)

        elif choice == "4":

            print("\nFinal sales report:")
            print_report(session)

            print("Agent stopped.")
            break

        else:
            print("Invalid option.")


# ==================================================
# 10. START PROGRAM
# ==================================================

if __name__ == "__main__":

    try:
        main()

    except KeyboardInterrupt:
        print("\nAgent stopped.")

    finally:
        client.close()
