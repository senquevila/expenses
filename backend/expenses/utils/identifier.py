import hashlib
from datetime import date
from decimal import Decimal
from typing import Union


def make_transaction_identifier(
    payment_date: date,
    description: str,
    amount: Union[Decimal, float, int],
    currency_alpha3: str,
    occurrence: int = 1,
) -> str:
    """Canonical identifier for a transaction, derivable from stored fields.

    `occurrence` tells apart identical rows inside the same file (2nd, 3rd...).
    The first occurrence keeps the original hash so existing identifiers stay valid.
    """
    d = Decimal(str(amount))
    fields = [
        str(payment_date),
        str(description or ""),
        f"{abs(d):.2f}",
        str(currency_alpha3 or ""),
    ]
    if occurrence > 1:
        fields.append(f"#{occurrence}")
    return hashlib.sha256("".join(fields).encode()).hexdigest()
