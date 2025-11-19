# File: c:\Users\chira\Desktop\middleware\formatters\hierarchical.py
import json
from typing import Any
from .base import BaseFormatter
from .inspector import DataProfile

class JSONMinFormatter(BaseFormatter):
    def format(self, data: Any) -> str:
        return json.dumps(data,separators=(',',':'),ensure_ascii=False)
    def get_schema_header(self, profile: DataProfile) -> str:
        return "Data is JSON-Minified. Keys and structure are preserved without extra whitespace."

class JSONFormatter(BaseFormatter):
    def format(self, data: Any) -> str:
        return json.dumps(data,ensure_ascii=False)
    def get_schema_header(self, profile: DataProfile) -> str:
        return "Data is JSON. Use exact keys for parsing and extraction."

class XMLFormatter(BaseFormatter):
    def _to_xml(self, tag: str, obj: Any) -> str:
        if isinstance(obj, dict):
            inner = "".join(self._to_xml(k, v) for k,v in obj.items())
            return f"<{tag}>{inner}</{tag}>"
        if isinstance(obj, list):
            inner = "".join(self._to_xml("item", v) for v in obj)
            return f"<{tag}>{inner}</{tag}>"
        return f"<{tag}>{str(obj)}</{tag}>"
    def format(self, data: Any) -> str:
        root = "root"
        if isinstance(data, list) and len(data)>0 and isinstance(data[0], dict): root = "rows"
        return self._to_xml(root, data)
    def get_schema_header(self, profile: DataProfile) -> str:
        return "Data is XML. Tags indicate fields and hierarchy. Follow tag nesting to interpret structure."