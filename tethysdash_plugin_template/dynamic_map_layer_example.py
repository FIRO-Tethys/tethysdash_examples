from datetime import datetime, time, timedelta, timezone

import requests
from tethysapp.tethysdash.exceptions import VisualizationError
from tethysapp.tethysdash.plugin_helpers import (
    LayerConfigurationBuilder,
    TethysDashPlugin,
)

# The plugin's entry point name in pyproject.toml, which names the plugin in
# the scaffold run() returns; the editor saves the plugin the author picks.
SOURCE_NAME = "template_dynamic_map_layer_example"
LAYER_NAME = "Earthquakes"
USGS_QUERY_URL = "https://earthquake.usgs.gov/fdsnws/event/1/query"
MAX_FEATURES = 2000

# Point colors and sizes by magnitude, smallest first. Rules are applied in
# order, so each later rule a feature matches overrides the ones before it.
MAGNITUDE_CLASSES = [
    {"min": 0, "color": "#fdae61", "size": 4, "label": "Under 4"},
    {"min": 4, "color": "#f46d43", "size": 7, "label": "4 to 5"},
    {"min": 5, "color": "#d73027", "size": 10, "label": "5 to 6"},
    {"min": 6, "color": "#a50026", "size": 14, "label": "6 and over"},
]


