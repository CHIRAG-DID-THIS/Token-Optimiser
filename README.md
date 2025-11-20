# Context-Aware Serialization Middleware

Optimizes the data-to-token ratio for LLMs by auto-selecting the best serialization format based on data shape, model family, priority, and token budget. Produces both a compact payload and a Smart Schema header to preserve semantics with compressed formats.

## Features
- Automatic data profiling (tabular vs hierarchical vs flat list)
- Format library with tabular, hierarchical, and compressed formats
- Model-family normalization (OpenAI, Anthropic, Gemini, Grok, Llama)
- Priority-aware selection (accuracy vs cost) under token budgets
- Token estimation per model family (chars-per-token)
- File-based API for JSON/CSV/TSV/XML or raw text
- Detailed analysis output for candidate scoring and token breakdowns

## Supported Formats
- Tabular: `CSV`, `Headerless CSV`, `Pipe-Delimited`, `Markdown Table`
- Hierarchical: `JSON`, `JSON-Min`, `XML`
- Compressed/Advanced: `TOON` (Token Object Notation), `Indexed List`

## Architecture
- Inspector (Profiler): `c:\Users\chira\Desktop\middleware\inspector.py:21-91`
- Registry (Format Library): `c:\Users\chira\Desktop\middleware\registry.py:1-31`
- Arbiter (Decision Engine): `choose` at `c:\Users\chira\Desktop\middleware\arbiter.py:30-57`, `analyze` at `c:\Users\chira\Desktop\middleware\arbiter.py:59-110`
- TokenEstimator: `c:\Users\chira\Desktop\middleware\tokenizer.py:5-20`
- API: `serialize_for_llm` at `c:\Users\chira\Desktop\middleware\api.py:9-18`, `analyze_for_llm` at `c:\Users\chira\Desktop\middleware\api.py:20-24`
- File Loader: `load_data_from_path` at `c:\Users\chira\Desktop\middleware\loader.py:23-62`

## Install
- From GitHub (HTTPS):
```
pip install git+https://github.com/CHIRAG-DID-THIS/Token-Optimiser.git
```
- Local editable (developer mode):
```
pip install -e .
```
Requires Python 3.9+.

## Quick Start
```python
from middleware import serialize

data = [{"id":1,"name":"Alice","role":"Admin"},{"id":2,"name":"Bob","role":"User"}]
res = serialize(data, model="gpt-4o", priority="accuracy", token_budget=100000)
print(res["system_header"])  # Smart Schema explaining columns/format
print(res["payload"])        # Serialized payload
print(res["estimated_tokens"])  # Header + payload estimated tokens
```

### File-Based API
```python
from middleware import serialize_file, analyze_file

# JSON
out = serialize_file("data.json", model="gpt-4o", priority="accuracy", token_budget=100000)

# CSV (with header)
out = serialize_file("table.csv", model="gpt-4o", priority="accuracy", token_budget=100000)

# XML (Claude)
analysis = analyze_file("config.xml", model="claude-3.5", priority="accuracy", token_budget=200000)
print(analysis["model_family"], analysis["best"]["name"], analysis["best"]["total_tokens"]) 
```

## Analysis API
```python
from middleware import analyze

a = analyze(data, model="gemini-3", priority="cost", token_budget=60000)
print(a["model_family"], a["char_per_token"], a["token_budget"]) 
best = a["best"]
print(best["name"], best["total_tokens"], best["header_tokens"], best["payload_tokens"], best["score"]) 
for r in sorted(a["candidates"], key=lambda r: r["score"], reverse=True)[:3]:
    print(r["name"], r["total_tokens"], r["score"], r["acc"], r["cost"], r["model_pref"], r["safety"]) 
```

## Selection Logic (Arbiter)
- Shapes: `Inspector.profile` classifies data as `tabular`, `flat_list`, or `hierarchical`.
- Candidates: `Registry.candidates(shape)` plus JSON/JSON-Min for hierarchical.
- Score per format:
```
score = w_acc*acc + w_cost*cost + w_pref*model_pref + w_safe*safety + budget_penalty
```
- Weights by `priority`:
  - Accuracy: `(w_acc,w_cost,w_pref,w_safe) = (0.5,0.2,0.2,0.1)`
  - Cost: `(0.2,0.5,0.2,0.1)`
  - Balanced: `(0.3,0.3,0.3,0.1)`
- Components:
  - `acc`: favors nesting-supporting formats for deep data and tabular for rows
  - `cost`: penalizes `(header_tokens + payload_tokens)/token_budget`
  - `model_pref`: family-specific format preference (e.g., XML for Anthropic)
  - `safety`: delimiter collision penalties for CSV/Pipe when data contains commas or pipes
  - `budget_penalty`: additional penalty if total tokens exceed the budget

## Model Families & Tokenization
- Families normalized from `model` strings (versions/typos tolerated):
  - OpenAI: `gpt`, `openai`, `oai`
  - Anthropic: `claude`, `anthropic`
  - Gemini: `gemini`, `google`, `gemin`, `gemikni`
  - Grok: `grok`, `xai`
  - Llama: `llama`, `meta`
- Estimated chars-per-token by family (used in `TokenEstimator`):
  - OpenAI ≈ 4.0, Anthropic ≈ 3.4, Gemini ≈ 3.0, Grok ≈ 3.8, Llama ≈ 4.0

## Smart Schema
- Each formatter returns a compact system header explaining the format and columns/structure.
- Examples:
  - CSV header includes column names; Headerless CSV enumerates column order.
  - XML and JSON provide guidance on interpreting tag nesting and keys.
  - TOON clarifies parentheses and unquoted keys.

## Bench & Tests
- Bench large hierarchical JSON and print detailed per-model analysis:
```
python bench_large_json.py
```
- Run full test suite:
```
python -m unittest -v
```
- Key tests:
  - Formatter basics and API: `c:\Users\chira\Desktop\middleware\test_middleware.py`
  - Large dataset stress tests: `c:\Users\chira\Desktop\middleware\test_large_datasets.py`
  - Token analysis prints: `c:\Users\chira\Desktop\middleware\test_token_analysis.py`
  - File API tests: `c:\Users\chira\Desktop\middleware\test_file_api.py`

## Extending
- Add a new formatter:
  - Implement `BaseFormatter` with `format(data)` and `get_schema_header(profile)`
  - Register in `build_registry` with `FormatMetadata(name, family, supports_nesting, ideal_shape, base_cost_factor, llm_pref)`
  - Optionally tune `FAMILY_PREFS` for model families
- Add YAML (optional): follow `hierarchical.py` patterns and register preferences for Llama/Gemini if desired.

## Design Notes
- Inspector aims for stability: tabular detection expects uniform keys across rows; otherwise hierarchical.
- Token estimator is heuristic; for exact counts, plug-in vendor tokenizers.
- Safety penalties reduce likelihood of delimiter-based corruption in tabular formats.
- Headers are deliberately short but informative; adjust if your prompts require richer guidance.

## Limitations
- Extremely large payloads will produce very high token counts; consider chunking.
- CSV without header requires accurate column order assumptions; Smart Schema mitigates but does not eliminate ambiguity.
- XML conversion to dict is lossy for attributes; extend loader if attributes are critical.

## License
MIT