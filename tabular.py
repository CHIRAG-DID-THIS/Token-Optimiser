# File: c:\Users\chira\Desktop\middleware\formatters\tabular.py
import io, csv
from typing import Any
from .base import BaseFormatter
from .utils import _string
from .inspector import DataProfile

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
        return "You are analyzing tabular data in Markdown table format. Use column alignment to reason over rows. The columns are: " + ", ".join(profile.column_names) + "."
