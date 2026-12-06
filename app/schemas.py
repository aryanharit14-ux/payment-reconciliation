from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Identifier = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
Paise = Annotated[int, Field(ge=-(2**63), le=2**63-1)]

class PaymentEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    event_id: Identifier
    transaction_ref: Identifier
    booking_id: Identifier
    amount_paise: Paise
    event_type: Literal["payment", "refund"]

class SettlementLine(BaseModel):
    batch_id: Identifier
    booking_id: Identifier
    transaction_ref: Identifier
    amount_paise: Paise
    fee_paise: Annotated[Paise, Field(ge=0)]

class ImportConflict(Exception):
    """A previously accepted identifier has conflicting data."""
