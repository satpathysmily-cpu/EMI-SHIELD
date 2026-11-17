
def calculate_emi(price, processing_fee, other_charges,
                  months, annual_rate):

    # Validate inputs
    if price <= 0:
        raise ValueError("Loan amount must be greater than zero.")

    if processing_fee < 0 or other_charges < 0:
        raise ValueError("Charges cannot be negative.")

    if months <= 0 or annual_rate < 0:
        raise ValueError("Invalid duration or interest rate.")

    # Convert annual interest into monthly interest
    monthly_rate = annual_rate / 1200

    # Calculate EMI
    if monthly_rate == 0:
        emi = price / months

    else:
        emi = (
            price * monthly_rate *
            (1 + monthly_rate) ** months
        ) / (
            (1 + monthly_rate) ** months - 1
        )

    # Calculate total cost
    total_emi = emi * months

    total_fees = processing_fee + other_charges

    total_payable = total_emi + total_fees

    extra_cost = total_payable - price

    # Return results
    return {
        "monthly_emi": emi,
        "total_emi": total_emi,
        "total_fees": total_fees,
        "total_payable": total_payable,
        "extra_cost": extra_cost
    }