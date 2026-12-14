
import os
import csv
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
from google import genai

# -----------------------------
# GEMINI CONFIGURATION
# -----------------------------

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env", override=True)

API_KEY = os.getenv("GEMINI_API_KEY", "").strip()

if not API_KEY:
    raise ValueError("Gemini API key missing!")

client = genai.Client(api_key=API_KEY)

MODEL = "gemini-3.8-flash"

SALES_FILE = BASE_DIR / "sales.csv"


# -----------------------------
# INITIALIZE SALES DATABASE
# -----------------------------

def initialize_sales():

    if not SALES_FILE.exists():

        with open(SALES_FILE, "w", newline="") as file:

            writer = csv.writer(file)

            writer.writerow([
                "Date",
                "Time",
                "Dish",
                "Quantity",
                "Price"
            ])


# -----------------------------
# ADD FOOD SALES
# -----------------------------

def add_sale(dish, quantity, price):

    now = datetime.now()

    with open(SALES_FILE, "a", newline="") as file:

        writer = csv.writer(file)

        writer.writerow([
            now.strftime("%Y-%m-%d"),
            now.strftime("%H:%M:%S"),
            dish,
            quantity,
            price
        ])

    print(f"{quantity} {dish} sold successfully!")


# -----------------------------
# CALCULATE MORNING SALES
# -----------------------------

def morning_sales():

    today = datetime.now().strftime("%Y-%m-%d")

    sales = {}
    revenue = 0
    total_quantity = 0

    with open(SALES_FILE, "r", newline="") as file:

        reader = csv.DictReader(file)

        for row in reader:

            if row["Date"] != today:
                continue

            # Morning sales: before 12 PM
            if row["Time"] >= "12:00:00":
                continue

            dish = row["Dish"]

            quantity = int(row["Quantity"])
            price = float(row["Price"])

            sales[dish] = sales.get(dish, 0) + quantity

            revenue += quantity * price
            total_quantity += quantity

    print("\n================================")
    print("       MORNING SALES REPORT")
    print("================================")

    if not sales:
        print("No morning sales recorded.")
    else:
        for dish, quantity in sales.items():
            print(f"{dish}: {quantity} plates")

    print("--------------------------------")
    print("Total food sold:", total_quantity)
    print(f"Total revenue: Rs. {revenue:.2f}")
    print("================================")

    return sales, revenue, total_quantity


# -----------------------------
# GEMINI SALES ANALYSIS
# -----------------------------

def gemini_analysis():

    sales, revenue, quantity = morning_sales()

    if not sales:
        return

    prompt = f"""
    You are a hotel sales analysis agent.

    Morning food sales:
    {sales}

    Total quantity sold: {quantity}
    Total revenue: Rs. {revenue:.2f}

    Provide:
    1. Most popular dish.
    2. Total food sold.
    3. Revenue summary.
    4. Suggestions for tomorrow.

    Use only the supplied sales data.
    """

    print("\nGemini is analyzing sales...")

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt
    )

    print("\nGEMINI SALES ANALYSIS")
    print(response.text)


# -----------------------------
# MAIN AGENT LOOP
# -----------------------------

def main():

    initialize_sales()

    print("\nWELCOME TO GEMINI HOTEL SALES AGENT")

    while True:

        print("\n1. Add food sale")
        print("2. Print morning sales")
        print("3. Gemini sales analysis")
        print("4. Exit")

        choice = input("\nChoose option: ").strip()

        if choice == "1":

            dish = input("Dish name: ").strip()

            try:
                quantity = int(input("Quantity sold: "))
                price = float(input("Price per plate: "))

                if not dish or quantity <= 0 or price < 0:
                    print("Invalid sale details.")
                    continue

                add_sale(dish, quantity, price)

            except ValueError:
                print("Enter valid quantity and price.")

        elif choice == "2":

            morning_sales()

        elif choice == "3":

            gemini_analysis()

        elif choice == "4":

            print("Gemini Sales Agent stopped.")
            break

        else:

            print("Invalid option.")


if __name__ == "__main__":

    try:
        main()
    finally:
        client.close()
