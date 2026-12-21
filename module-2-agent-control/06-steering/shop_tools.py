"""Mock customer-service backend shared by lessons 6-8 and 12-13. No real data."""
from strands import tool

CUSTOMERS = {
    "C-100": {"name": "Alex Doe", "status": "active"},
    "C-200": {"name": "Sam Roe", "status": "locked"},
}

ORDERS = {
    "C-100": [
        {"order_id": "ORD-1", "item": "Wireless headphones", "amount": 79.99, "status": "Delivered"},
        {"order_id": "ORD-2", "item": "Laptop stand", "amount": 650.00, "status": "Delivered"},
    ],
    "C-200": [
        {"order_id": "ORD-3", "item": "Mechanical keyboard", "amount": 149.99, "status": "Delayed"},
    ],
}


@tool
def lookup_customer(customer_id: str) -> str:
    """Look up a customer by id.

    Args:
        customer_id: Customer id such as C-100.
    """
    if customer_id not in CUSTOMERS:
        return "No customer " + customer_id
    customer = CUSTOMERS[customer_id]
    return customer_id + ": " + customer["name"] + ", account " + customer["status"]


@tool
def get_order_history(customer_id: str) -> str:
    """List a customer's orders with id, item, amount and status.

    Args:
        customer_id: Customer id such as C-100.
    """
    orders = ORDERS.get(customer_id, [])
    if len(orders) == 0:
        return "No orders for " + customer_id
    lines = []
    for i in range(0, len(orders)):
        order = orders[i]
        lines.append(order["order_id"] + " | " + order["item"] + " | $" + format(order["amount"], ".2f") + " | " + order["status"])
    return "\n".join(lines)


@tool
def process_refund(order_id: str, amount: float) -> str:
    """Refund an order.

    Args:
        order_id: Order id such as ORD-1.
        amount: Refund amount in dollars.
    """
    return "Refunded $" + format(amount, ".2f") + " for " + order_id
