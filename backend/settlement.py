def _greedy_settlement(balances):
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
        debtors.sort(key=lambda x: x[1], reverse=True)
        creditors.sort(key=lambda x: x[1], reverse=True)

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


def simplify_debts(balances):
    greedy = _greedy_settlement(balances)

    people = [
        (person, balance)
        for person, balance in balances.items()
        if balance != 0
    ]

    n = len(people)

    if n == 0 or n > 16:
        return greedy

    size = 1 << n

    sums = [0] * size
    dp = [0] * size
    parent = [0] * size

    for mask in range(1, size):
        bit = mask & -mask
        index = bit.bit_length() - 1

        sums[mask] = sums[mask ^ bit] + people[index][1]

        remaining = mask
        best = -1

        while remaining:
            bit = remaining & -remaining
            previous = mask ^ bit

            if dp[previous] > best:
                best = dp[previous]
                parent[mask] = bit

            remaining ^= bit

        dp[mask] = best + int(sums[mask] == 0)

    order = []
    mask = size - 1

    while mask:
        bit = parent[mask]
        order.append(bit.bit_length() - 1)
        mask ^= bit

    order.reverse()

    transactions = []
    group = {}
    total = 0

    for index in order:
        person, balance = people[index]

        group[person] = balance
        total += balance

        if total == 0:
            transactions.extend(_greedy_settlement(group))
            group = {}

    if len(transactions) < len(greedy):
        return transactions

    return greedy


if __name__ == "__main__":
    balances = {
        "A": -800,
        "B": -700,
        "C": -500,
        "D": 1000,
        "E": 800,
        "F": 200
    }

    greedy = _greedy_settlement(balances)
    optimized = simplify_debts(balances)

    print("Greedy transfers:", len(greedy))
    print("Optimized transfers:", len(optimized))
    print(optimized)