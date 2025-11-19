# python c:\Users\chira\Desktop\middleware\context_aware_serialization.py
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple
import json, math, io, csv, re

@dataclass
class DataProfile:
    shape: str
    rows: int
    columns: int
    column_names: List[str]
    depth: int
    width: int
    nested_ratio: float
    avg_text_len: float
    contains_commas: bool
    contains_pipes: bool
    contains_quotes: bool
    numeric_ratio: float
    sample_values: List[Any]

class Inspector:
    @staticmethod
    def profile(data: Any, sample_size: int = 50) -> DataProfile:
        def is_tabular(d):
            if not isinstance(d, list) or len(d) == 0: return False
            if not all(isinstance(x, dict) for x in d): return False
            keys = list(d[0].keys())
            return all(list(x.keys()) == keys for x in d if isinstance(x, dict))
        def compute_depth(x, max_depth=0):
            if isinstance(x, dict):
                return max([compute_depth(v, max_depth+1) for v in x.values()] + [max_depth+1])
            if isinstance(x, list):
                return max([compute_depth(v, max_depth+1) for v in x] + [max_depth+1])
            return max_depth
        def flatten_vals(d, limit):
            vals = []
            def collect(x):
                if len(vals) >= limit: return
                if isinstance(x, dict):
                    for v in x.values(): collect(v)
                elif isinstance(x, list):
                    for v in x: collect(v)
                else:
                    vals.append(x)
            collect(d)
            return vals
        if is_tabular(data):
            rows = len(data)
            cols = len(data[0].keys())
            cols_names = list(data[0].keys())
            vals_sample = []
            for i, row in enumerate(data[:sample_size]):
                for v in row.values():
                    vals_sample.append(v)
                    if len(vals_sample) >= sample_size: break
                if len(vals_sample) >= sample_size: break
            text_vals = [str(v) for v in vals_sample]
            avg_text_len = sum(len(t) for t in text_vals)/max(1,len(text_vals))
            depth = max(compute_depth(row) for row in data[:min(rows, sample_size)])
            width = cols
            nested_count = sum(1 for v in vals_sample if isinstance(v,(dict,list)))
            nested_ratio = nested_count/max(1,len(vals_sample))
            contains_commas = any(',' in str(v) for v in vals_sample)
            contains_pipes = any('|' in str(v) for v in vals_sample)
            contains_quotes = any('"' in str(v) or "'" in str(v) for v in vals_sample)
            num_count = sum(1 for v in vals_sample if isinstance(v,(int,float)))
            numeric_ratio = num_count/max(1,len(vals_sample))
            return DataProfile("tabular", rows, cols, cols_names, depth, width, nested_ratio, avg_text_len, contains_commas, contains_pipes, contains_quotes, numeric_ratio, vals_sample)
        if isinstance(data, list) and all(not isinstance(x, dict) for x in data):
            vals_sample = [x for x in data[:sample_size]]
            text_vals = [str(v) for v in vals_sample]
            avg_text_len = sum(len(t) for t in text_vals)/max(1,len(text_vals))
            depth = compute_depth(data)
            width = 1
            contains_commas = any(',' in str(v) for v in vals_sample)
            contains_pipes = any('|' in str(v) for v in vals_sample)
            contains_quotes = any('"' in str(v) or "'" in str(v) for v in vals_sample)
            num_count = sum(1 for v in vals_sample if isinstance(v,(int,float)))
            numeric_ratio = num_count/max(1,len(vals_sample))
            return DataProfile("flat_list", len(data), 1, [], depth, width, 0.0, avg_text_len, contains_commas, contains_pipes, contains_quotes, numeric_ratio, vals_sample)
        vals_sample = flatten_vals(data, sample_size)
        text_vals = [str(v) for v in vals_sample]
        avg_text_len = sum(len(t) for t in text_vals)/max(1,len(text_vals))
        depth = compute_depth(data)
        width = 0
        contains_commas = any(',' in str(v) for v in vals_sample)
        contains_pipes = any('|' in str(v) for v in vals_sample)
        contains_quotes = any('"' in str(v) or "'" in str(v) for v in vals_sample)
        num_count = sum(1 for v in vals_sample if isinstance(v,(int,float)))
        numeric_ratio = num_count/max(1,len(vals_sample))
        return DataProfile("hierarchical", 1, 0, [], depth, width, 1.0, avg_text_len, contains_commas, contains_pipes, contains_quotes, numeric_ratio, vals_sample)

@dataclass
class FormatMetadata:
    name: str
    family: str
    supports_nesting: bool
    ideal_shape: str
    base_cost_factor: float
    llm_pref: Dict[str,float]

class BaseFormatter(ABC):
    def __init__(self, metadata: FormatMetadata):
        self.metadata = metadata
    @abstractmethod
    def format(self, data: Any) -> str:
        ...
    @abstractmethod
    def get_schema_header(self, profile: DataProfile) -> str:
        ...

class TokenEstimator:
    def __init__(self, char_per_token: Dict[str,float] = None):
        self.cpt = char_per_token or {"gpt-4o":4.0,"claude-3.5":3.5,"llama-3":4.0,"any":4.0}
    def estimate(self, model: str, text: str) -> int:
        cpt = self.cpt.get(model, self.cpt["any"])
        return max(1, int(math.ceil(len(text)/cpt)))

def _string(v: Any) -> str:
    if isinstance(v,(dict,list)): return json.dumps(v,separators=(',',':'),ensure_ascii=False)
    return str(v)

