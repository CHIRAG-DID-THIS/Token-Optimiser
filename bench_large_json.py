import os, sys, random
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from middleware.registry import build_registry
from middleware.inspector import Inspector
from middleware.tokenizer import TokenEstimator
from middleware.api import analyze_for_llm

def make_large_json(depth=6, width=4, list_width=3, multilingual=True):
    def build(d):
        if d == 0:
            s = "leaf_" + str(random.randint(0, 9999))
            if multilingual:
                s += " भारत एआई तेज विकास"
            return {"value": s, "n": random.randint(0, 100000)}
        node = {}
        for i in range(width):
            node[f"k{i}"] = build(d - 1)
        node["list"] = [build(d - 1) for _ in range(list_width)]
        return node
    return {"root": build(depth)}

def summarize_payload(label, text, limit=160):
    s = text.replace("\n", " ")
    return f"{label} len={len(text)} sample= " + s[:limit]

def main():
    models = ["gpt-4o","gpt-5","claude-3.5","gemini-3","grok-2.0","llama-3"]
    token_budget = 200000
    data = make_large_json()
    reg = build_registry()
    profile = Inspector.profile(data)
    print("PROFILE shape=", profile.shape, "depth=", profile.depth, "width=", profile.width)
    print("CONVERSIONS")
    est = TokenEstimator()
    for name in reg.list():
        f = reg.get(name)
        try:
            payload = f.format(data)
            header = f.get_schema_header(profile)
        except Exception as e:
            print("format=", name)
            print("error=", type(e).__name__, str(e)[:200])
            continue
        print("format=", name)
        print(summarize_payload("payload", payload))
        print(summarize_payload("header", header))
        for m in models:
            ht = est.estimate(m, header)
            pt = est.estimate(m, payload)
            print("model=", m, "header_tokens=", ht, "payload_tokens=", pt, "total=", ht+pt)
    print("ANALYSIS")
    for m in models:
        for priority in ("accuracy","cost"):
            a = analyze_for_llm(data, m, priority, token_budget)
            best = a["best"]
            print("model=", m, "family=", a["model_family"], "priority=", priority, "char_per_token=", a["char_per_token"]) 
            print("best=", best.get("name"), "total_tokens=", best.get("total_tokens"), "header_tokens=", best.get("header_tokens"), "payload_tokens=", best.get("payload_tokens"), "score=", round(best.get("score",0.0),4))
            tops = sorted(a["candidates"], key=lambda r: r["score"], reverse=True)[:5]
            for r in tops:
                print("candidate=", r["name"], "score=", round(r["score"],4), "acc=", r["acc"], "cost=", round(r["cost"],4), "pref=", r["model_pref"], "safety=", r["safety"], "tokens=", r["total_tokens"]) 

if __name__ == "__main__":
    main()