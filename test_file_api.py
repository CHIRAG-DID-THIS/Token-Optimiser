import unittest, tempfile, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from middleware import serialize_file, analyze_file

class TestFileAPI(unittest.TestCase):
    def test_json_path_serialize(self):
        fd, path = tempfile.mkstemp(suffix=".json")
        try:
            os.write(fd, b'{"items":[{"id":1,"name":"Alice"},{"id":2,"name":"Bob"}],"meta":{"source":"gen"}}')
            os.close(fd)
            res = serialize_file(path, model="gpt-4o", priority="accuracy", token_budget=100000)
            self.assertIn(res["format"], {"JSON","JSON-Min","Markdown Table","CSV","Headerless CSV","Pipe-Delimited","TOON"})
        finally:
            os.remove(path)

    def test_csv_path_serialize(self):
        fd, path = tempfile.mkstemp(suffix=".csv")
        try:
            os.write(fd, b'id,name,role\n1,Alice,Admin\n2,Bob,User')
            os.close(fd)
            res = serialize_file(path, model="gpt-4o", priority="accuracy", token_budget=100000)
            self.assertIn(res["format"], {"Markdown Table","CSV","Headerless CSV","Pipe-Delimited"})
        finally:
            os.remove(path)

    def test_xml_path_analyze(self):
        fd, path = tempfile.mkstemp(suffix=".xml")
        try:
            xml = b'<root><user><id>1</id><name>Alice</name></user><settings><theme>dark</theme></settings></root>'
            os.write(fd, xml)
            os.close(fd)
            res = analyze_file(path, model="claude-3.5", priority="accuracy", token_budget=200000)
            best = res["best"]["name"]
            self.assertIn(best, {"XML","JSON","JSON-Min"})
        finally:
            os.remove(path)

if __name__ == "__main__":
    unittest.main()