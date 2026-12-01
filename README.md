# Jobsite Weather Planner

A Tkinter desktop app for reviewing a seven-day jobsite forecast, activity ratings, and an hourly temperature/wind-gust chart. Live forecast data comes from Open-Meteo.

## Requirements

- Python 3 with Tkinter/ttk available.
- Internet access to fetch live forecasts.
- `matplotlib` for the embedded chart. It is the only third-party Python package; Open-Meteo requests and CSV exports use the standard library.

## Install

### macOS and Linux

From the project directory, create and activate a virtual environment, then install matplotlib:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install matplotlib
```

### Windows PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install matplotlib
```

Tkinter is part of many Python distributions but is not installed from PyPI. If `import tkinter` fails on Linux, install the Tkinter package provided by your operating system's package manager, then recreate the environment if needed.

## Run

With the virtual environment activated, launch the desktop app from the project directory:

```bash
python app.py
```

Choose a preset city or enter coordinates, then select **Fetch Forecast**. Use **Export 7-Day Report** to save daily summaries, hourly forecast data, activity ratings, and shift settings as CSV.

## Validate

```bash
python -m unittest -v test_validation
```
