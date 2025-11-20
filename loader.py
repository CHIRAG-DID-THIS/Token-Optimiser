import os, json, csv
from typing import Any, List, Dict
import xml.etree.ElementTree as ET

def _xml_to_obj(elem):
    children = list(elem)
    if not children:
        return elem.text if elem.text is not None else ""
    obj: Dict[str, Any] = {}
    counts: Dict[str, int] = {}
    for child in children:
        key = child.tag
        counts[key] = counts.get(key, 0) + 1
    for child in children:
        key = child.tag
        val = _xml_to_obj(child)
        if counts[key] > 1:
            obj.setdefault(key, []).append(val)
        else:
            obj[key] = val
    return obj

def load_data_from_path(path: str, csv_has_header: bool = True, delimiter: str = ",") -> Any:
    ext = os.path.splitext(path)[1].lower()
    if ext in (".json", ".jsonl"):
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
            try:
                return json.loads(text)
            except Exception:
                lines = [json.loads(line) for line in text.splitlines() if line.strip()]
                return lines
    if ext in (".csv", ".tsv"):
        delim = "\t" if ext == ".tsv" else delimiter
        with open(path, "r", encoding="utf-8") as f:
            if csv_has_header:
                reader = csv.DictReader(f, delimiter=delim)
                return [row for row in reader]
            else:
                reader = csv.reader(f, delimiter=delim)
                rows = list(reader)
                if not rows:
                    return []
                cols = [f"c{i}" for i in range(len(rows[0]))]
                out = []
                for r in rows:
                    out.append({cols[i]: r[i] if i < len(r) else "" for i in range(len(cols))})
                return out
    if ext in (".xml",):
        tree = ET.parse(path)
        root = tree.getroot()
        return {root.tag: _xml_to_obj(root)}
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
        t = text.strip()
        if t.startswith("{") or t.startswith("["):
            try:
                return json.loads(text)
            except Exception:
                pass
        lines = [line.rstrip("\n") for line in text.splitlines()]
        return lines