# Jobsite Weather Planner

## Requirements

- Python 3 with Tkinter/ttk available.
- `matplotlib` for the embedded hourly chart. This is the only third-party package; Open-Meteo access and CSV support use the Python standard library.

Install the chart dependency:

```bash
python -m pip install matplotlib
```

## Run

```bash
python app.py
```

## Validate

Run the threshold boundary, daily aggregation, and missing-data checks with:

```bash
python -m unittest -v test_validation
```