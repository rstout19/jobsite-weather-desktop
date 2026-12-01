# Jobsite Weather Planner (Option A) - Desktop Specification

## Overview

A Python desktop app for checking seven-day jobsite weather and rating crane lifts, concrete pours, and roofing during the fixed 07:00–17:00 local crew shift. It uses Open-Meteo forecasts, explicit activity thresholds, clickable daily details, and an embedded hourly chart.

## Purpose

Help a construction crew review forecast conditions and make informed daily work-planning decisions. The app presents Go, Caution, No-Go, or No rating results per activity and explains which weather thresholds determine each result. It is a planning aid, not a substitute for site-specific safety procedures.

## Inputs

- Location preset dropdown, defaulting to Provo, Utah (40.2338, -111.6585), with Salt Lake City (40.7608, -111.8910), Denver (39.7392, -104.9903), Phoenix (33.4484, -112.0740), and Seattle (47.6062, -122.3321).
- Editable latitude and longitude fields for custom coordinates, plus a **Fetch Forecast** button.
- A cold-weather-plan checkbox, used only for concrete-pour ratings below 35°F.
- The crew shift is fixed at 07:00–17:00 local time. No shift editor is provided.

## Calculations

- Fetch seven days of hourly data from Open-Meteo using `temperature_2m`, `wind_speed_10m`, `wind_gusts_10m`, and `precipitation`, with `temperature_unit=fahrenheit`, `wind_speed_unit=mph`, `precipitation_unit=inch`, and `timezone=auto`.
- Evaluate hourly conditions during the local shift, start-inclusive and end-exclusive (07:00 through 16:00 hourly intervals). Rate each hour independently for each activity, then use that activity's worst hourly result for the day, ordered No-Go, Caution, Go.
- Apply these per-hour rules. When multiple rules apply, use the most severe result:
  - **Crane lifts:** Go when gusts are below 20 mph; Caution at 20 mph to below 25 mph; No-Go at 25 mph or higher.
  - **Concrete pours:** Go at 40–89°F inclusive when precipitation is below 0.01 in/hr. Caution at 35°F to below 40°F, above 89°F, or precipitation of 0.01 in/hr or higher. Below 35°F is No-Go unless the cold-weather-plan checkbox is selected; with the plan selected, 20°F to below 35°F is Caution and below 20°F remains No-Go.
  - **Roofing:** Go when gusts are below 16 mph, temperature is strictly above 40°F and strictly below 95°F, and precipitation is below 0.01 in/hr. Caution when gusts are 16 mph to below 20 mph, temperature is 35–40°F inclusive or 95–100°F inclusive, or precipitation is 0.01 in/hr or higher. No-Go when gusts are 20 mph or higher, temperature is below 35°F or above 100°F.
- If any required hourly field is null or missing during the active shift, that activity's daily result is **No rating** rather than a partial rating. Required fields are gust for crane lifts; temperature and precipitation for concrete pours; and gust, temperature, and precipitation for roofing. `wind_speed_10m` is shown in forecast details but does not affect these activity thresholds.
- Show pre-shift overnight lows (00:00–07:00 local time) separately; they do not affect activity ratings. Convert and format values using the requested API units throughout.
- Calculate daily high/low temperature, precipitation total, and maximum wind gust from hourly forecast data. Clearly distinguish pre-shift low temperatures from shift-period measurements.

## Outputs

- Seven daily rating cards for crane lifts, concrete pours, and roofing, with Go/Caution/No-Go/No rating text and concise threshold explanations.
- A clickable day detail view with hourly forecast values, activity results, and pre-shift overnight lows.
- An embedded hourly temperature and wind-gust chart for the selected day, with the 07:00–17:00 shift window shaded.
- A user-triggered CSV report containing the seven-day hourly forecast and daily activity ratings, including the selected location, local timezone, units, and shift.
- A clear loading/status banner for successful fetches, no data, or network/API failures. Failed fetches must not freeze the window.

## Look and feel

- Use a resizable two-column Tkinter/ttk window: location and forecast controls with seven-day rating cards on the left/top; clickable day details and the chart on the right/bottom. Reflow to a vertically scrollable layout when the window is too narrow.
- Show explicit weather units beside every weather value: °F for temperature, mph for wind speed/gust, and in/hr for hourly precipitation. Use clear labels for dates, times, coordinates, and ratings.
- Keep activity names, ratings, and threshold explanations readable. Use consistent Go/Caution/No-Go colors while retaining text labels so meaning is not conveyed by color alone.
- The chart uses matplotlib's `FigureCanvasTkAgg` and `NavigationToolbar2Tk`; provide labeled temperature and gust axes with their units and shade the active shift window.
- Perform network requests without blocking the Tkinter event loop. Keep status and error feedback visible and preserve the last successful forecast if a later request fails.

