# Phase 2.3 — Synthetic ML Preparation

This phase introduces `backend/app/ml_preparation.py` for **offline synthetic-fixture preparation only**. It does not train a machine-learning model, authorize MT5 data, import datasets or execute orders.

- Point-in-time features: last **fully closed** candle close, close-to-previous-close delta, Phase 2.1 simple ATR and structure bias. `analyze_as_of` from Phase 2.2 blocks incomplete and gapped input. All output rows have `execution_allowed=False`.
- Chronological train/validation/test partitioning: sorted timestamps, single timeframe and strictly positive configurable time embargo between adjacent partitions. The test segment is the untouched suffix. **No target labels are constructed here**; any future labeling work must explicitly set a forward horizon and choose embargo accordingly.
- Minimal deterministic reference: majority-class baseline chosen using **training labels only**, evaluated on separate labels. Accuracy is descriptive and is **not** a claim of predictive validity, calibrated probability, profitability or trading performance.

## Limitations and gates
Only synthetic test fixtures are approved for this increment. Data rights, broker provenance, UTC/DST session reconciliation, dataset hash/lineage, missing bar review, label definitions, purge/embargo horizon selection, fees and untouched out-of-sample experiments require separate approval before real-data training. No model library or training pipeline has been installed. No API, deployment or execution changes.

## Validation
Eight synthetic tests in `backend/tests/test_phase_2_3_ml_preparation.py`. Local tests and GitHub Actions are **not yet verified** for this branch.

From the existing activated Windows venv in `QuantFlow-AI\\backend` run:

```powershell
python tools/run_tests.py
```

Review PR and CI evidence before merging. Existing G1/G2 and later release gates remain in force.
