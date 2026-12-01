"""Stage one placeholder layout for the Jobsite Weather Planner."""

from datetime import date, timedelta
import tkinter as tk
from tkinter import ttk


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
    ("07:00", 52, 7, 0.00),
    ("09:00", 61, 11, 0.00),
    ("11:00", 72, 15, 0.00),
    ("13:00", 81, 18, 0.00),
    ("15:00", 84, 16, 0.00),
    ("16:00", 82, 14, 0.00),
]

RATING_COLORS = {
    "Go": "#dff3e7",
    "Caution": "#fff0c2",
    "No-Go": "#f8d7da",
    "No rating": "#e9ecef",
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
            value="Stage one preview: all displayed weather and ratings are placeholder data."
        )
        self.selected_day = 0

        self._configure_styles()
        self._build_header()
        self._build_controls()
        self._build_status()
        self._build_forecast_layout()
        self._draw_chart_placeholder()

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

        ttk.Button(
            controls,
            text="Fetch Forecast",
            command=self._show_mockup_status,
        ).grid(row=1, column=3, sticky="ew", padx=(0, 16))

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
        ttk.Label(self.days_panel, text="Seven-day forecast", style="Section.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 10)
        )

        today = date.today()
        for index, forecast in enumerate(FORECASTS):
            forecast_date = today + timedelta(days=index)
            self._add_day_card(index, forecast_date, forecast)

        self.detail_panel = ttk.Frame(body, style="Card.TFrame", padding=14)
        self.detail_panel.grid(row=0, column=1, sticky="nsew")
        self.detail_panel.columnconfigure(0, weight=1)
        self.detail_panel.rowconfigure(3, weight=1)
        self._build_day_detail()

    def _add_day_card(self, index, forecast_date, forecast):
        card = ttk.Frame(self.days_panel, style="Card.TFrame", padding=(8, 5))
        card.grid(row=index * 2 + 1, column=0, sticky="ew", pady=2)
        card.columnconfigure(1, weight=1)

        day_name = forecast_date.strftime("%a, %b %d")
        ttk.Label(card, text=day_name, width=11, style="Metric.TLabel").grid(
            row=0, column=0, rowspan=2, sticky="w", padx=(0, 7)
        )
        ttk.Label(
            card,
            text=f"High {forecast['high']} °F  |  Low {forecast['low']} °F",
            style="Muted.TLabel",
        ).grid(row=0, column=1, sticky="w")
        ttk.Label(
            card,
            text=f"Gust {forecast['gust']} mph  |  Precipitation total {forecast['precip_total']:.2f} in",
            style="Muted.TLabel",
        ).grid(row=1, column=1, sticky="w", pady=(2, 0))

        ratings = ttk.Frame(card, style="Card.TFrame")
        ratings.grid(row=0, column=2, rowspan=2, sticky="e", padx=(6, 0))
        for activity, rating in zip(("Crane", "Concrete", "Roofing"), forecast["ratings"]):
            tk.Label(
                ratings,
                text=f"{activity}: {rating}",
                background=RATING_COLORS[rating],
                foreground="#172b4d",
                padx=5,
                pady=2,
                font=("TkDefaultFont", 8, "bold"),
            ).pack(anchor="e", pady=1)

        ttk.Separator(self.days_panel, orient="horizontal").grid(
            row=index * 2 + 2, column=0, sticky="ew", pady=1
        )

    def _build_day_detail(self):
        detail_header = ttk.Frame(self.detail_panel, style="Card.TFrame")
        detail_header.grid(row=0, column=0, sticky="ew")
        detail_header.columnconfigure(0, weight=1)

        day_label = (date.today() + timedelta(days=self.selected_day)).strftime("%A, %B %d")
        ttk.Label(detail_header, text=f"Day detail: {day_label}", style="Section.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(
            detail_header,
            text=f"Pre-shift overnight low: {FORECASTS[self.selected_day]['low']} °F",
            style="Metric.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(7, 0))

        metrics = ttk.Frame(self.detail_panel, style="Card.TFrame")
        metrics.grid(row=1, column=0, sticky="ew", pady=(12, 12))
        selected = FORECASTS[self.selected_day]
        for column, (label, value) in enumerate(
            (
                ("Daily high", f"{selected['high']} °F"),
                ("Maximum gust", f"{selected['gust']} mph"),
                ("Daily precipitation total", f"{selected['precip_total']:.2f} in"),
            )
        ):
            metric = ttk.Frame(metrics, style="Card.TFrame", padding=(8, 5))
            metric.grid(row=0, column=column, sticky="ew", padx=(0, 8))
            ttk.Label(metric, text=label, style="Muted.TLabel").pack(anchor="w")
            ttk.Label(metric, text=value, style="Metric.TLabel").pack(anchor="w", pady=(3, 0))
            metrics.columnconfigure(column, weight=1)

        ttk.Label(self.detail_panel, text="Hourly conditions", style="Section.TLabel").grid(
            row=2, column=0, sticky="w", pady=(0, 6)
        )
        table_frame = ttk.Frame(self.detail_panel, style="Card.TFrame")
        table_frame.grid(row=3, column=0, sticky="nsew")
        table_frame.columnconfigure(0, weight=1)
        table = ttk.Treeview(
            table_frame,
            columns=("time", "temperature", "wind", "precipitation"),
            show="headings",
            height=6,
        )
        for column, heading, width in (
            ("time", "Time (local)", 90),
            ("temperature", "Temperature (°F)", 130),
            ("wind", "Wind gust (mph)", 125),
            ("precipitation", "Precipitation (in/hr)", 155),
        ):
            table.heading(column, text=heading)
            table.column(column, width=width, anchor="center")
        table.grid(row=0, column=0, sticky="ew")
        for time_label, temperature, gust, precipitation in HOURLY_PLACEHOLDERS:
            table.insert(
                "",
                "end",
                values=(
                    time_label,
                    f"{temperature} °F",
                    f"{gust} mph",
                    f"{precipitation:.2f} in/hr",
                ),
            )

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

    def _select_city(self, _event=None):
        latitude, longitude = CITY_PRESETS[self.city_var.get()]
        self.latitude_var.set(f"{latitude:.4f}")
        self.longitude_var.set(f"{longitude:.4f}")

    def _show_mockup_status(self):
        self.status_var.set(
            "Stage one preview: Fetch Forecast is a placeholder; live Open-Meteo data is not connected yet."
        )


def main():
    root = tk.Tk()
    WeatherPlannerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()