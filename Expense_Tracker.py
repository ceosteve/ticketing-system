import json
from datetime import datetime



class ExpenseLogger:
    def __init__(self, filename):
        self.filename = filename

    def __enter__(self):
        self.file = open(self.filename,"a")
        return self.file

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.file.close()

import time

def log_function_call(func):
    def wrapper(*args, **kwargs):
        start = time.time()
        try:
            result = func(*args, **kwargs)
            end = time.time()
            with ExpenseLogger("Expenses.txt") as file:
                file.write(f"{datetime.now()} | {func.__name__} called | Args: {args} | Time: {end-start:.2f}s\n")
            return result
        except Exception as e:
            with ExpenseLogger("Expenses.txt") as file:
                file.write(f"{datetime.now()} | Error in {func.__name__} | {str(e)}\n")
            raise
    return wrapper


class Expense:
    total_expenses = 0
    all_expenses = []
    expense_categories = ["FOOD", "TRANSPORT","PERSONAL","BILLS","SAVINGS"]

    def categories(self):
        print("Available Categories:")
        for i, cat in enumerate(Expense.expense_categories, 1):
            print(f"{i}.{cat}")

    @log_function_call
    def user_input(self):
        choice = input("Enter category of expense: ").upper()
        if choice not in Expense.expense_categories:
            print(f"{choice} not in the category list. Adding it now")
            Expense.expense_categories.append(choice)
            self.save_categories()

        try:
            amount = float(input("Enter amount you have spent: "))
        except ValueError:
            print("Invalid amount. Amount must be a number")
            return

        try:
            date_input = input("Enter date (YYYY-MM-DD): ")
            date_parsed = datetime.strptime(date_input, "%Y-%m-%d").date()

        except ValueError:
            print("Invalid date format! Use YYYY-MM-DD")
            return


        Expense.total_expenses += amount
        Expense.all_expenses.append({
            "Category": choice,
            "Amount": amount,
            "Date": date_input
        })
        self.save_expenses(Expense.all_expenses)


    def __init__(self):
        self.user_expenses = []
        self.load_expenses()
        self.load_categories()

    def view_expenses(self):
        print("\n -----Expenses Summary-----")
        for entry in Expense.all_expenses:
            print(f"{entry['Date']:<10} | {entry['Category']:<10} | KES {entry['Amount']}")

    def summary_by_category(self):
        print("\n ----Total by Category----")
        totals = {}

        for entry in Expense.all_expenses:
            cat = entry["Category"]
            amt = entry["Amount"]
            totals[cat] = totals.get(cat,0) + amt

        for cat, total in totals.items():
            print(f"{cat:<15} - KES {total:.2f}")


    def save_expenses(self, expenses):
        with open("expenses.json", "w") as file:
            json.dump(expenses, file, indent=4)

    def load_expenses(self):
        try:
            with open("expenses.json", "r") as file:
                Expense.all_expenses= json.load(file)
        except FileNotFoundError:
            Expense.all_expenses = []

    def load_categories(self):
        try:
            with open("categories.json", "r") as file:
                Expense.expense_categories = json.load(file)
        except FileNotFoundError:
                Expense.expense_categories = ["FOOD", "TRANSPORT", "PERSONAL", "BILLS", "SAVINGS"]

    def save_categories(self):
            with open("categories.json", "w") as file:
                json.dump(Expense.expense_categories, file, indent=4)


new_expense = Expense()

while True:
    print("\n====EXPENSE TRACKER====")
    print("1.View Categories")
    print("2. Add Expenses")
    print("3.View Expenses")
    print("4. Summary by category")
    print("5. Exit")

    choice = input("Enter your choice (1-5): ")

    if choice == "1":
        new_expense.categories()
    elif choice == "2":
        new_expense.user_input()
    elif choice == "3":
        new_expense.view_expenses()
    elif choice == "4":
        new_expense.summary_by_category()
    elif choice == "5":
        print("Goodbye")
        break
    else:
        print("Invalid choice. Try again")










