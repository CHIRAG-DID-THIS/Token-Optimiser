# File: c:\Users\chira\Desktop\middleware\formatters\base.py
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict
from .inspector import DataProfile

@dataclass
class FormatMetadata:
    name: str
    family: str
    supports_nesting: bool
    ideal_shape: str
    base_cost_factor: float
    llm_pref: Dict[str, float]

class BaseFormatter(ABC):
    def __init__(self, metadata: FormatMetadata):
        self.metadata = metadata
    @abstractmethod
    def format(self, data: Any) -> str:
        ...
    @abstractmethod
    def get_schema_header(self, profile: DataProfile) -> str:
        ...