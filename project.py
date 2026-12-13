import csv
import os
import re
from datetime import date
from fpdf import FPDF
from tabulate import tabulate

CSV_FILE = "expenses.csv"


def main():
    expenses = load_expenses(CSV_FILE)

    while True:
        print("\n=== SplitMate: Trip & Roommate Bill Splitter ===")
        print("1. Add new expense")
        print("2. View all expenses")
        print("3. Check balances & settlement plan")
        print("4. Export PDF settlement summary")
        print("5. Clear all expenses")
        print("6. Quit")

        choice = input("Select an option (1-6): ").strip()

        if choice == "1":
            title = input("What was the expense for? ")
            category = input("Category (Food/Travel/Stay/Other): ")
            amount_str = input("Total amount (Rs.): ")
            payer = input("Who paid the bill? ")
            group_str = input("Who shared it? (comma-separated names): ")

            try:
                item = validate_expense(title, category, amount_str, payer, group_str)
                expenses.append(item)
                save_expense(CSV_FILE, item)
                print(f"Added '{item['title']}' (Rs. {item['amount']:.2f}) paid by {item['payer']}.")
            except ValueError as err:
                print(f"Invalid input: {err}")

        elif choice == "2":
            if not expenses:
                print("No expenses logged yet.")
            else:
                table_data = []
                for idx, e in enumerate(expenses, start=1):
                    table_data.append([
                        idx,
                        e["title"],
                        e["category"],
                        f"Rs. {e['amount']:.2f}",
                        e["payer"],
                        ", ".join(e["members"]),
                    ])
                headers = ["#", "Item", "Category", "Amount", "Paid By", "Shared By"]
                print("\n" + tabulate(table_data, headers=headers, tablefmt="grid"))
                total = sum(e["amount"] for e in expenses)
                print(f"Total Group Spending: Rs. {total:.2f}")

        elif choice == "3":
            if not expenses:
                print("No expenses to calculate yet.")
            else:
                net = compute_net_balances(expenses)
                plan = generate_settlements(net)

                bal_rows = [[name, f"Rs. {val:+.2f}"] for name, val in sorted(net.items())]
                print("\n--- Net Balances ---")
                print(tabulate(bal_rows, headers=["Person", "Net Balance"], tablefmt="simple"))

                print("\n--- Who Pays Whom ---")
                if not plan:
                    print("All settled! Nobody owes anything.")
                else:
                    for step in plan:
                        print(f" * {step}")

        elif choice == "4":
            if not expenses:
                print("Add at least one expense before creating a PDF.")
            else:
                net = compute_net_balances(expenses)
                plan = generate_settlements(net)
                pdf_name = "trip_settlement.pdf"
                create_pdf_report(expenses, plan, pdf_name)
                print(f"PDF summary generated: {pdf_name}")

        elif choice == "5":
            confirm = input("Type YES to delete all saved expenses: ").strip()
            if confirm == "YES":
                expenses.clear()
                if os.path.exists(CSV_FILE):
                    os.remove(CSV_FILE)
                print("All expense records cleared.")
            else:
                print("Cancelled.")

        elif choice == "6":
            print("Exiting SplitMate. Goodbye!")
            break

        else:
            print("Please enter a valid number between 1 and 6.")


def validate_expense(title, category, amount_str, payer, group_str):
    clean_title = title.strip()
    if not clean_title:
        raise ValueError("Expense title cannot be blank.")

    clean_cat = category.strip().title() or "Other"
    allowed_cats = {"Food", "Travel", "Stay", "Other"}
    if clean_cat not in allowed_cats:
        raise ValueError("Category must be Food, Travel, Stay, or Other.")

    if not re.fullmatch(r"\d+(\.\d{1,2})?", amount_str.strip()):
        raise ValueError("Amount must be a positive number (up to 2 decimal places).")

    amount = float(amount_str.strip())
    if amount <= 0:
        raise ValueError("Amount must be greater than zero.")

    clean_payer = payer.strip().title()
    if not re.fullmatch(r"[A-Za-z ]+", clean_payer):
        raise ValueError("Payer name should only contain letters.")

    raw_members = [m.strip().title() for m in group_str.split(",") if m.strip()]
    members = []
    for m in raw_members:
        if not re.fullmatch(r"[A-Za-z ]+", m):
            raise ValueError(f"Invalid participant name: '{m}'.")
        if m not in members:
            members.append(m)

    if not members:
        raise ValueError("At least one person must share the expense.")

    return {
        "title": clean_title,
        "category": clean_cat,
        "amount": round(amount, 2),
        "payer": clean_payer,
        "members": members,
    }


