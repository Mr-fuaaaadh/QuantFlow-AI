"""Strict advisory decision contract for research and demo systems."""
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Decision(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    WAIT = "WAIT"
    HOLD = "HOLD"
    EXIT = "EXIT"


class TradingDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    symbol: str = Field(min_length=1)
    decision: Decision
    reasoning: str = Field(min_length=1)
    data_timestamp: datetime | None = None
    expires_at: datetime | None = None
    entry_price: float | None = Field(default=None, gt=0)
    stop_loss: float | None = Field(default=None, gt=0)
    take_profit: float | None = Field(default=None, gt=0)
    execution_allowed: bool = False
    risk_approved: bool = False

    @model_validator(mode="after")
    def enforce_phase_zero_safety(self):
        if self.execution_allowed or self.risk_approved:
            raise ValueError("Phase 0 forbids execution or risk approval")
        if self.decision in (Decision.BUY, Decision.SELL):
            raise ValueError("Phase 0 forbids actionable entry decisions")
        return self
