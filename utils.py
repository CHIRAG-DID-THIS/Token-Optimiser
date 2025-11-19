# File: c:\Users\chira\Desktop\middleware\formatters\utils.py
import json
from typing import Any

def _string(v: Any) -> str:
    if isinstance(v,(dict,list)): return json.dumps(v,separators=(',',':'),ensure_ascii=False)
    return str(v)