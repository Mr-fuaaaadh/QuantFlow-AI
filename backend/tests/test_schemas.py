import pytest
from pydantic import ValidationError

from app.schemas import TradingDecision


def test_actionable_signals_fail_closed():
    with pytest.raises(ValidationError):
        TradingDecision(
            symbol="XAUUSD",
            decision="BUY",
            reasoning="Not permitted in Phase 0",
        )


def test_execution_approval_fails_closed():
    with pytest.raises(ValidationError):
        TradingDecision(
            symbol="EURUSD",
            decision="WAIT",
            reasoning="Cannot approve execution",
            execution_allowed=True,
        )