class DynamicMapLayerExample(TethysDashPlugin):
    """A dynamic map layer: its features are fetched each time the map renders.

    A ``map_layer`` plugin normally runs once, when an author adds the layer, and
    its result is saved with the dashboard. With ``dynamic_map_layer = True`` the
    plugin has two jobs:

    - ``run()`` returns the layer's starting configuration (style, legend,
      labels, popups). The layer editor loads it once every arg has a value, or
      when the author presses "Fetch defaults", and from there the settings are
      the author's to change.
    - ``fetch_features()`` returns a GeoJSON FeatureCollection. TethysDash calls
      it whenever the map renders, and again whenever a variable input used in
      the layer's args changes, so the layer always shows current data.

    To use it, add a layer to a Map and pick this plugin's label under "Dynamic
    Map Layers" in the Source tab's source type. Bind ``start``/``end`` to date
    variable inputs (e.g. ``${Start Date}``) to let dashboard viewers pick the
    window. Clicking an earthquake sets the ``Earthquake`` variable input to its
    event id.
    """

    name = "dynamic_map_layer_example"
    group = "Example"
    label = "Dynamic Map Layer Example (Earthquakes)"
    type = "map_layer"
    tags = ["example", "map", "map_layer", "dynamic", "geojson"]
    description = (
        "Earthquakes from the USGS catalog, fetched each time the map renders"
    )
    args = {"start": "date", "end": "date", "min_magnitude": "number"}
    # An optional arg may be left empty, and is then None: here an empty minimum
    # magnitude means "every earthquake". The layer editor only loads run()'s
    # starting style by itself once every arg has a value, so with this one
    # empty, press "Fetch defaults" to load it.
    optional_args = ("min_magnitude",)
    dynamic_map_layer = True
    # "GeoJSON" is the default, so this line is only here to be explicit.
    # A GeoJSON plugin overrides fetch_features(); see
    # dynamic_raster_layer_example.py for "GeoTIFF".
    dynamic_map_layer_source = "GeoJSON"

    def run(self):
        """Return the layer's starting configuration (the "scaffold")."""
        builder = LayerConfigurationBuilder(LAYER_NAME, "GeoJSON")
        # Marks the layer as dynamic. The editor saves the plugin and the args the
        # author enters, ${Variable} references included, as the layer's plugin
        # source, so no args are given here. Never pass self.received_args: it
        # holds the value of any secret arg, and a result holding a secret is
        # refused.
        builder.set_plugin_source(SOURCE_NAME, {})

        builder.set_style(
            {
                "default": {
                    "point": {
                        "fill": MAGNITUDE_CLASSES[0]["color"],
                        "size": MAGNITUDE_CLASSES[0]["size"],
                        "stroke": "#ffffff",
                        "strokeWidth": 1,
                    }
                },
                "rules": [
                    {
                        "name": magnitude_class["label"],
                        "geometryType": "point",
                        "conditionField": "mag",
                        "conditionType": ">=",
                        "conditionValue": str(magnitude_class["min"]),
                        "fill": magnitude_class["color"],
                        "size": magnitude_class["size"],
                    }
                    for magnitude_class in MAGNITUDE_CLASSES[1:]
                ],
            }
        )
        builder.set_legend(
            {
                "title": "Magnitude",
                "items": [
                    {
                        "label": magnitude_class["label"],
                        "color": magnitude_class["color"],
                        "symbol": "circle",
                    }
                    for magnitude_class in MAGNITUDE_CLASSES
                ],
            }
        )

        # Popups: aliases rename fields, an omitted field is left out of the
        # click table, and an attribute variable sets a dashboard variable input
        # to the clicked feature's value.
        builder.add_attribute_alias("mag", "Magnitude", LAYER_NAME)
        builder.add_attribute_alias("place", "Location", LAYER_NAME)
        builder.add_attribute_alias("time", "Time (UTC)", LAYER_NAME)
        builder.add_attribute_alias("depth_km", "Depth (km)", LAYER_NAME)
        builder.add_attribute_variable("id", "Earthquake", LAYER_NAME)
        builder.omit_popup_attribute("id", LAYER_NAME)

        layer = builder.build()

        # The builder has no setters for these, so they go on the built config.
        # "click" (the default) opens the attribute table on click, "hover" shows
        # a tooltip, "both" does both and "none" neither.
        layer["tablePopupType"] = "both"
        # The tooltip shows only the fields listed here.
        layer["hoverPopupAttributes"] = {LAYER_NAME: ["mag", "place", "time"]}
        # A label drawn beside each point. ${feature.<field>} is replaced by the
        # feature's value; minZoom is the zoom level labels start at.
        layer["configuration"]["labels"] = {
            "template": "M ${feature.mag}",
            "anchor": "e",
            "minZoom": 5,
        }
        return layer

    def fetch_features(self):
        """Return the earthquakes for the current args as a FeatureCollection.

        Called when the map renders. Raise to show the message in the layer's
        error indicator, and return an empty FeatureCollection, never None,
        when there is nothing to show. Here, unlike in run(), the text of any
        exception is shown, so raise VisualizationError with a message of your
        own rather than letting a library's error, URL and all, through.
        """
        start = _as_utc(self.start)
        end = _as_utc(self.end, whole_day=True)
        if end < start:
            raise VisualizationError("The end date is before the start date.")

        params = {
            "format": "geojson",
            "starttime": start.isoformat(),
            "endtime": end.isoformat(),
            "orderby": "magnitude",
            "limit": MAX_FEATURES,
        }
        if self.min_magnitude is not None:
            # A number typed into the editor arrives as a string, and one from a
            # number variable input as a number, so both are converted.
            try:
                params["minmagnitude"] = float(self.min_magnitude)
            except (TypeError, ValueError):
                raise VisualizationError(
                    "The minimum magnitude must be a number, not "
                    f"{self.min_magnitude!r}."
                )

        # Progress messages from fetch_features() go to this layer's indicator.
        self.send_update("Querying the USGS earthquake catalog", 25)
        try:
            response = requests.get(USGS_QUERY_URL, params=params, timeout=60)
        except requests.RequestException:
            raise VisualizationError("Could not reach the USGS catalog.") from None
        if not response.ok:
            raise VisualizationError(
                f"The USGS catalog refused the request: {response.text[:200]}"
            )

        self.send_update("Building the layer", 75)
        features = [_feature(quake) for quake in response.json()["features"]]
        return {
            "type": "FeatureCollection",
            "features": features,
            # TethysDash requires the CRS. The USGS feed omits it; it is lon/lat.
            "crs": {"type": "name", "properties": {"name": "EPSG:4326"}},
        }


def _as_utc(value, whole_day=False):
    """A date arg as a naive UTC datetime, for the USGS query.

    TethysDash parses "date" args into datetimes before run() or
    fetch_features() is called, except the "latest" preset, which arrives as the
    string "latest" for the plugin to resolve. Here it means now.

    With ``whole_day``, a date with no time of day (midnight) is taken as the
    end of that day, so an end date includes the day it names.
    """
    if value == "latest":
        return datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)
    if whole_day and value.time() == time.min:
        value += timedelta(days=1)
    if value.tzinfo is not None:
        value = value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


def _feature(quake):
    """One earthquake from the USGS feed, keeping only the fields shown."""
    properties = quake["properties"]
    longitude, latitude, depth = quake["geometry"]["coordinates"]
    when = datetime(1970, 1, 1) + timedelta(milliseconds=properties["time"])
    return {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [longitude, latitude]},
        "properties": {
            "id": quake["id"],
            "mag": properties["mag"],
            "place": properties["place"],
            "time": when.strftime("%Y-%m-%d %H:%M"),
            "depth_km": depth,
            "url": properties["url"],
        },
    }
