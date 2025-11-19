# File: c:\Users\chira\Desktop\middleware\registry.py
from typing import Dict, List
from .base import BaseFormatter, FormatMetadata
from .tabular import CSVFormatter, HeaderlessCSVFormatter, PipeDelimitedFormatter, MarkdownTableFormatter
from .hierarchical import JSONFormatter, JSONMinFormatter, XMLFormatter
from .compression import TOONFormatter, IndexedListFormatter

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