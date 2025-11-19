# File: c:\Users\chira\Desktop\middleware\formatters\compression.py
import json
from typing import Any, Dict
from .base import BaseFormatter
from .utils import _string
from .inspector import DataProfile

class TOONFormatter(BaseFormatter):
    def _kv(self, k: str, v: Any) -> str:
        if isinstance(v, dict):
            return f"{k}:{self._dict(v)}"
        if isinstance(v, list):
            return f"{k}:[{','.join(self._val(x) for x in v)}]"
        return f"{k}:{self._val(v)}"
    def _val(self, v: Any) -> str:
        if isinstance(v,(dict,list)): return json.dumps(v,separators=(',',':'),ensure_ascii=False)
        if isinstance(v,str):
            s = v.replace('"','\\"')
            return f"\"{s}\""
        return str(v)
    def _dict(self, d: Dict[str,Any]) -> str:
        return f"({','.join(self._kv(k,v) for k,v in d.items())})"
    def format(self, data: Any) -> str:
        if isinstance(data, list) and all(isinstance(x, dict) for x in data):
            return "\n".join(self._dict(row) for row in data)
        if isinstance(data, dict):
            return self._dict(data)
        return self._val(data)
    def get_schema_header(self, profile: DataProfile) -> str:
        return "Data is TOON (Token Object Notation). Keys are unquoted inside parentheses; values may be quoted."

class IndexedListFormatter(BaseFormatter):
    def format(self, data: Any) -> str:
        if isinstance(data, list) and all(not isinstance(x, dict) for x in data):
            return "\n".join(f"{i+1}. {_string(v)}" for i,v in enumerate(data))
        if isinstance(data, list) and len(data)>0 and isinstance(data[0], dict):
            lines=[]
            for i,row in enumerate(data):
                parts = [f"{k}={_string(v)}" for k,v in row.items()]
                lines.append(f"{i+1}. " + "; ".join(parts))
            return "\n".join(lines)
        if isinstance(data, dict):
            parts = [f"{k}={_string(v)}" for k,v in data.items()]
            return "1. " + "; ".join(parts)
        return "1. " + _string(data)
    def get_schema_header(self, profile: DataProfile) -> str:
        return "Data is an indexed list for compact summarization. Each line is numbered."