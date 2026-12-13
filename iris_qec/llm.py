"""LLM clients with a hard spend guard. Nothing here calls a model unless an AnthropicClient is
constructed with allow_live=True AND the environment variable IRIS_QEC_ALLOW_LIVE=1 is set."""
from __future__ import annotations

import os
import threading
import time
from dataclasses import dataclass
from typing import Callable, Protocol

from .config import Budget, Pricing


class BudgetExceeded(RuntimeError):
    pass


@dataclass
class LLMResponse:
    text: str
    input_tokens: int | None
    output_tokens: int | None
    model: str | None
    stop_reason: str | None
    latency_s: float


class LLMClient(Protocol):
    def complete(self, system: str, prompt: str, *, purpose: str) -> LLMResponse: ...


class SpendGuard:
    """Refuses a call if the worst case (estimated input + max output tokens) could exceed the cap."""

    def __init__(self, budget: Budget, pricing: Pricing | None):
        self.budget, self.pricing = budget, pricing
        self.calls = 0
        self.input_tokens = 0
        self.output_tokens = 0

    def cost(self, inp: int, out: int) -> float:
        if self.pricing is None:
            return 0.0
        return (inp * self.pricing.input_usd_per_mtok + out * self.pricing.output_usd_per_mtok) / 1e6

    @property
    def spent_usd(self) -> float:
        return self.cost(self.input_tokens, self.output_tokens)

    def check(self, prompt_chars: int) -> None:
        if self.calls >= self.budget.max_model_calls:
            raise BudgetExceeded(f"model-call cap {self.budget.max_model_calls} reached")
        est_in = prompt_chars // 3 + 1  # conservative chars->tokens estimate
        worst = self.spent_usd + self.cost(est_in, self.budget.max_output_tokens_per_call)
        if self.pricing is not None and worst > self.budget.max_cost_usd:
            raise BudgetExceeded(f"worst-case spend ${worst:.4f} would exceed cap ${self.budget.max_cost_usd:.2f}")

    def record(self, r: LLMResponse) -> None:
        self.calls += 1
        self.input_tokens += r.input_tokens or 0
        self.output_tokens += r.output_tokens or 0


class NoLLM:
    """Default: the pipeline runs its heuristic planner and classical tools only."""

    def complete(self, system: str, prompt: str, *, purpose: str) -> LLMResponse:
        raise BudgetExceeded("no LLM configured")


class MockLLM:
    """Scripted responses for offline tests. `script` maps purpose -> callable(prompt) -> text."""

    def __init__(self, script: dict[str, Callable[[str], str]], guard: SpendGuard, ledger: Callable[[dict], None] | None = None):
        self.script, self.guard, self.ledger = script, guard, ledger

    def complete(self, system: str, prompt: str, *, purpose: str) -> LLMResponse:
        self.guard.check(len(system) + len(prompt))
        r = LLMResponse(self.script[purpose](prompt), 0, 0, "mock", "end_turn", 0.0)
        self.guard.record(r)
        if self.ledger:
            self.ledger({"purpose": purpose, "model": "mock", "input_tokens": 0, "output_tokens": 0, "mock": True})
        return r


class AnthropicClient:
    """Live client on the official Anthropic SDK. Thinking stays adaptive (the model default); `effort` sets its depth.
    No server-side refusal fallback: a declined request yields no candidate rather than another model's output."""

    def __init__(self, model: str, guard: SpendGuard, ledger: Callable[[dict], None], *, allow_live: bool,
                 timeout_s: int = 300, effort: str = "medium"):
        if not (allow_live and os.environ.get("IRIS_QEC_ALLOW_LIVE") == "1"):
            raise PermissionError("live model calls need allow_live=True and IRIS_QEC_ALLOW_LIVE=1")
        if not os.environ.get("ANTHROPIC_API_KEY"):
            raise PermissionError("ANTHROPIC_API_KEY is not set")
        import anthropic
        self.anthropic = anthropic
        self.client = anthropic.Anthropic(timeout=timeout_s, max_retries=2)
        self.model, self.guard, self.ledger, self.effort = model, guard, ledger, effort

    CALL_DEADLINE_S = 600     # longest call seen in the final runs took 324 s; a stalled stream is cut here
    TRANSPORT_TRIES = 2

    def _call(self, kw):
        if kw["max_tokens"] <= 16000:
            msg = self.client.messages.create(**kw)
            return msg, getattr(msg, "_request_id", None)
        with self.client.messages.stream(**kw) as stream:      # long outputs stream to avoid HTTP timeouts
            cut = threading.Timer(self.CALL_DEADLINE_S, stream.close)   # closing the stream aborts a stalled read
            cut.daemon = True
            cut.start()
            try:
                return stream.get_final_message(), getattr(stream, "request_id", None)
            finally:
                cut.cancel()

    def complete(self, system: str, prompt: str, *, purpose: str) -> LLMResponse:
        self.guard.check(len(system) + len(prompt))
        t0 = time.time()
        kw = dict(model=self.model, max_tokens=self.guard.budget.max_output_tokens_per_call, system=system,
                  output_config={"effort": self.effort}, messages=[{"role": "user", "content": prompt}])
        for attempt in range(1, self.TRANSPORT_TRIES + 1):
            try:
                msg, request_id = self._call(kw)
                break
            except self.anthropic.APIStatusError as e:
                self.ledger({"purpose": purpose, "model": self.model, "event": "http_error", "status": e.status_code})
                raise
            except Exception as e:  # dropped or stalled connection: retry once, then no candidate
                self.ledger({"purpose": purpose, "model": self.model, "event": "transport_error", "attempt": attempt,
                             "error": type(e).__name__})
                if attempt == self.TRANSPORT_TRIES:
                    return LLMResponse("", 0, 0, self.model, "transport_error", time.time() - t0)
        text = "" if msg.stop_reason == "refusal" else "".join(b.text for b in msg.content if b.type == "text")
        r = LLMResponse(text, msg.usage.input_tokens, msg.usage.output_tokens, msg.model, msg.stop_reason, time.time() - t0)
        self.guard.record(r)
        self.ledger({"purpose": purpose, "model": self.model, "returned_model": r.model, "request_id": request_id,
                     "input_tokens": r.input_tokens, "output_tokens": r.output_tokens, "stop_reason": r.stop_reason,
                     "effort": self.effort, "latency_s": round(r.latency_s, 3),
                     "cost_usd": round(self.guard.cost(r.input_tokens or 0, r.output_tokens or 0), 6), "mock": False})
        return r
