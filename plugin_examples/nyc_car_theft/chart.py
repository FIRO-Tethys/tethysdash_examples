from datetime import datetime, timedelta

from tethysapp.tethysdash.exceptions import VisualizationError
from tethysapp.tethysdash.plugin_helpers import TethysDashPlugin

from .utilities import load_borough_extents, resolve_date, run_query

BOROUGHS = list(load_borough_extents())


class Chart(TethysDashPlugin):
    name = "nyc_car_theft_chart"
    args = {
        "borough": BOROUGHS,
        "start": "date",
        "end": "date",
        "sort_by": ["Day", "Week", "Month"],
    }
    tags = ["nyc", "car", "theft", "chart"]
    description = "Car thefts in a New York City borough by day, week or month"
    group = "NYC Car Theft"
    label = "Car Theft Stats Chart"
    type = "plotly"

    def run(self):
        # An arg bound to a variable input takes whatever value a viewer's
        # request sends, so check it before it goes into the query.
        if self.borough not in BOROUGHS:
            raise VisualizationError(f"Unknown borough: {self.borough}")

        start, end = resolve_date(self.start), resolve_date(self.end)
        self.send_update("Querying NYC Open Data")
        query_results = run_query(self.borough, start, end)
        x_values, y_values = self.group_graph_results(query_results)
        data = [
            {
                "type": "bar",
                "x": x_values,
                "y": y_values,
            },
        ]

        layout = {
            "title": (
                f"Car Theft in {self.borough} from {start:%m/%d/%Y} "
                f"to {end:%m/%d/%Y}"
            ),
            "yaxis": {"title": "Number of Car Thefts"},
        }

        return {"data": data, "layout": layout}

    def group_graph_results(self, results):
        """Group the results of a query by the specified time period."""
        grouped_results = {}

        if self.sort_by == "Week":
            for result in results["results"]:
                date = result["date"]
                date_obj = datetime.strptime(date, "%m/%d/%Y")
                start_of_week = date_obj - timedelta(days=date_obj.weekday())
                end_of_week = start_of_week + timedelta(days=6)

                week_range = f"{start_of_week.strftime('%m/%d/%y')} - {end_of_week.strftime('%m/%d/%y')}"
                if week_range not in grouped_results:
                    grouped_results[week_range] = 0
                grouped_results[week_range] += 1

            time_series = sorted(
                grouped_results.keys(),
                key=lambda x: datetime.strptime(x.split(" - ")[0], "%m/%d/%y"),
            )

        elif self.sort_by == "Month":
            for result in results["results"]:
                date = result["date"]
                month = datetime.strptime(date, "%m/%d/%Y").strftime("%Y-%m")
                if month not in grouped_results:
                    grouped_results[month] = 0
                grouped_results[month] += 1

            time_series = sorted(grouped_results.keys())

        elif self.sort_by == "Day":
            for result in results["results"]:
                date = result["date"]
                date_str = datetime.strptime(date, "%m/%d/%Y").strftime("%Y-%m-%d")
                if date_str not in grouped_results:
                    grouped_results[date_str] = 0
                grouped_results[date_str] += 1

            time_series = sorted(grouped_results.keys())

        else:
            return [], []

        grouped_counts = [grouped_results[period] for period in time_series]
        return time_series, grouped_counts
