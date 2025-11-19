# File: c:\Users\chira\Desktop\middleware\api.py
from typing import Any, Dict
from .registry import build_registry
from .tokenizer import TokenEstimator
from .arbiter import Arbiter
from .inspector import Inspector

def serialize_for_llm(data: Any, model: str, priority: str, token_budget: int) -> Dict[str,Any]:
    reg = build_registry()
    tok = TokenEstimator()
    arb = Arbiter(reg, tok)
    formatter, header_tokens, payload_tokens = arb.choose(data, model, priority, token_budget)
    profile = Inspector.profile(data)
    header = formatter.get_schema_header(profile)
    payload = formatter.format(data)
    total_tokens = header_tokens + payload_tokens
    return {"format": formatter.metadata.name, "system_header": header, "payload": payload, "estimated_tokens": total_tokens, "profile": profile}