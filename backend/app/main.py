"""QuantFlow Phase 0: read-only research API. No broker connections."""
from fastapi import FastAPI, HTTPException, Query

from app.schemas import TradingDecision
from app.market_data import MarketSnapshot, SnapshotUnavailable, read_latest_snapshot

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


@app.get("/api/v1/market/snapshot", response_model=MarketSnapshot)
def latest_market_snapshot(symbol: str = Query(pattern=r"^[A-Za-z0-9._-]{1,64}$")) -> MarketSnapshot:
    """Read only a locally configured private export; never place or suggest trades."""
    try:
        return read_latest_snapshot(symbol)
    except SnapshotUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