## Validation

1. **Crane threshold and daily aggregation:** With valid gust data during every shift hour, 19.9 mph rates Go, 20.0 and 24.9 mph rate Caution, and 25.0 mph rates No-Go. For a day containing Go, Caution, and No-Go hours, the daily result is No-Go.
2. **Concrete and roofing boundaries:** Concrete at 39.9°F with precipitation below 0.01 in/hr is Caution; at 34.9°F it is No-Go without a cold-weather plan; with the plan selected, 20.0°F is Caution and 19.9°F is No-Go. Concrete above 89°F or precipitation exactly 0.01 in/hr is Caution. Roofing at 35.0°F and 40.0°F is Caution, strictly between 40.0°F and 95.0°F is Go (assuming safe gust and precipitation), 95.0°F and 100.0°F is Caution, and below 35.0°F or above 100.0°F is No-Go.
3. **Missing values and pre-shift data:** A null required field in any active-shift hour makes only the dependent activity's daily result No rating. A low temperature before 07:00 is displayed separately and does not change that day's rating.

## Validation results

| Case | Expected | Actual |
| --- | --- | --- |
| Crane thresholds and daily aggregation | 19.9 mph = Go; 20.0 and 24.9 mph = Caution; 25.0 mph = No-Go; daily result is the worst hourly result (No-Go). | All four hourly boundaries matched; daily result was No-Go. **PASS** |
| Concrete and roofing boundaries | Concrete cold-plan, hot-temperature, and precipitation boundaries match the specified bands; roofing boundaries at 35.0°F, 40.0°F, 95.0°F, and 100.0°F are Caution, with values outside 35–100°F No-Go. | All tested concrete and roofing threshold cases matched the expected ratings. **PASS** |
| Missing values and pre-shift data | Missing required active-shift data gives No rating only for affected activities; pre-07:00 low is displayed separately and does not affect the daily rating. | Crane lifts and roofing returned No rating for missing gust; concrete remained Go. The 5.0°F pre-shift low was reported separately, and removing that row did not change the rating. **PASS** |

## Out of scope

- Replacing a site-specific safety assessment or automatically authorizing work.
- Interactive web maps, geocoding free-form addresses, historical weather, radar, severe-weather alerts, or guaranteed forecast accuracy.
- Accounts, cloud storage, collaboration, multi-site dashboards, and background scheduling.
- Automatic dispatch, job costing, payroll, or construction-management integrations.

## Platform

- Python 3 with Tkinter and ttk for the desktop interface.
- Use the standard-library `urllib.request` and `json` modules for Open-Meteo requests and responses. No API key or `requests` dependency is required.
- Use `matplotlib` with `FigureCanvasTkAgg` and `NavigationToolbar2Tk` for the embedded plot.
- Use the standard-library `csv` module for report export. `matplotlib` is the only third-party package; document/install only it through project dependency instructions.

## Features

1. **Seven-day CSV report:** Export hourly forecast values and daily activity ratings, explanations, location, local timezone, units, and shift information as CSV.
2. **Clickable day details and chart:** Selecting a day updates its hourly detail view and embedded temperature/wind-gust chart. The matplotlib navigation toolbar is available, and the fixed active crew shift is shaded.

## Build stages

1. **Tkinter layout mockup:** Build the resizable Tkinter/ttk layout with placeholder forecast and rating data. Put explicit units on every weather-value label.
2. **Live Open-Meteo fetch:** Add a non-blocking API fetch for the selected coordinates, including the preset cities, and display loading, success, empty-data, and error states.
3. **Daily rating engine and validation:** Implement hourly Go/Caution/No-Go threshold evaluation, daily worst-hour aggregation, missing-data behavior, and the cold-weather-plan rule. Add an automated validation test script for threshold boundaries and daily results.
4. **Day details and polish:** Add clickable day selection, hourly detail breakdown, embedded matplotlib chart and toolbar, pre-shift overnight lows, responsive layout behavior, and final interaction/accessibility polish.
