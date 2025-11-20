import unittest
import os, sys, random
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from middleware.api import serialize_for_llm

def make_tabular(rows=2000, cols=12, include_commas=False, include_pipes=False, multilingual=False):
    headers = [f"c{i}" for i in range(cols)]
    data = []
    for r in range(rows):
        row = {}
        for i, h in enumerate(headers):
            base = f"val_{r}_{i}"
            s = base
            if multilingual and i % 3 == 0:
                s += " भारत तेज़ी से विकास कर रहा है"
            if include_commas and i % 4 == 0:
                s += ", extra, part"
            if include_pipes and i % 5 == 0:
                s += " | pipe | test"
            if i % 2 == 0:
                row[h] = s
            else:
                row[h] = r * 100 + i
        data.append(row)
    return data

def make_hierarchical(depth=5, width=3, multilingual=False):
    def build(d):
        if d == 0:
            s = "leaf"
            if multilingual:
                s += " पत्ता"
            return {"value": s, "n": random.randint(0, 1000)}
        node = {}
        for i in range(width):
            node[f"k{i}"] = build(d - 1)
        node["list"] = [build(d - 1) for _ in range(width)]
        return node
    return {"root": build(depth)}

def make_flat_list(n=5000, multilingual=False):
    out = []
    for i in range(n):
        if i % 5 == 0:
            s = f"item_{i}"
            if multilingual:
                s += " नमस्ते"
            out.append(s)
        elif i % 5 == 1:
            out.append(i)
        elif i % 5 == 2:
            out.append(float(i) / 3.0)
        elif i % 5 == 3:
            out.append({"a": i, "b": f"b{i}"})
        else:
            out.append([i, f"x{i}"])
    return out

class TestLargeDatasets(unittest.TestCase):
    def test_large_tabular_accuracy_openai(self):
        data = make_tabular(rows=3000, cols=14, multilingual=False)
        res = serialize_for_llm(data, model="gpt-5", priority="accuracy", token_budget=10_000_000)
        self.assertIn(res["format"], {"Markdown Table","CSV","Headerless CSV","Pipe-Delimited"})
        self.assertTrue(len(res["payload"]) > 0)
        self.assertTrue(len(res["system_header"]) > 0)

    def test_large_tabular_cost_openai(self):
        data = make_tabular(rows=3000, cols=14)
        res = serialize_for_llm(data, model="gpt-5", priority="cost", token_budget=50_000)
        self.assertIn(res["format"], {"Headerless CSV","Pipe-Delimited","JSON-Min","TOON"})

    def test_large_tabular_commas_cost_avoids_csv(self):
        data = make_tabular(rows=2000, cols=12, include_commas=True)
        res = serialize_for_llm(data, model="gpt-4o", priority="cost", token_budget=40_000)
        self.assertIn(res["format"], {"Headerless CSV","Pipe-Delimited","JSON-Min","TOON"})

    def test_large_tabular_pipes_cost_avoids_pipe_delimited(self):
        data = make_tabular(rows=2000, cols=12, include_pipes=True)
        res = serialize_for_llm(data, model="gpt-4o", priority="cost", token_budget=40_000)
        formats = {"CSV","Headerless CSV","Markdown Table","JSON-Min","TOON"}
        self.assertIn(res["format"], formats)

    def test_hierarchical_deep_anthropic_accuracy(self):
        data = make_hierarchical(depth=5, width=3)
        res = serialize_for_llm(data, model="claude-3.5", priority="accuracy", token_budget=2_000_000)
        self.assertIn(res["format"], {"XML","JSON","JSON-Min"})

    def test_hierarchical_cost_small_budget(self):
        data = make_hierarchical(depth=5, width=3)
        res = serialize_for_llm(data, model="llama-3", priority="cost", token_budget=20_000)
        self.assertIn(res["format"], {"JSON-Min","TOON","JSON"})

    def test_gemini_multilingual_large(self):
        data = make_tabular(rows=2000, cols=12, multilingual=True)
        res = serialize_for_llm(data, model="gemini-3", priority="cost", token_budget=60_000)
        self.assertIn(res["format"], {"JSON-Min","Headerless CSV","CSV","Pipe-Delimited"})

    def test_flat_list_large_grok(self):
        data = make_flat_list(n=6000)
        res = serialize_for_llm(data, model="grok-2.0", priority="cost", token_budget=30_000)
        self.assertIn(res["format"], {"Indexed List","JSON-Min","JSON","TOON"})

if __name__ == "__main__":
    unittest.main()