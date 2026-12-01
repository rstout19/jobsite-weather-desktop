# Jobsite Weather Planner (Option A) - Desktop Specification

## Purpose

Create a Python desktop port of the Jobsite Weather Planner that helps a construction crew decide whether planned outdoor trades can work safely and effectively over the next seven days. The app retrieves forecast data for a jobsite, applies transparent trade-specific weather thresholds to the crew's shift hours, and presents daily conditions and ratings.

## Inputs

- Jobsite location, entered as a place name/address or latitude and longitude. Place names are resolved through the Open-Meteo geocoding service.
- Crew shift start and end times in local site time. The interval is start-inclusive and end-exclusive; overnight shifts are supported.
- One or more trades to rate: concrete work, roofing, and exterior painting.
- Display units: Celsius or Fahrenheit for temperature, and millimetres or inches for precipitation. Wind gusts are displayed in km/h.
- A request to refresh the forecast or export the currently displayed results.

## Calculations

- Request the next seven calendar days of hourly temperature, precipitation, and wind-gust forecasts from Open-Meteo. Convert returned timestamps to the jobsite's local timezone and align them with the selected shift.
- Evaluate each forecast hour that overlaps the crew shift. An hour is considered unfavorable to a trade if any of that trade's thresholds below is met:
  - Concrete work: precipitation is at least 1.0 mm, temperature is below 5°C or above 35°C.
  - Roofing: precipitation is at least 0.5 mm or wind gust is at least 40 km/h.
  - Exterior painting: precipitation is at least 0.2 mm, temperature is below 10°C or above 32°C, or wind gust is at least 30 km/h.
- Count unfavorable hours per day and trade, counting an hour once even when multiple thresholds are met. Rating bands are: **Excellent** for 0 unfavorable hours, **Good** for 1, **Caution** for 2–3, and **Avoid** for 4 or more.
- A shorter shift is evaluated over a subset of the original shift's hourly forecast. Because the unfavorable-hour count cannot increase when hours are removed, the rating cannot become worse when the shift is tightened.
- Convert units for display only; perform threshold comparisons in Celsius, millimetres, and km/h. Missing forecast fields are reported as unavailable and are not silently treated as safe.

## Outputs

- A seven-day summary showing each day's high and low temperature, total precipitation, maximum wind gust, and selected shift window.
- A daily rating and unfavorable-hour count for every selected trade, with a concise explanation of which threshold(s) triggered the rating.
- An hourly chart for the selected day showing temperature and wind gust.
- A user-triggered export of the displayed seven-day forecast and trade ratings to CSV or Excel (`.xlsx`).
- Clear loading, location/forecast error, and no-data states.

## Look and feel

- Use a compact, resizable desktop window organized into location/shift controls, a seven-day results table, and a selected-day chart.
- Keep trade names, ratings, units, and threshold explanations visible without requiring the user to interpret raw forecast values.
- Use consistent rating colors (green for Excellent/Good, amber for Caution, red for Avoid) and also show text labels so meaning is not conveyed by color alone.
- Make network refresh and export explicit actions, show progress while loading, and keep the last successful results visible if a later refresh fails.
- Embed the matplotlib chart and its standard navigation toolbar in the Tkinter window. Shade the selected crew shift window on the chart; changing the shift controls updates the shading interactively.

## Validation

1. **Hand-worked roofing threshold case:** For a shift containing one forecast hour with 0.0 mm precipitation and a 40 km/h gust, followed by three hours with no rain and gusts below 40 km/h, the first hour meets the inclusive roofing gust threshold. The day has 1 unfavorable roofing hour and must rate **Good**.
2. **Hand-worked painting threshold case:** For a two-hour shift, hour one has exactly 0.2 mm precipitation with otherwise safe conditions, and hour two has exactly 32°C with no rain and gust below 30 km/h. Each hour meets one inclusive painting threshold, so the day has 2 unfavorable hours and must rate **Caution**.
3. **Property check for a tighter shift:** Given eight shift hours containing four unfavorable roofing hours, the full shift has 4 unfavorable hours and rates **Avoid**. Restricting the shift to any contiguous subset of those hours can only retain or remove unfavorable hours; its count must be no greater than 4 and its rating must be the same or better, never worse.

## Out of scope

- Editing forecast data, creating work schedules, assigning workers, or replacing a site-specific safety assessment.
- Long-range or historical weather analysis, precipitation radar, severe-weather alerts, and guaranteed forecast accuracy.
- Accounts, cloud storage, collaboration, multi-site dashboards, and background scheduling.
- Automatic dispatch, job costing, payroll, or integrations with construction-management systems.

## Platform

- Python 3 with Tkinter for the desktop interface.
- Use Python's `urllib.request` or the `requests` library to retrieve geocoding and forecast data from the Open-Meteo API; no API key is required.
- Use `matplotlib` embedded in a Tkinter canvas for charting.
- Use the standard-library `csv` module for CSV export and `openpyxl` for Excel (`.xlsx`) export.

## Features

1. **Forecast and rating export:** Let the user export the seven-day hourly forecast summary and daily trade ratings, unfavorable-hour counts, and threshold explanations to CSV or Excel. Include the site, timezone, selected shift, units, and export timestamp in the output.
2. **Interactive hourly chart:** Embed a matplotlib chart of hourly temperature and wind gust for a selected forecast day, with the matplotlib navigation toolbar. Shade the crew shift window on the chart and update that shading immediately when the user changes shift start or end times.