class CSVFormatter(BaseFormatter):
    def format(self, data: Any) -> str:
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=list(data[0].keys()))
        writer.writeheader()
        for row in data:
            writer.writerow({k:_string(v) for k,v in row.items()})
        return buf.getvalue().rstrip("\n")
    def get_schema_header(self, profile: DataProfile) -> str:
        return f"You are analyzing data in CSV format with headers. Columns: {profile.column_names}."

class HeaderlessCSVFormatter(BaseFormatter):
    def format(self, data: Any) -> str:
        buf = io.StringIO()
        writer = csv.writer(buf)
        for row in data:
            writer.writerow([_string(v) for v in row.values()])
        return buf.getvalue().rstrip("\n")
    def get_schema_header(self, profile: DataProfile) -> str:
        return f"You are analyzing data in Headerless CSV format. The columns are: {profile.column_names}."

class PipeDelimitedFormatter(BaseFormatter):
    def format(self, data: Any) -> str:
        lines = []
        for row in data:
            vals = [str(_string(v)).replace("|","\\|") for v in row.values()]
            lines.append("|".join(vals))
        return "\n".join(lines)
    def get_schema_header(self, profile: DataProfile) -> str:
        return f"You are analyzing data in Pipe-delimited format. The delimiter is '|'. The columns are: {profile.column_names}."

class MarkdownTableFormatter(BaseFormatter):
    def format(self, data: Any) -> str:
        headers = list(data[0].keys())
        hrow = "| " + " | ".join(headers) + " |"
        drow = "|-" + "-|-".join("-"*len(h) for h in headers) + "-|"
        rows = []
        for row in data:
            vals = [str(_string(v)).replace("|","\\|") for v in row.values()]
            rows.append("| " + " | ".join(vals) + " |")
        return "\n".join([hrow,drow]+rows)
    def get_schema_header(self, profile: DataProfile) -> str:
        return "You are analyzing tabular data in Markdown table format. Use column alignment to reason over rows."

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

class Registry:
    def __init__(self):
        self._formats: Dict[str, BaseFormatter] = {}
    def register(self, formatter: BaseFormatter):
        self._formats[formatter.metadata.name] = formatter
    def get(self, name: str) -> BaseFormatter:
        return self._formats[name]
    def list(self) -> List[str]:
        return list(self._formats.keys())
    def candidates(self, shape: str) -> List[BaseFormatter]:
        return [f for f in self._formats.values() if f.metadata.ideal_shape in (shape,"any")]

MODEL_PREFS = {
    "gpt-4o":{"Markdown Table":0.25,"Headerless CSV":0.1,"CSV":0.05,"JSON-Min":0.05,"Pipe-Delimited":0.1},
    "claude-3.5":{"XML":0.3,"JSON-Min":0.1,"Headerless CSV":0.05,"CSV":0.05},
    "llama-3":{"JSON-Min":0.2,"Headerless CSV":0.1,"CSV":0.05,"Pipe-Delimited":0.1},
}

def build_registry() -> Registry:
    reg = Registry()
    reg.register(CSVFormatter(FormatMetadata("CSV","tabular",False,"tabular",1.0,{"any":0.0})))
    reg.register(HeaderlessCSVFormatter(FormatMetadata("Headerless CSV","tabular",False,"tabular",0.8,{"any":0.1})))
    reg.register(PipeDelimitedFormatter(FormatMetadata("Pipe-Delimited","tabular",False,"tabular",0.85,{"any":0.1})))
    reg.register(MarkdownTableFormatter(FormatMetadata("Markdown Table","tabular",False,"tabular",1.2,{"gpt-4o":0.25})))
    reg.register(JSONFormatter(FormatMetadata("JSON","hierarchical",True,"any",1.1,{"any":0.2})))
    reg.register(JSONMinFormatter(FormatMetadata("JSON-Min","hierarchical",True,"hierarchical",0.9,{"any":0.1})))
    reg.register(XMLFormatter(FormatMetadata("XML","hierarchical",True,"hierarchical",1.3,{"claude-3.5":0.3})))
    reg.register(TOONFormatter(FormatMetadata("TOON","compression",True,"any",0.75,{"any":0.1})))
    reg.register(IndexedListFormatter(FormatMetadata("Indexed List","compression",False,"flat_list",0.7,{"any":0.05})))
    return reg

class Arbiter:
    def __init__(self, registry: Registry, tokenizer: TokenEstimator):
        self.registry = registry
        self.tokenizer = tokenizer
    def choose(self, data: Any, model: str, priority: str, token_budget: int) -> Tuple[BaseFormatter,int,int]:
        profile = Inspector.profile(data)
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
            model_pref = f.metadata.llm_pref.get(model, MODEL_PREFS.get(model,{}).get(f.metadata.name,0.0))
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

def serialize_for_llm(data: Any, model: str, priority: str, token_budget: int) -> Dict[str,Any]:
    reg = build_registry()
    tok = TokenEstimator()
    arb = Arbiter(reg, tok)
    formatter, header_tokens, payload_tokens = arb.choose(data, model, priority, token_budget)
    profile = Inspector.profile(data)
    header = formatter.get_schema_header(profile)
    payload = formatter.format(data)
    total_tokens = header_tokens + payload_tokens
    return {"format": formatter.metadata.name, "system_header": header, "payload": payload, "estimated_tokens": total_tokens, "profile": profile}