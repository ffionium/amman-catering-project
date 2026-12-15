from collections.abc import Iterable
from decimal import Decimal
from typing import Annotated

from pydantic import Field, PlainSerializer, StringConstraints

# Shared field types, so every object model follows the schema the same way.

# Contact numbers are strings (to keep leading zeros) that may only contain digits
ContactNumber = Annotated[str, StringConstraints(pattern=r'^[0-9]+$')]

# Money type alias - decimal with two places, e.g. 1000.00
Money = Annotated[
    Decimal,
    Field(decimal_places=2),
    PlainSerializer(lambda value: f'{value:.2f}', return_type=str, when_used='json'),
]

# Ids look like 'CA-0001'. More than four digits are allowed so ids can grow past 9999
CompanyAccountId = Annotated[str, StringConstraints(pattern=r'^CA-[0-9]{4,}$')]
CustomerId = Annotated[str, StringConstraints(pattern=r'^CU-[0-9]{4,}$')]
JobId = Annotated[str, StringConstraints(pattern=r'^JB-[0-9]{4,}$')]
AmmanCateringStaffId = Annotated[str, StringConstraints(pattern=r'^AC-[0-9]{4,}$')]

ACCOUNT_PREFIX = 'CA'
CUSTOMER_PREFIX = 'CU'
JOB_PREFIX = 'JB'
STAFF_PREFIX = 'AC'


def next_id(prefix: str, existing_ids: Iterable[str]) -> str:
    """Return the id after the highest existing one, e.g. 'CA-0003' -> 'CA-0004'."""
    highest = max((int(i.split('-')[1]) for i in existing_ids), default=0)
    return f'{prefix}-{highest + 1:04d}'
