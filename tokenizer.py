# File: c:\Users\chira\Desktop\middleware\tokenizer.py
import math, re
from typing import Dict

class TokenEstimator:
    def __init__(self, char_per_token: Dict[str,float] = None):
        self.cpt = char_per_token or {"openai":4.0,"anthropic":3.4,"gemini":3.0,"llama":4.0,"grok":3.8,"any":4.0}
    def _family(self, model: str) -> str:
        m = (model or "").lower()
        s = re.sub(r"[\s_\-]", "", m)
        if any(k in s for k in ("gpt","openai","oai")): return "openai"
        if any(k in s for k in ("claude","anthropic")): return "anthropic"
        if any(k in s for k in ("gemini","google","gemin","gemikni")): return "gemini"
        if any(k in s for k in ("grok","xai")): return "grok"
        if any(k in s for k in ("llama","meta")): return "llama"
        return "any"
    def estimate(self, model: str, text: str) -> int:
        fam = self._family(model)
        cpt = self.cpt.get(fam, self.cpt["any"])
        return max(1, int(math.ceil(len(text)/cpt)))