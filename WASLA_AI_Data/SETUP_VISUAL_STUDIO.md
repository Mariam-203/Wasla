# Run in Visual Studio Code (Windows)

1. Install Python 3.10+ (tick "Add to PATH") and VS Code with the Python + Jupyter extensions.
2. File > Open Folder... > select this `WASLA_AI_Data` folder.
3. Terminal > New Terminal, then:
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
   Select `.venv` as the interpreter (Ctrl+Shift+P > "Python: Select Interpreter").
4. Run everything: `python run_pipeline.py` (or Run > Start Debugging > "Run full pipeline").
5. Run tests: `python -m pytest tests -q` (expect 33 passed).
6. Notebooks: open `02_...`, `03_...`, `04_...` and Run All (kernel = `.venv`). Notebook 01 only re-downloads data; the Egypt tomato data is already in `data/raw/`, so you can skip it (needs internet if REFRESH = True).

Using Visual Studio 2022 (not Code)? Install the "Python development" workload, open this folder (File > Open > Folder) and run `run_pipeline.py` as the startup file.

## What is already included
- `data/raw/` real FAO FPMA Egypt tomato prices (retail, national average, EGP/kg) via a third-party mirror, with `source.json`
- `data/processed/`, `models/price_model.joblib`, `outputs/` (charts, metrics, `forecast_latest.json` fallback for demo day)
- `integration/forecast_response.schema.json` — the API contract for Abdulrahman's `GET /forecast`

## Backend handoff
```python
from forecasting import forecast_from_files
payload = forecast_from_files("data/processed/monthly_prices.csv", "models/price_model.joblib", horizon=3)
```

## Fixes made
- Schema file moved to `integration/` where `forecasting.py` looks for it.
- `jsonschema` and `pytest` added to requirements.
- Test files placed in `tests/` (conftest expects that).
- Bug fix in `to_monthly`: gaps longer than 2 months were half-filled; now left fully empty as documented. Real-data results are unchanged; all 33 tests pass.
- Added `run_pipeline.py` (no Jupyter needed) and `.vscode/` config.
- Notebooks 02-04 were executed so charts/outputs are present.

Honest results (12-month hold-out): 1-month MAE 2.55 vs 3.05 for last-value (-16%); 3-month MAE 3.38 vs 3.82 (-11%). Small test window, so treat as indicative. The forecast is an estimated outlook from retail prices, not a live quote.
