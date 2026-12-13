"""Markers of infrastructure failures in a stock-harness console log: such a run is not a model result."""
INFRA_MARKERS = ("credit balance", "shared spend cap", "insufficient_quota", "credit_balance_exhausted", "HTTP 429",
                 "HTTP 500", "HTTP 502", "HTTP 503", "HTTP 529", "overloaded", "timed out", "request cap")


def infra_failure(log: str) -> str | None:
    """Return the first infrastructure-failure marker found in the log, or None."""
    return next((m for m in INFRA_MARKERS if m in log), None)
