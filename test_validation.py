import unittest

from app import format_overnight_low, rate_daily, rate_hourly


def shift_rows(temperature=70.0, gust=10.0, precipitation=0.0):
    return [
        {
            "time": f"{hour:02d}:00",
            "temperature": temperature,
            "wind_speed": gust * 0.6,
            "wind_gust": gust,
            "precipitation": precipitation,
        }
        for hour in range(7, 17)
    ]


class ForecastRatingValidationTests(unittest.TestCase):
    def test_crane_thresholds_and_daily_worst_rating(self):
        cases = ((19.9, "Go"), (20.0, "Caution"), (24.9, "Caution"), (25.0, "No-Go"))
        for gust, expected in cases:
            with self.subTest(gust=gust):
                rating, _reason = rate_hourly(
                    "Crane lifts", {"wind_gust": gust}
                )
                self.assertEqual(rating, expected)

        rows = shift_rows(gust=19.9)
        rows[1]["wind_gust"] = 20.0
        rows[2]["wind_gust"] = 24.9
        rows[3]["wind_gust"] = 25.0
        daily_rating, _reason, hourly = rate_daily("Crane lifts", rows)
        self.assertEqual(daily_rating, "No-Go")
        self.assertEqual([result[1] for result in hourly[:4]],
                         ["Go", "Caution", "Caution", "No-Go"])

    def test_concrete_and_roofing_boundaries(self):
        concrete_cases = (
            (39.9, 0.0, False, "Caution"),
            (34.9, 0.0, False, "No-Go"),
            (20.0, 0.0, True, "Caution"),
            (19.9, 0.0, True, "No-Go"),
            (89.1, 0.0, False, "Caution"),
            (70.0, 0.01, False, "Caution"),
        )
        for temperature, precipitation, cold_plan, expected in concrete_cases:
            with self.subTest(
                temperature=temperature,
                precipitation=precipitation,
                cold_plan=cold_plan,
            ):
                rating, _reason = rate_hourly(
                    "Concrete pours",
                    {"temperature": temperature, "precipitation": precipitation},
                    cold_weather_plan=cold_plan,
                )
                self.assertEqual(rating, expected)

        roofing_cases = (
            (35.0, "Caution"),
            (40.0, "Caution"),
            (40.1, "Go"),
            (94.9, "Go"),
            (95.0, "Caution"),
            (100.0, "Caution"),
            (34.9, "No-Go"),
            (100.1, "No-Go"),
        )
        for temperature, expected in roofing_cases:
            with self.subTest(roofing_temperature=temperature):
                rating, _reason = rate_hourly(
                    "Roofing",
                    {
                        "wind_gust": 15.0,
                        "temperature": temperature,
                        "precipitation": 0.0,
                    },
                )
                self.assertEqual(rating, expected)

    def test_missing_values_and_pre_shift_rows(self):
        rows = shift_rows(temperature=50.0, gust=10.0)
        rows[3]["wind_gust"] = None
        rows.insert(
            0,
            {
                "time": "06:00",
                "temperature": 5.0,
                "wind_speed": 0.0,
                "wind_gust": 0.0,
                "precipitation": 0.0,
            },
        )

        crane_rating, _reason, _hourly = rate_daily("Crane lifts", rows)
        concrete_rating, _reason, _hourly = rate_daily("Concrete pours", rows)
        roofing_rating, _reason, _hourly = rate_daily("Roofing", rows)
        concrete_without_pre_shift, _reason, _hourly = rate_daily(
            "Concrete pours", rows[1:]
        )
        self.assertEqual(crane_rating, "No rating")
        self.assertEqual(concrete_rating, "Go")
        self.assertEqual(concrete_without_pre_shift, concrete_rating)
        self.assertEqual(roofing_rating, "No rating")
        self.assertEqual(format_overnight_low(rows), "5.0 °F")


if __name__ == "__main__":
    unittest.main()