def compute_net_balances(expenses):
    balances = {}
    for item in expenses:
        payer = item["payer"]
        amount = item["amount"]
        members = item["members"]
        split_share = amount / len(members)

        balances[payer] = balances.get(payer, 0.0) + amount
        for person in members:
            balances[person] = balances.get(person, 0.0) - split_share

    return {person: round(val, 2) for person, val in balances.items()}


def generate_settlements(balances):
    owes = []
    owed = []

    for person, amount in balances.items():
        if amount < -0.01:
            owes.append([person, round(-amount, 2)])
        elif amount > 0.01:
            owed.append([person, round(amount, 2)])

    owes.sort(key=lambda x: x[1], reverse=True)
    owed.sort(key=lambda x: x[1], reverse=True)

    transactions = []
    i, j = 0, 0

    while i < len(owes) and j < len(owed):
        debtor, debt_amt = owes[i]
        creditor, cred_amt = owed[j]

        transfer = round(min(debt_amt, cred_amt), 2)
        if transfer > 0:
            transactions.append(f"{debtor} pays {creditor} Rs. {transfer:.2f}")

        owes[i][1] = round(debt_amt - transfer, 2)
        owed[j][1] = round(cred_amt - transfer, 2)

        if owes[i][1] <= 0.009:
            i += 1
        if owed[j][1] <= 0.009:
            j += 1

    return transactions


def load_expenses(filepath):
    if not os.path.exists(filepath):
        return []

    records = []
    with open(filepath, mode="r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            records.append({
                "title": row["title"],
                "category": row["category"],
                "amount": float(row["amount"]),
                "payer": row["payer"],
                "members": row["members"].split("|"),
            })
    return records


def save_expense(filepath, item):
    exists = os.path.exists(filepath)
    with open(filepath, mode="a", newline="", encoding="utf-8") as file:
        fields = ["title", "category", "amount", "payer", "members"]
        writer = csv.DictWriter(file, fieldnames=fields)
        if not exists:
            writer.writeheader()
        writer.writerow({
            "title": item["title"],
            "category": item["category"],
            "amount": f"{item['amount']:.2f}",
            "payer": item["payer"],
            "members": "|".join(item["members"]),
        })


def create_pdf_report(expenses, transactions, filename):
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.add_page()

    pdf.set_font("helvetica", "B", 20)
    pdf.cell(0, 14, "SplitMate - Expense Settlement Report", align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("helvetica", "I", 10)
    pdf.cell(0, 8, f"Generated on: {date.today().isoformat()}", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)

    total_spent = sum(e["amount"] for e in expenses)
    pdf.set_font("helvetica", "B", 13)
    pdf.cell(0, 10, f"1. Expense Log (Total: Rs. {total_spent:.2f})", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("helvetica", "", 11)
    for idx, e in enumerate(expenses, start=1):
        shared = ", ".join(e["members"])
        line = f"{idx}. {e['title']} [{e['category']}] - Rs. {e['amount']:.2f} (Paid by {e['payer']}; Split: {shared})"
        pdf.cell(0, 8, line, new_x="LMARGIN", new_y="NEXT")

    pdf.ln(6)
    pdf.set_font("helvetica", "B", 13)
    pdf.cell(0, 10, "2. Final Settlement Instructions", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("helvetica", "", 11)
    if not transactions:
        pdf.cell(0, 8, "Everyone is already settled up.", new_x="LMARGIN", new_y="NEXT")
    else:
        for step in transactions:
            pdf.cell(0, 8, f"- {step}", new_x="LMARGIN", new_y="NEXT")

    pdf.output(filename)


if __name__ == "__main__":
    main()
