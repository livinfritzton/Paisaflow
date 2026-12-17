from backend.expense_math import equal_split


def calculate_itemized_bill(items):

    if not items:
        raise ValueError("Add at least one item")

    total_base = 0
    total_gst = 0
    total_amount = 0

    shares = {}
    item_details = []

    for item in items:

        name = item["name"].strip()
        price = item["price_paise"]
        gst_rate = item["gst_rate"]
        participants = item["participants"]

        if not name:
            raise ValueError("Item name cannot be empty")

        if type(price) is not int or price <= 0:
            raise ValueError("Invalid item price")

        if type(gst_rate) is not int or not 0 <= gst_rate <= 100:
            raise ValueError("Invalid GST rate")

        gst = (price * gst_rate + 50) // 100

        final_price = price + gst

        item_shares = equal_split(
            final_price,
            participants
        )

        for person, share in item_shares.items():
            shares[person] = shares.get(person, 0) + share

        total_base += price
        total_gst += gst
        total_amount += final_price

        item_details.append({
            "name": name,
            "price_paise": price,
            "gst_rate": gst_rate,
            "gst_paise": gst,
            "total_paise": final_price,
            "shares": item_shares
        })

    return {
        "base_paise": total_base,
        "gst_paise": total_gst,
        "total_paise": total_amount,
        "shares": shares,
        "items": item_details
    }


if __name__ == "__main__":

    items = [
        {
            "name": "Food",
            "price_paise": 60000,
            "gst_rate": 5,
            "participants": ["A", "B", "C"]
        },
        {
            "name": "Special meal",
            "price_paise": 40000,
            "gst_rate": 18,
            "participants": ["D"]
        },
        {
            "name": "Water",
            "price_paise": 800,
            "gst_rate": 0,
            "participants": ["A", "B", "C", "D"]
        }
    ]

    result = calculate_itemized_bill(items)

    print("Base:", result["base_paise"])
    print("GST:", result["gst_paise"])
    print("Total:", result["total_paise"])
    print("Shares:", result["shares"])