import json

import plotly.express as px
from tethysapp.tethysdash.plugin_helpers import TethysDashPlugin


class PlotlyExample(TethysDashPlugin):
    """Example of the ``plotly`` visualization.

    ``run()`` returns ``{"data": [...traces], "layout": {...}, "config": {...}}``.
    A plotly figure built in Python converts to that with
    ``json.loads(fig.to_json())``. See plot_subplots_example.py for the extra
    keys a plot may return beside the figure.
    """

    name = "plot_example"
    group = "Example"
    args = {"continent": ["Africa", "Americas", "Asia", "Europe", "Oceania"]}
    label = "Example Plot"
    type = "plotly"
    tags = ["example", "plotly"]
    description = "Life expectancy by country for a continent, in a plotly chart"

    def run(self):
        # Progress messages show in the tile while the plugin runs.
        self.send_update("Gathering data from plotly")
        df = px.data.gapminder()
        df = df[df["continent"] == self.continent]

        self.send_update("Plotting data")
        fig = px.line(df, x="year", y="lifeExp", color="country", symbol="country")

        return json.loads(fig.to_json())
