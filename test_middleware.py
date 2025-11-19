# File: c:\Users\chira\Desktop\middleware\tests\test_middleware.py
import unittest
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from middleware.api import serialize_for_llm

class TestMiddleware(unittest.TestCase):
    def test_tabular_accuracy_gpt4o(self):
        data = [{"id":1,"name":"Alice","role":"Admin"},{"id":2,"name":"Bob","role":"User"}]
        res = serialize_for_llm(data, model="gpt-4o", priority="accuracy", token_budget=100000)
        self.assertIn(res["format"], {"Markdown Table","CSV","Headerless CSV","Pipe-Delimited"})
        self.assertTrue(isinstance(res["payload"], str))
        self.assertTrue(isinstance(res["system_header"], str))

    def test_hierarchical_accuracy_claude(self):
        data = {"user":{"id":1,"name":"Alice","roles":["Admin","Editor"]},"settings":{"theme":"dark","nested":{"level":3}}}
        res = serialize_for_llm(data, model="claude-3.5", priority="accuracy", token_budget=100000)
        self.assertIn(res["format"], {"XML","JSON","JSON-Min"})
        self.assertTrue(isinstance(res["payload"], str))

    def test_cost_small_budget(self):
        data = {"items":[{"a":1,"b":2},{"a":3,"b":4},{"a":5,"b":6}],"meta":{"v":1}}
        res = serialize_for_llm(data, model="llama-3", priority="cost", token_budget=200)
        self.assertIn(res["format"], {"JSON-Min","TOON","JSON"})
        self.assertTrue(res["estimated_tokens"] >= 1)

    def test_registry_names(self):
        from middleware.registry import build_registry
        reg = build_registry()
        names = set(reg.list())
        self.assertTrue({"CSV","Headerless CSV","Pipe-Delimited","Markdown Table","JSON","JSON-Min","XML","TOON","Indexed List"}.issubset(names))

    def test_formatter_csv_basic(self):
        from middleware.registry import build_registry
        reg = build_registry()
        f = reg.get("CSV")
        data = [{"id":1,"name":"Alice","role":"Admin"},{"id":2,"name":"Bob","role":"User"}]
        out = f.format(data)
        self.assertTrue(out.splitlines()[0].startswith("id"))
        self.assertIn("Alice", out)

    def test_formatter_markdown_basic(self):
        from middleware.registry import build_registry
        reg = build_registry()
        f = reg.get("Markdown Table")
        data = [{"id":1,"name":"Alice","role":"Admin"}]
        out = f.format(data)
        self.assertTrue(out.splitlines()[0].startswith("| "))
        self.assertIn("Alice", out)

    def test_formatter_toon_basic(self):
        from middleware.registry import build_registry
        reg = build_registry()
        f = reg.get("TOON")
        data = {"id":1,"name":"Alice"}
        out = f.format(data)
        self.assertTrue(out.startswith("("))
        self.assertIn("name:\"Alice\"", out)

    def test_formatter_indexed_list_basic(self):
        from middleware.registry import build_registry
        reg = build_registry()
        f = reg.get("Indexed List")
        data = ["a","b","c"]
        out = f.format(data)
        self.assertTrue(out.splitlines()[0].startswith("1. "))

    def test_flat_list_selection(self):
        data = ["a","b","c","d"]
        res = serialize_for_llm(data, model="gpt-4o", priority="accuracy", token_budget=100000)
        self.assertIn(res["format"], {"Indexed List","JSON","TOON"})

    def test_headerless_csv_schema(self):
        data = [{"id":1,"name":"Alice"},{"id":2,"name":"Bob"}]
        res = serialize_for_llm(data, model="llama-3", priority="cost", token_budget=100000)
        self.assertIn(res["format"], {"Headerless CSV","Pipe-Delimited","CSV","Markdown Table"})
        self.assertIn("id", res["system_header"]) 
        self.assertIn("name", res["system_header"]) 

    def test_family_mapping_gemini_versions(self):
        data = {"msg":"hello"}
        res1 = serialize_for_llm(data, model="gemini-3", priority="accuracy", token_budget=100000)
        res2 = serialize_for_llm(data, model="gemikni 2.5", priority="accuracy", token_budget=100000)
        self.assertTrue(isinstance(res1["payload"], str))
        self.assertTrue(isinstance(res2["payload"], str))

    def test_family_mapping_gemini_versions(self):
        data = {"msg":"hello"}
        res1 = serialize_for_llm(data, model="gemini-3", priority="accuracy", token_budget=100000)
        res2 = serialize_for_llm(data, model="gemikni 2.5", priority="accuracy", token_budget=100000)
        self.assertTrue(isinstance(res1["payload"], str))
        self.assertTrue(isinstance(res2["payload"], str))

if __name__ == "__main__":
    unittest.main()