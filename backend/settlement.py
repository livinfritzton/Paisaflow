def simplify_debts(balances):

    if sum(balances.values()) != 0:
        raise ValueError("Net balances must sum to zero")

    debtors = []
    creditors = []

    for person, balance in balances.items():

        if balance < 0:
            debtors.append([person, -balance])

        elif balance > 0:
            creditors.append([person, balance])

    transactions = []

    while debtors and creditors:

        debtors.sort(
            key=lambda x: x[1],
            reverse=True
        )

        creditors.sort(
            key=lambda x: x[1],
            reverse=True
        )

        debtor = debtors[0]
        creditor = creditors[0]

        amount = min(debtor[1], creditor[1])

        transactions.append({
            "from": debtor[0],
            "to": creditor[0],
            "amount_paise": amount
        })

        debtor[1] -= amount
        creditor[1] -= amount

        if debtor[1] == 0:
            debtors.pop(0)

        if creditor[1] == 0:
            creditors.pop(0)

    return transactions


if __name__ == "__main__":

    balances = {
        "Aarav": 60000,
        "Bhavya": -40000,
        "Charan": 20000,
        "Diya": -40000
    }

    print(simplify_debts(balances))