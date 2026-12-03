from datetime import datetime, time, timedelta, timezone

import requests
from tethysapp.tethysdash.exceptions import VisualizationError
from tethysapp.tethysdash.plugin_helpers import (
    LayerConfigurationBuilder,
    TethysDashPlugin,
    geotiff_source,
)

# The plugin's entry point name in pyproject.toml, which names the plugin in
# the scaffold run() returns; the editor saves the plugin the author picks.
SOURCE_NAME = "template_dynamic_raster_layer_example"
LAYER_NAME = "Sentinel-2"
STAC_SEARCH_URL = "https://earth-search.aws.element84.com/v1/search"
SEARCH_DAYS = 30
MAX_CLOUD_COVER = 20

# Small areas, as "min lon,min lat,max lon,max lat", to search for a scene over.
AREAS = [
    {"label": "Great Salt Lake", "value": "-112.60,40.95,-112.30,41.20"},
    {"label": "Lake Tahoe", "value": "-120.15,38.90,-119.90,39.25"},
    {"label": "Mount St. Helens", "value": "-122.30,46.10,-122.10,46.30"},
]

# Single-band Sentinel-2 assets. Each is a Cloud Optimized GeoTIFF on a bucket
# that allows browsers to read it (CORS and HTTP range requests), which a
# GeoTIFF layer needs, since the browser reads the file itself.
BANDS = [
    {"label": "Near infrared (B08)", "value": "nir"},
    {"label": "Red (B04)", "value": "red"},
    {"label": "Green (B03)", "value": "green"},
    {"label": "Blue (B02)", "value": "blue"},
]


class DynamicRasterLayerExample(TethysDashPlugin):
    """A dynamic GeoTIFF layer: the file it shows is chosen when the map renders.

    With ``dynamic_map_layer_source = "GeoTIFF"`` the plugin overrides
    ``fetch_source()`` rather than ``fetch_features()``. It returns a source
    description naming a GeoTIFF URL (build it with ``geotiff_source``), and the
    browser then reads that file directly. The file must be a Cloud Optimized
    GeoTIFF served with CORS and HTTP range requests.

    Here the server searches the public Earth Search STAC catalog for the
    least cloudy Sentinel-2 scene over the chosen area in the 30 days up to and
    including the chosen date, and returns the URL of the chosen band.

    A fetch names a file and never carries styling. The layer's colors are
    offered once, by the ramp ``run()`` returns, which the layer editor loads
    once every arg has a value or when "Fetch defaults" is pressed. From there
    they are the author's to change on the Style tab.
    """

    name = "dynamic_raster_layer_example"
    group = "Example"
    label = "Dynamic Raster Layer Example (Sentinel-2)"
    type = "map_layer"
    tags = ["example", "map", "map_layer", "dynamic", "geotiff", "raster"]
    description = "The least cloudy Sentinel-2 scene up to a date, as a GeoTIFF layer"
    args = {"area": AREAS, "date": "date", "band": BANDS}
    dynamic_map_layer = True
    dynamic_map_layer_source = "GeoTIFF"

    def run(self):
        """Return the layer's starting configuration (the "scaffold")."""
        builder = LayerConfigurationBuilder(LAYER_NAME, "GeoTIFF")
        # The editor saves the plugin and the args the author enters as the
        # layer's plugin source, so no args are given here. Never pass
        # self.received_args: it holds the value of any secret arg, and a result
        # holding a secret is refused. A dynamic GeoTIFF scaffold has no URL: the
        # first fetch supplies one.
        builder.set_plugin_source(SOURCE_NAME, {})
        # The plugin's preferred colors. Sentinel-2 reflectance is stored as
        # integers with an offset of 1000, so the useful range is roughly 1000
        # to 5000. A bound left as None is read from the file's statistics, or
        # from its pixels when it is small enough to scan; a large integer file
        # with neither is scaled by its data type's whole range and draws dark,
        # so give the bounds for data like this.
        #
        # mask_below=0 hides the no-data pixels outside the scene. It is offered
        # here, once, rather than returned by every fetch: a fetch's value would
        # replace whatever the author sets on the Source tab.
        #
        # For a raster of classes (land cover, hazard level) use
        # builder.set_raster_classes("categorical", [{"value": 1, "color":
        # "#1a9850", "label": "Forest"}, ...]) in place of a ramp.
        builder.set_raster_ramp("viridis", ramp_min=1000, ramp_max=5000, mask_below=0)
        builder.set_opacity(0.9)
        builder.set_legend("default")
        return builder.build()

    def fetch_source(self):
        """Return a source description for the chosen scene's band.

        Called when the map renders and whenever a variable input used in the
        layer's args changes. Raise to show the message in the layer's error
        indicator; the layer is then cleared rather than left showing the
        previous file. Here the text of any exception is shown, so raise
        VisualizationError with a message of your own.
        """
        # Args bound to variable inputs take whatever values a viewer's request
        # sends, so check the ones that pick what is fetched.
        areas = [option["value"] for option in AREAS]
        bands = [option["value"] for option in BANDS]
        if self.area not in areas or self.band not in bands:
            raise VisualizationError("Unknown area or band.")

        end = _as_utc(self.date, whole_day=True)
        start = end - timedelta(days=SEARCH_DAYS)
        bbox = [float(part) for part in self.area.split(",")]

        self.send_update("Searching the STAC catalog for a scene", 30)
        try:
            response = requests.post(
                STAC_SEARCH_URL,
                json={
                    "collections": ["sentinel-2-l2a"],
                    "bbox": bbox,
                    "datetime": f"{start.isoformat()}Z/{end.isoformat()}Z",
                    "query": {"eo:cloud_cover": {"lt": MAX_CLOUD_COVER}},
                    "sortby": [
                        {"field": "properties.eo:cloud_cover", "direction": "asc"}
                    ],
                    "limit": 1,
                },
                timeout=60,
            )
        except requests.RequestException:
            raise VisualizationError("Could not reach the STAC catalog.") from None
        if not response.ok:
            raise VisualizationError(
                f"The STAC catalog refused the search: {response.text[:200]}"
            )

        scenes = response.json()["features"]
        if not scenes:
            chosen = "today" if self.date == "latest" else f"{self.date:%Y-%m-%d}"
            raise VisualizationError(
                f"No Sentinel-2 scene under {MAX_CLOUD_COVER}% cloud in the "
                f"{SEARCH_DAYS} days up to {chosen}."
            )

        url = scenes[0]["assets"][self.band]["href"]
        # The projection is read from the file itself, so it is not given here.
        return geotiff_source(url)


def _as_utc(value, whole_day=False):
    """A date arg as a naive UTC datetime.

    TethysDash parses "date" args into datetimes before run() or fetch_source()
    is called, except the "latest" preset, which arrives as the string "latest"
    for the plugin to resolve. Here it means the newest scene, so now.

    With ``whole_day``, a date with no time of day (midnight) is taken as the
    end of that day, so the search includes the day it names.
    """
    if value == "latest":
        return datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)
    if whole_day and value.time() == time.min:
        value += timedelta(days=1)
    if value.tzinfo is not None:
        value = value.astimezone(timezone.utc).replace(tzinfo=None)
    return value
