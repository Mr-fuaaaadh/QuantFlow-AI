"""QuantFlow Phase 0: read-only research API. No broker connections."""
from fastapi import FastAPI

from app.schemas import TradingDecision

app = FastAPI(title="QuantFlow AI", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "execution": "disabled"}


@app.get("/api/v1/decision/example", response_model=TradingDecision)
def example_decision() -> TradingDecision:
    """Safe placeholder; never represents a live trading recommendation."""
    return TradingDecision(
        symbol="XAUUSD",
        decision="WAIT",
        reasoning="Research foundation only; no market data or model connected.",
        execution_allowed=False,
        risk_approved=False,
        data_timestamp=None,
        expires_at=None,
    )
