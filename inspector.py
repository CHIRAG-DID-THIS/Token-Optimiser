# File: c:\Users\chira\Desktop\middleware\inspector.py
from dataclasses import dataclass
from typing import Any, List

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