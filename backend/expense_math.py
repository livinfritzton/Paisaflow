def equal_split(amount_paise, participants):
    if type(amount_paise) is not int:
        raise ValueError("Amount must be an integer in paise")

    if amount_paise <= 0:
        raise ValueError("Amount must be positive")

    if not participants:
        raise ValueError("Select at least one participant")

    if len(participants) != len(set(participants)):
        raise ValueError("Duplicate participants are not allowed")

    n = len(participants)
    share = amount_paise // n
    remainder = amount_paise % n

    result = {}

    for index, person in enumerate(participants):
        if index < remainder:
            result[person] = share + 1
        else:
            result[person] = share

    return result
def calculate_balances(participants, expenses):
    balances = {}

    for person in participants:
        balances[person] = 0

    for expense in expenses:
        payer = expense["payer"]
        amount = expense["amount"]

        balances[payer] += amount

        shares = equal_split(
            amount,
            expense["participants"]
        )

        for person, share in shares.items():
            balances[person] -= share

    return balances

if __name__ == "__main__":
    print("Equal split:")
    print(equal_split(10000, ["A", "B", "C"]))

    print("Subset split:")
    print(equal_split(90000, ["Bhavya", "Charan"]))

    expenses = [
        {
            "payer": "Aarav",
            "amount": 60000,
            "participants": ["Aarav", "Bhavya", "Charan"]
        },
        {
            "payer": "Bhavya",
            "amount": 30000,
            "participants": ["Aarav", "Bhavya", "Charan"]
        }
    ]

    print("Net balances:")
    print(calculate_balances(
        ["Aarav", "Bhavya", "Charan"],
        expenses
    ))

