import json

import plotly.express as px
from plotly.subplots import make_subplots
from tethysapp.tethysdash.plugin_helpers import TethysDashPlugin

COUNTRIES = ["United States", "China", "India", "Brazil", "Nigeria", "Germany", "Japan"]

# Each subplot's column in the gapminder data and its axis title.
PANES = [
    ("lifeExp", "Life expectancy (years)"),
    ("pop", "Population"),
    ("gdpPercap", "GDP per capita (USD)"),
]


class PlotlySubplotsExample(TethysDashPlugin):
    """Example of the extra keys a plotly plugin may return beside the figure.

    ``data``, ``layout`` and ``config`` go to Plotly. These keys go to
    TethysDash's plot tile instead, and the dashboard's own settings of the same
    name override them:

    - ``toggle_subplots``: True adds a control that hides and shows individual
      subplots; the rest grow to fill the space. Each subplot is named by its
      axis title.
    - ``min_plot_height`` / ``min_plot_width``: pixels. The plot is otherwise
      sized to its tile, whatever ``layout.height`` says, so a tall stack of
      subplots in a short tile leaves each a sliver. With a floor the plot keeps
      that size and the tile scrolls.
    """

    name = "plot_subplots_example"
    args = {"country": COUNTRIES}
    group = "Example"
    label = "Plotly Subplots Example"
    type = "plotly"
    tags = ["example", "plotly", "subplots"]
    description = "Stacked subplots with a subplot toggle and a minimum height"

    def run(self):
        """
        Return plotly information
        """
        df = px.data.gapminder()
        df = df[df["country"] == self.country]

        fig = make_subplots(rows=len(PANES), cols=1, shared_xaxes=True)
        for row, (column, title) in enumerate(PANES, start=1):
            fig.add_scatter(
                x=df["year"],
                y=df[column],
                name=title,
                mode="lines+markers",
                row=row,
                col=1,
            )
            fig.update_yaxes(title_text=title, row=row, col=1)
        fig.update_layout(title=self.country, showlegend=False)

        figure = json.loads(fig.to_json())
        figure["toggle_subplots"] = True
        figure["min_plot_height"] = 600
        return figure
