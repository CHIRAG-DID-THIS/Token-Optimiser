# File: c:\Users\chira\Desktop\middleware\arbiter.py
import re
from typing import Any, Tuple, List, Dict, Any as AnyType
from .registry import Registry
from .tokenizer import TokenEstimator
from .inspector import Inspector

FAMILY_PREFS = {
    "openai":{"Markdown Table":0.25,"Headerless CSV":0.1,"CSV":0.05,"JSON-Min":0.05,"Pipe-Delimited":0.1},
    "anthropic":{"XML":0.3,"JSON-Min":0.1,"Headerless CSV":0.05,"CSV":0.05},
    "gemini":{"JSON-Min":0.2,"Headerless CSV":0.1,"CSV":0.05,"Pipe-Delimited":0.05},
    "llama":{"JSON-Min":0.2,"Headerless CSV":0.1,"CSV":0.05,"Pipe-Delimited":0.1},
    "grok":{"JSON-Min":0.2,"Pipe-Delimited":0.15,"CSV":0.05,"Headerless CSV":0.05,"Markdown Table":0.1},
}

def _family(model: str) -> str:
    m = (model or "").lower()
    s = re.sub(r"[\s_\-]", "", m)
    if any(k in s for k in ("gpt","openai","oai")): return "openai"
    if any(k in s for k in ("claude","anthropic")): return "anthropic"
    if any(k in s for k in ("gemini","google","gemin","gemikni")): return "gemini"
    if any(k in s for k in ("grok","xai")): return "grok"
    if any(k in s for k in ("llama","meta")): return "llama"
    return "any"

class Arbiter:
    def __init__(self, registry: Registry, tokenizer: TokenEstimator):
        self.registry = registry
        self.tokenizer = tokenizer
    def choose(self, data: Any, model: str, priority: str, token_budget: int) -> Tuple[object,int,int]:
        profile = Inspector.profile(data)
        family = _family(model)
        candidates = self.registry.candidates(profile.shape)
        if profile.shape=="hierarchical":
            candidates += [self.registry.get("JSON-Min"), self.registry.get("JSON")]
        scores = []
        for f in candidates:
            payload = f.format(data)
            header = f.get_schema_header(profile)
            header_tokens = self.tokenizer.estimate(model, header)
            payload_tokens = self.tokenizer.estimate(model, payload)
            total_tokens = header_tokens + payload_tokens
            over = max(0, total_tokens - token_budget)
            budget_penalty = -3.0 * (over>0) - (over/float(token_budget)) if over>0 else 0.0
            model_pref = f.metadata.llm_pref.get(family, FAMILY_PREFS.get(family,{}).get(f.metadata.name,0.0))
            safety = 0.0
            if f.metadata.name in ("CSV","Headerless CSV") and profile.contains_commas: safety -= 0.2
            if f.metadata.name=="Pipe-Delimited" and profile.contains_pipes: safety -= 0.2
            acc = 0.0
            if profile.shape=="hierarchical" and f.metadata.supports_nesting: acc += 0.3
            if profile.shape=="tabular" and f.metadata.family=="tabular": acc += 0.2
            cost = - (total_tokens / max(1, token_budget))
            w_acc, w_cost, w_pref, w_safe = (0.5,0.2,0.2,0.1) if priority=="accuracy" else ((0.2,0.5,0.2,0.1) if priority=="cost" else (0.3,0.3,0.3,0.1))
            score = w_acc*acc + w_cost*cost + w_pref*model_pref + w_safe*safety + budget_penalty
            scores.append((score, f, header_tokens, payload_tokens))
        best = max(scores, key=lambda x: x[0])[1:]
        return best

    def analyze(self, data: Any, model: str, priority: str, token_budget: int) -> Dict[str, AnyType]:
        profile = Inspector.profile(data)
        family = _family(model)
        candidates = self.registry.candidates(profile.shape)
        if profile.shape == "hierarchical":
            candidates += [self.registry.get("JSON-Min"), self.registry.get("JSON")]
        rows: List[Dict[str, AnyType]] = []
        w_acc, w_cost, w_pref, w_safe = (0.5,0.2,0.2,0.1) if priority=="accuracy" else ((0.2,0.5,0.2,0.1) if priority=="cost" else (0.3,0.3,0.3,0.1))
        for f in candidates:
            payload = f.format(data)
            header = f.get_schema_header(profile)
            header_tokens = self.tokenizer.estimate(model, header)
            payload_tokens = self.tokenizer.estimate(model, payload)
            total_tokens = header_tokens + payload_tokens
            over = max(0, total_tokens - token_budget)
            budget_penalty = (-3.0 if over>0 else 0.0) - (over/float(token_budget)) if over>0 else 0.0
            model_pref = f.metadata.llm_pref.get(family, FAMILY_PREFS.get(family,{}).get(f.metadata.name,0.0))
            safety = 0.0
            if f.metadata.name in ("CSV","Headerless CSV") and profile.contains_commas: safety -= 0.2
            if f.metadata.name=="Pipe-Delimited" and profile.contains_pipes: safety -= 0.2
            acc = 0.0
            if profile.shape=="hierarchical" and f.metadata.supports_nesting: acc += 0.3
            if profile.shape=="tabular" and f.metadata.family=="tabular": acc += 0.2
            cost = - (total_tokens / max(1, token_budget))
            score = w_acc*acc + w_cost*cost + w_pref*model_pref + w_safe*safety + budget_penalty
            rows.append({
                "name": f.metadata.name,
                "family": f.metadata.family,
                "supports_nesting": f.metadata.supports_nesting,
                "ideal_shape": f.metadata.ideal_shape,
                "header_tokens": header_tokens,
                "payload_tokens": payload_tokens,
                "total_tokens": total_tokens,
                "over_budget": over,
                "budget_penalty": budget_penalty,
                "model_pref": model_pref,
                "safety": safety,
                "acc": acc,
                "cost": cost,
                "score": score,
            })
        best = max(rows, key=lambda r: r["score"]) if rows else {}
        cpt = self.tokenizer.cpt.get(family, self.tokenizer.cpt["any"]) if hasattr(self.tokenizer, "cpt") else None
        return {
            "profile": profile,
            "model_family": family,
            "priority": priority,
            "token_budget": token_budget,
            "char_per_token": cpt,
            "candidates": rows,
            "best": best,
        }