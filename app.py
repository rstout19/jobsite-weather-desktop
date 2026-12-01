"""Stage two Open-Meteo integration for the Jobsite Weather Planner."""

import json
import http.client
import math
import queue
import threading
from datetime import date, datetime, timedelta
import tkinter as tk
from tkinter import ttk
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


CITY_PRESETS = {
    "Provo, UT": (40.2338, -111.6585),
    "Salt Lake City, UT": (40.7608, -111.8910),
    "Denver, CO": (39.7392, -104.9903),
    "Phoenix, AZ": (33.4484, -112.0740),
    "Seattle, WA": (47.6062, -122.3321),
}

FORECASTS = [
    {"high": 84, "low": 48, "gust": 18, "precip_total": 0.00, "ratings": ("Go", "Go", "Caution")},
    {"high": 79, "low": 44, "gust": 22, "precip_total": 0.02, "ratings": ("Caution", "Caution", "No-Go")},
    {"high": 73, "low": 41, "gust": 14, "precip_total": 0.00, "ratings": ("Go", "Go", "Go")},
    {"high": 68, "low": 38, "gust": 26, "precip_total": 0.01, "ratings": ("No-Go", "Caution", "No-Go")},
    {"high": 76, "low": 45, "gust": 17, "precip_total": 0.00, "ratings": ("Go", "Go", "Caution")},
    {"high": 81, "low": 50, "gust": 19, "precip_total": 0.03, "ratings": ("Go", "Caution", "Caution")},
    {"high": 86, "low": 53, "gust": 13, "precip_total": 0.00, "ratings": ("Go", "Go", "Go")},
]

HOURLY_PLACEHOLDERS = [
    {"time": "07:00", "temperature": 52, "wind_speed": 5, "wind_gust": 7, "precipitation": 0.00},
    {"time": "09:00", "temperature": 61, "wind_speed": 8, "wind_gust": 11, "precipitation": 0.00},
    {"time": "11:00", "temperature": 72, "wind_speed": 12, "wind_gust": 15, "precipitation": 0.00},
    {"time": "13:00", "temperature": 81, "wind_speed": 15, "wind_gust": 18, "precipitation": 0.00},
    {"time": "15:00", "temperature": 84, "wind_speed": 13, "wind_gust": 16, "precipitation": 0.00},
    {"time": "16:00", "temperature": 82, "wind_speed": 11, "wind_gust": 14, "precipitation": 0.00},
]

HOURLY_FIELDS = ("temperature_2m", "wind_speed_10m", "wind_gusts_10m", "precipitation")
RATING_COLORS = {
    "Go": "#dff3e7",
    "Caution": "#fff0c2",
    "No-Go": "#f8d7da",
    "No rating": "#e9ecef",
}


class ForecastError(Exception):
    """Raised when Open-Meteo cannot provide a usable forecast."""


def fetch_forecast(latitude, longitude):
    """Fetch and validate seven days of local hourly Open-Meteo data."""
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": ",".join(HOURLY_FIELDS),
        "forecast_days": 7,
        "temperature_unit": "fahrenheit",
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",
        "timezone": "auto",
    }
    request = Request(
        f"https://api.open-meteo.com/v1/forecast?{urlencode(params)}",
        headers={"User-Agent": "JobsiteWeatherPlanner/1.0"},
    )
    try:
        with urlopen(request, timeout=15) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (URLError, TimeoutError, OSError, http.client.HTTPException) as error:
        reason = getattr(error, "reason", error)
        raise ForecastError(
            f"Open-Meteo request failed: {reason}. "
            "Check network access and system certificate settings."
        ) from error
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ForecastError("Open-Meteo returned an unreadable response.") from error

    if not isinstance(payload, dict):
        raise ForecastError("Open-Meteo returned an invalid response.")
    if payload.get("error"):
        reason = payload.get("reason")
        raise ForecastError(f"Open-Meteo rejected the request: {reason or 'invalid parameters'}.")

    hourly = payload.get("hourly")
    if not isinstance(hourly, dict):
        raise ForecastError("Open-Meteo did not return hourly forecast data.")

    times = hourly.get("time")
    if not isinstance(times, list) or not times:
        raise ForecastError("Open-Meteo returned no hourly forecast times.")

    columns = {}
    for field in HOURLY_FIELDS:
        values = hourly.get(field)
        if not isinstance(values, list) or len(values) != len(times):
            raise ForecastError(f"Open-Meteo returned incomplete {field} data.")
        columns[field] = values

    days = {}
    for index, timestamp in enumerate(times):
        if not isinstance(timestamp, str) or "T" not in timestamp:
            raise ForecastError("Open-Meteo returned an invalid forecast timestamp.")
        day, time_label = timestamp.split("T", 1)
        row = {
            "time": time_label,
            "temperature": columns["temperature_2m"][index],
            "wind_speed": columns["wind_speed_10m"][index],
            "wind_gust": columns["wind_gusts_10m"][index],
            "precipitation": columns["precipitation"][index],
        }
        for field in ("temperature", "wind_speed", "wind_gust", "precipitation"):
            value = row[field]
            if value is not None and (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
            ):
                raise ForecastError(f"Open-Meteo returned invalid {field} data.")
        try:
            parsed_timestamp = datetime.fromisoformat(timestamp)
        except ValueError as error:
            raise ForecastError("Open-Meteo returned an invalid forecast timestamp.") from error
        day = parsed_timestamp.date().isoformat()
        time_label = parsed_timestamp.strftime("%H:%M")
        row["time"] = time_label
        days.setdefault(day, []).append(row)

    if not days:
        raise ForecastError("Open-Meteo returned no forecast days.")

    return {
        "days": days,
        "timezone": payload.get("timezone") or "Local time",
        "latitude": payload.get("latitude", None),
        "longitude": payload.get("longitude", None),
    }


class WeatherPlannerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Jobsite Weather Planner")
        self.root.geometry("1180x790")
        self.root.minsize(900, 650)
        self.root.configure(bg="#f3f6fa")

        self.city_var = tk.StringVar(value="Provo, UT")
        self.latitude_var = tk.StringVar(value=f"{CITY_PRESETS['Provo, UT'][0]:.4f}")
        self.longitude_var = tk.StringVar(value=f"{CITY_PRESETS['Provo, UT'][1]:.4f}")
        self.cold_plan_var = tk.BooleanVar(value=False)
        self.status_var = tk.StringVar(
            value="Stage two ready: fetch live weather; activity ratings are still placeholder data."
        )
        self.selected_day = 0
        self.forecast_days = None
        self.forecast_timezone = None
        self.fetch_queue = queue.Queue()
        self.fetch_in_progress = False

        self._configure_styles()
        self._build_header()
        self._build_controls()
        self._build_status()
        self._build_forecast_layout()
        self._draw_chart_placeholder()
        self.root.after(100, self._poll_fetch_results)

    def _configure_styles(self):
        style = ttk.Style(self.root)
        style.configure("App.TFrame", background="#f3f6fa")
        style.configure("Card.TFrame", background="#ffffff")
        style.configure("Title.TLabel", background="#f3f6fa", foreground="#172b4d",
                        font=("TkDefaultFont", 20, "bold"))
        style.configure("Subtitle.TLabel", background="#f3f6fa", foreground="#52647a",
                        font=("TkDefaultFont", 10))
        style.configure("Section.TLabel", background="#ffffff", foreground="#172b4d",
                        font=("TkDefaultFont", 12, "bold"))
        style.configure("Muted.TLabel", background="#ffffff", foreground="#52647a",
                        font=("TkDefaultFont", 9))
        style.configure("Metric.TLabel", background="#ffffff", foreground="#172b4d",
                        font=("TkDefaultFont", 11, "bold"))
        style.configure("Treeview", rowheight=27, font=("TkDefaultFont", 9))
        style.configure("Treeview.Heading", font=("TkDefaultFont", 9, "bold"))

    def _build_header(self):
        header = ttk.Frame(self.root, style="App.TFrame", padding=(22, 18, 22, 8))
        header.pack(fill="x")
        ttk.Label(header, text="Jobsite Weather Planner", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="Seven-day outlook for the fixed 07:00-17:00 local crew shift",
            style="Subtitle.TLabel",
        ).pack(anchor="w", pady=(3, 0))

    def _build_controls(self):
        controls = ttk.Frame(self.root, style="Card.TFrame", padding=14)
        controls.pack(fill="x", padx=22, pady=(8, 10))

        ttk.Label(controls, text="Preset city", style="Muted.TLabel").grid(
            row=0, column=0, sticky="w", padx=(0, 8)
        )
        city_box = ttk.Combobox(
            controls,
            textvariable=self.city_var,
            values=tuple(CITY_PRESETS),
            state="readonly",
            width=20,
        )
        city_box.grid(row=1, column=0, sticky="ew", padx=(0, 12))
        city_box.bind("<<ComboboxSelected>>", self._select_city)

        ttk.Label(controls, text="Latitude (degrees)", style="Muted.TLabel").grid(
            row=0, column=1, sticky="w", padx=(0, 8)
        )
        ttk.Entry(controls, textvariable=self.latitude_var, width=14).grid(
            row=1, column=1, sticky="ew", padx=(0, 12)
        )

        ttk.Label(controls, text="Longitude (degrees)", style="Muted.TLabel").grid(
            row=0, column=2, sticky="w", padx=(0, 8)
        )
        ttk.Entry(controls, textvariable=self.longitude_var, width=14).grid(
            row=1, column=2, sticky="ew", padx=(0, 12)
        )

        self.fetch_button = ttk.Button(
            controls,
            text="Fetch Forecast",
            command=self._start_fetch,
        )
        self.fetch_button.grid(row=1, column=3, sticky="ew", padx=(0, 16))

        ttk.Checkbutton(
            controls,
            text="Cold-weather plan",
            variable=self.cold_plan_var,
        ).grid(row=1, column=4, sticky="w")

        for column in (0, 1, 2, 3):
            controls.columnconfigure(column, weight=1 if column == 0 else 0)

    def _build_status(self):
        status = ttk.Label(
            self.root,
            textvariable=self.status_var,
            anchor="w",
            padding=(22, 4),
            background="#e8f1fb",
            foreground="#264b73",
        )
        status.pack(fill="x", padx=22, pady=(0, 10))

    def _build_forecast_layout(self):
        body = ttk.Frame(self.root, style="App.TFrame", padding=(22, 0, 22, 18))
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=1, minsize=335)
        body.columnconfigure(1, weight=2, minsize=470)
        body.rowconfigure(0, weight=1)

        self.days_panel = ttk.Frame(body, style="Card.TFrame", padding=14)
        self.days_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self.days_panel.columnconfigure(0, weight=1)
        self.days_heading = ttk.Label(
            self.days_panel, text="Seven-day forecast", style="Section.TLabel"
        )
        self.days_heading.grid(
            row=0, column=0, sticky="w", pady=(0, 10)
        )
        self._render_forecast_cards()

        self.detail_panel = ttk.Frame(body, style="Card.TFrame", padding=14)
        self.detail_panel.grid(row=0, column=1, sticky="nsew")
        self.detail_panel.columnconfigure(0, weight=1)
        self.detail_panel.rowconfigure(3, weight=1)
        self._build_day_detail()

    def _get_day_entries(self):
        if self.forecast_days is None:
            today = date.today()
            entries = []
            for index, forecast in enumerate(FORECASTS):
                day = (today + timedelta(days=index)).isoformat()
                summary = {
                    "high": f"{forecast['high']} °F",
                    "low": f"{forecast['low']} °F",
                    "gust": f"{forecast['gust']} mph",
                    "precip_total": f"{forecast['precip_total']:.2f} in",
                    "ratings": forecast["ratings"],
                }
                entries.append((day, HOURLY_PLACEHOLDERS, summary, True))
            return entries

        entries = []
        for day, rows in sorted(self.forecast_days.items()):
            summary = {
                "high": self._format_aggregate(rows, "temperature", max, "°F"),
                "low": self._format_aggregate(
                    [row for row in rows if row["time"] < "07:00"],
                    "temperature",
                    min,
                    "°F",
                ),
                "gust": self._format_aggregate(rows, "wind_gust", max, "mph"),
                "precip_total": self._format_precipitation_total(rows),
            }
            entries.append((day, rows, summary, False))
        return entries

    @staticmethod
    def _format_aggregate(rows, field, operation, unit):
        values = [row[field] for row in rows if row[field] is not None]
        if not values:
            return "Unavailable"
        result = operation(values)
        prefix = "Partial: " if len(values) != len(rows) else ""
        return f"{prefix}{result:.1f} {unit}"

    @staticmethod
    def _format_precipitation_total(rows):
        values = [row["precipitation"] for row in rows if row["precipitation"] is not None]
        if not values:
            return "Unavailable"
        prefix = "Partial: " if len(values) != len(rows) else ""
        return f"{prefix}{sum(values):.2f} in"

    def _render_forecast_cards(self):
        for child in self.days_panel.winfo_children():
            if child is not self.days_heading:
                child.destroy()

        entries = self._get_day_entries()
        for index, entry in enumerate(entries):
            day, summary, is_placeholder = entry[0], entry[2], entry[3]
            try:
                forecast_date = date.fromisoformat(day)
            except ValueError:
                forecast_date = day
            rating_values = summary.get("ratings") if is_placeholder else None
            self._add_day_card(index, forecast_date, summary, rating_values)
            if index < len(entries) - 1:
                ttk.Separator(self.days_panel, orient="horizontal").grid(
                    row=index * 2 + 2, column=0, sticky="ew", pady=1
                )

        if self.forecast_days is not None and len(entries) != 7:
            self.status_var.set(
                f"Forecast loaded with {len(entries)} days; Open-Meteo did not return seven."
            )

    def _add_day_card(self, index, forecast_date, forecast, ratings):
        card = ttk.Frame(self.days_panel, style="Card.TFrame", padding=(8, 5))
        card.grid(row=index * 2 + 1, column=0, sticky="ew", pady=2)
        card.columnconfigure(1, weight=1)

        day_name = (
            forecast_date.strftime("%a, %b %d")
            if isinstance(forecast_date, date)
            else str(forecast_date)
        )
        ttk.Label(card, text=day_name, width=11, style="Metric.TLabel").grid(
            row=0, column=0, rowspan=2, sticky="w", padx=(0, 7)
        )
        ttk.Label(
            card,
            text=f"High {forecast['high']}  |  Overnight low {forecast['low']}",
            style="Muted.TLabel",
        ).grid(row=0, column=1, sticky="w")
        ttk.Label(
            card,
            text=f"Maximum gust {forecast['gust']}  |  Precipitation total {forecast['precip_total']}",
            style="Muted.TLabel",
        ).grid(row=1, column=1, sticky="w", pady=(2, 0))

        ratings_frame = ttk.Frame(card, style="Card.TFrame")
        ratings_frame.grid(row=0, column=2, rowspan=2, sticky="e", padx=(6, 0))
        if ratings:
            for activity, rating in zip(("Crane", "Concrete", "Roofing"), ratings):
                tk.Label(
                    ratings_frame,
                    text=f"{activity}: {rating} (placeholder)",
                    background=RATING_COLORS[rating],
                    foreground="#172b4d",
                    padx=5,
                    pady=2,
                    font=("TkDefaultFont", 8, "bold"),
                ).pack(anchor="e", pady=1)
        else:
            for activity in ("Crane lifts", "Concrete pours", "Roofing"):
                ttk.Label(
                    ratings_frame,
                    text=f"{activity}: Stage 3 pending",
                    style="Muted.TLabel",
                ).pack(anchor="e")

    def _build_day_detail(self):
        detail_header = ttk.Frame(self.detail_panel, style="Card.TFrame")
        detail_header.grid(row=0, column=0, sticky="ew")
        detail_header.columnconfigure(0, weight=1)

        self.detail_date_label = ttk.Label(detail_header, style="Section.TLabel")
        self.detail_date_label.grid(row=0, column=0, sticky="w")
        self.timezone_label = ttk.Label(detail_header, style="Muted.TLabel")
        self.timezone_label.grid(row=0, column=1, sticky="e")
        self.overnight_label = ttk.Label(detail_header, style="Metric.TLabel")
        self.overnight_label.grid(row=1, column=0, sticky="w", pady=(7, 0))

        metrics = ttk.Frame(self.detail_panel, style="Card.TFrame")
        metrics.grid(row=1, column=0, sticky="ew", pady=(12, 12))
        self.metric_values = {}
        for column, (key, label) in enumerate(
            (
                ("high", "Daily high"),
                ("gust", "Maximum gust"),
                ("precip_total", "Daily precipitation total"),
            )
        ):
            metric = ttk.Frame(metrics, style="Card.TFrame", padding=(8, 5))
            metric.grid(row=0, column=column, sticky="ew", padx=(0, 8))
            ttk.Label(metric, text=label, style="Muted.TLabel").pack(anchor="w")
            self.metric_values[key] = ttk.Label(metric, style="Metric.TLabel")
            self.metric_values[key].pack(anchor="w", pady=(3, 0))
            metrics.columnconfigure(column, weight=1)

        ttk.Label(self.detail_panel, text="Hourly conditions", style="Section.TLabel").grid(
            row=2, column=0, sticky="w", pady=(0, 6)
        )
        table_frame = ttk.Frame(self.detail_panel, style="Card.TFrame")
        table_frame.grid(row=3, column=0, sticky="nsew")
        table_frame.columnconfigure(0, weight=1)
        table_frame.rowconfigure(0, weight=1)
        self.hourly_table = ttk.Treeview(
            table_frame,
            columns=("time", "temperature", "wind_speed", "wind_gust", "precipitation"),
            show="headings",
            height=8,
        )
        for column, heading, width in (
            ("time", "Time (local)", 90),
            ("temperature", "Temperature (°F)", 130),
            ("wind_speed", "Wind speed (mph)", 120),
            ("wind_gust", "Wind gust (mph)", 120),
            ("precipitation", "Precipitation (in/hr)", 150),
        ):
            self.hourly_table.heading(column, text=heading)
            self.hourly_table.column(column, width=width, anchor="center")
        self.hourly_table.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(
            table_frame, orient="vertical", command=self.hourly_table.yview
        )
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.hourly_table.configure(yscrollcommand=scrollbar.set)

        chart_frame = ttk.Frame(self.detail_panel, style="Card.TFrame")
        chart_frame.grid(row=4, column=0, sticky="ew", pady=(12, 0))
        ttk.Label(chart_frame, text="Hourly chart preview", style="Section.TLabel").pack(
            anchor="w", pady=(0, 5)
        )
        self.chart = tk.Canvas(
            chart_frame,
            height=165,
            background="#fbfcfe",
            highlightthickness=1,
            highlightbackground="#dce3ec",
        )
        self.chart.pack(fill="x", expand=True)
        self.chart.bind("<Configure>", self._draw_chart_placeholder)
        self._refresh_selected_day()

    def _draw_chart_placeholder(self, _event=None):
        canvas = self.chart
        canvas.delete("all")
        width = max(canvas.winfo_width(), 420)
        height = max(canvas.winfo_height(), 150)
        left, right, top, bottom = 54, width - 46, 26, height - 31

        canvas.create_text(
            (left + right) / 2,
            12,
            text="Placeholder forecast; chart integration is planned for a later stage",
            fill="#52647a",
            font=("TkDefaultFont", 8),
        )
        canvas.create_line(left, top, left, bottom, fill="#7d8da1")
        canvas.create_line(left, bottom, right, bottom, fill="#7d8da1")
        canvas.create_text(15, (top + bottom) / 2, text="Temperature (°F)", angle=90,
                           fill="#52647a", font=("TkDefaultFont", 8))
        canvas.create_text(width - 13, (top + bottom) / 2, text="Wind gust (mph)", angle=270,
                           fill="#52647a", font=("TkDefaultFont", 8))

        temperatures = (52, 61, 72, 81, 84, 82)
        gusts = (7, 11, 15, 18, 16, 14)
        x_positions = [
            left + (right - left) * index / (len(temperatures) - 1)
            for index in range(len(temperatures))
        ]
        temp_points = []
        gust_points = []
        for x, temperature, gust in zip(x_positions, temperatures, gusts):
            temp_y = bottom - (temperature - 40) / 60 * (bottom - top)
            gust_y = bottom - gust / 30 * (bottom - top)
            temp_points.extend((x, temp_y))
            gust_points.extend((x, gust_y))
        canvas.create_line(*temp_points, fill="#d55e00", width=2, smooth=True)
        canvas.create_line(*gust_points, fill="#2878b5", width=2, smooth=True)

        for label, color in (("Temperature (°F)", "#d55e00"), ("Gust (mph)", "#2878b5")):
            y = height - 10 if label.startswith("Temperature") else height - 10
            x = left + 10 if label.startswith("Temperature") else left + 145
            canvas.create_rectangle(x, y - 5, x + 10, y + 3, fill=color, outline=color)
            canvas.create_text(x + 15, y - 1, text=label, anchor="w", fill="#52647a",
                               font=("TkDefaultFont", 8))

    @staticmethod
    def _format_hourly_value(value, unit, decimals=1):
        if value is None:
            return "Unavailable"
        return f"{value:.{decimals}f} {unit}"

    def _refresh_selected_day(self):
        entries = self._get_day_entries()
        if not entries:
            return
        self.selected_day = min(self.selected_day, len(entries) - 1)
        day, rows, summary, is_placeholder = entries[self.selected_day]
        try:
            formatted_day = date.fromisoformat(day).strftime("%A, %B %d")
        except ValueError:
            formatted_day = str(day)
        self.detail_date_label.configure(text=f"Day detail: {formatted_day}")
        self.timezone_label.configure(
            text=f"Forecast timezone: {self.forecast_timezone or 'Placeholder local time'}"
        )

        if is_placeholder:
            overnight_low = summary["low"]
        else:
            overnight_rows = [row for row in rows if row["time"] < "07:00"]
            overnight_low = self._format_aggregate(
                overnight_rows, "temperature", min, "°F"
            )
        self.overnight_label.configure(
            text=f"Pre-shift overnight low (00:00-07:00): {overnight_low}"
        )

        if is_placeholder:
            metric_text = {
                "high": f"{summary['high']}",
                "gust": f"{summary['gust']}",
                "precip_total": f"{summary['precip_total']}",
            }
        else:
            metric_text = {
                "high": self._format_aggregate(rows, "temperature", max, "°F"),
                "gust": self._format_aggregate(rows, "wind_gust", max, "mph"),
                "precip_total": self._format_precipitation_total(rows),
            }
        for key, value in metric_text.items():
            self.metric_values[key].configure(text=value)

        self.hourly_table.delete(*self.hourly_table.get_children())
        for row in rows:
            self.hourly_table.insert(
                "",
                "end",
                values=(
                    row["time"],
                    self._format_hourly_value(row["temperature"], "°F"),
                    self._format_hourly_value(row["wind_speed"], "mph"),
                    self._format_hourly_value(row["wind_gust"], "mph"),
                    self._format_hourly_value(row["precipitation"], "in/hr", 2),
                ),
            )

    def _start_fetch(self):
        if self.fetch_in_progress:
            return
        try:
            latitude = float(self.latitude_var.get().strip())
            longitude = float(self.longitude_var.get().strip())
        except ValueError:
            self.status_var.set("Enter valid numeric latitude and longitude in degrees.")
            return
        if not math.isfinite(latitude) or not -90 <= latitude <= 90:
            self.status_var.set("Latitude must be between -90 and 90 degrees.")
            return
        if not math.isfinite(longitude) or not -180 <= longitude <= 180:
            self.status_var.set("Longitude must be between -180 and 180 degrees.")
            return

        self.fetch_in_progress = True
        self.fetch_button.configure(state="disabled")
        self.status_var.set("Fetching seven days of hourly data from Open-Meteo...")
        worker = threading.Thread(
            target=self._fetch_in_background,
            args=(latitude, longitude),
            daemon=True,
        )
        worker.start()

    def _fetch_in_background(self, latitude, longitude):
        try:
            result = fetch_forecast(latitude, longitude)
        except ForecastError as error:
            self.fetch_queue.put(("error", str(error)))
        except (ValueError, TypeError, KeyError) as error:
            self.fetch_queue.put(
                ("error", f"Open-Meteo returned unexpected forecast data: {error}")
            )
        else:
            self.fetch_queue.put(("success", result))

    def _poll_fetch_results(self):
        try:
            outcome, result = self.fetch_queue.get_nowait()
        except queue.Empty:
            outcome = None
            result = None

        if outcome is not None:
            self.fetch_in_progress = False
            self.fetch_button.configure(state="normal")
            if outcome == "error":
                self.status_var.set(
                    f"{result} The last successfully loaded forecast is unchanged."
                    if self.forecast_days is not None
                    else result
                )
            else:
                self.forecast_days = result["days"]
                self.forecast_timezone = result["timezone"]
                self.selected_day = 0
                self._render_forecast_cards()
                self._refresh_selected_day()
                day_note = (
                    ""
                    if len(self.forecast_days) == 7
                    else f" Open-Meteo returned {len(self.forecast_days)} of 7 requested days."
                )
                self.status_var.set(
                    f"Live forecast loaded for {len(self.forecast_days)} days "
                    f"({self.forecast_timezone}).{day_note} "
                    "Daily activity ratings are pending Stage 3."
                )

        self.root.after(100, self._poll_fetch_results)

    def _select_city(self, _event=None):
        latitude, longitude = CITY_PRESETS[self.city_var.get()]
        self.latitude_var.set(f"{latitude:.4f}")
        self.longitude_var.set(f"{longitude:.4f}")


def main():
    root = tk.Tk()
    WeatherPlannerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()