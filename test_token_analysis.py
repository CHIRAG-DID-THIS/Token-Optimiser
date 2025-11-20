import unittest
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from middleware import analyze
from test_large_datasets import make_tabular, make_hierarchical, make_flat_list

class TestTokenAnalysis(unittest.TestCase):
    def test_analysis_openai_tabular(self):
        data = make_tabular(rows=500, cols=10)
        a = analyze(data, model="gpt-4o", priority="accuracy", token_budget=100000)
        print("model_family:", a["model_family"]) 
        print("char_per_token:", a["char_per_token"]) 
        print("token_budget:", a["token_budget"]) 
        print("best:", a["best"]["name"], "total_tokens:", a["best"]["total_tokens"], "header_tokens:", a["best"]["header_tokens"], "payload_tokens:", a["best"]["payload_tokens"], "score:", round(a["best"]["score"], 4))
        tops = sorted(a["candidates"], key=lambda r: r["score"], reverse=True)[:3]
        for r in tops:
            print("candidate:", r["name"], "score:", round(r["score"],4), "acc:", r["acc"], "cost:", round(r["cost"],4), "pref:", r["model_pref"], "safety:", r["safety"], "tokens:", r["total_tokens"]) 
        self.assertTrue(len(a["candidates"]) >= 3)

    def test_analysis_anthropic_hierarchical(self):
        data = make_hierarchical(depth=4, width=3)
        a = analyze(data, model="claude-3.5", priority="accuracy", token_budget=500000)
        print("model_family:", a["model_family"]) 
        print("best:", a["best"]["name"], "total_tokens:", a["best"]["total_tokens"]) 
        self.assertIn(a["best"]["name"], {"XML","JSON","JSON-Min"})

    def test_analysis_gemini_multilingual(self):
        data = make_tabular(rows=800, cols=10, multilingual=True)
        a = analyze(data, model="gemini-3", priority="cost", token_budget=100000)
        print("model_family:", a["model_family"]) 
        print("char_per_token:", a["char_per_token"]) 
        tops = sorted(a["candidates"], key=lambda r: r["score"], reverse=True)[:5]
        for r in tops:
            print("candidate:", r["name"], "tokens:", r["total_tokens"], "score:", round(r["score"],4)) 
        self.assertTrue(len(a["candidates"]) > 0)

    def test_analysis_grok_flat(self):
        data = make_flat_list(n=2000)
        a = analyze(data, model="grok-2.0", priority="cost", token_budget=80000)
        print("best:", a["best"]["name"], "tokens:", a["best"]["total_tokens"]) 
        self.assertIn(a["best"]["name"], {"Indexed List","JSON-Min","JSON","TOON"})

if __name__ == "__main__":
    unittest.main()