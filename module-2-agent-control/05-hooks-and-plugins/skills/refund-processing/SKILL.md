---
name: refund-processing
description: Step-by-step process for handling a customer refund request, including eligibility checks.
---
# Refund processing

1. Look up the customer with lookup_customer.
2. Get the order with get_order_history and confirm the order belongs to this customer.
3. Refunds are allowed within 30 days of delivery. If the window has passed, say so and offer store credit instead.
4. Confirm the refund amount matches the order amount exactly.
5. Call process_refund, then tell the customer the order id, item and amount.
