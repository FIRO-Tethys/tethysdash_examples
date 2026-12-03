from tethysapp.tethysdash.plugin_helpers import (
    LayerConfigurationBuilder,
    TethysDashPlugin,
)

LAYER_NAME = "RFC Max Forecast"
# The service sublayer the popup settings below apply to. Popup settings are
# keyed by sublayer name: an ESRI map service's own layer names, or the layer's
# name for a single-layer source such as GeoJSON.
SUBLAYER = "Max Status - Forecast Trend"
# Note: when every popup setting names a single sublayer, as here, the layer
# editor currently files them under the layer's name ("RFC Max Forecast")
# instead, where the map does not find them for this service's features.
# Check them on the layer editor's Attributes tab after loading the template.


class MapLayerExample(TethysDashPlugin):
    """Example of the ``map_layer`` visualization: a layer template.

    A ``map_layer`` plugin is offered as a template when an author adds a layer
    to a map; its result fills in the layer editor, and the author can change
    anything before saving. It returns one layer: ``{"configuration": {...},
    "legend", "attributeAliases", "attributeVariables",
    "omittedPopupAttributes", "tablePopupType", ...}``.

    ``LayerConfigurationBuilder`` builds that shape and checks the source's
    required properties. For a layer whose data is fetched each time the map
    renders, see dynamic_map_layer_example.py.
    """

    name = "map_layer_example"
    args = {}
    group = "Example"
    label = "Map Layer Template Example"
    type = "map_layer"
    tags = ["example", "map", "map_layer"]
    description = "An example plugin for the map layer template"

    def run(self):
        """
        Return map layer configuration
        """
        builder = LayerConfigurationBuilder(LAYER_NAME, "ESRI Image and Map Service")
        # builder.get_available_source_properties() lists the required and
        # optional properties for the source type.
        builder.set_source_properties(
            url="https://maps.water.noaa.gov/server/rest/services/rfc/rfc_max_forecast/MapServer",  # noqa: E501
            attributions="National Water Center",
            params={"LAYERS": "show:0"},
        )
        builder.set_opacity(0.5)
        builder.set_layer_visibility(True)

        for level in ("record", "major", "moderate", "minor", "action"):
            builder.add_attribute_alias(
                f"{level}_threshold", f"{level.capitalize()} Threshold", SUBLAYER
            )
        # Clicking a feature sets the "LID" variable input to its nws_lid.
        builder.add_attribute_variable("nws_lid", "LID", SUBLAYER)
        builder.omit_popup_attribute("geom", SUBLAYER)
        builder.omit_popup_attribute("oid", SUBLAYER)

        builder.set_legend(
            {
                "title": "Max Forecast Status",
                "items": [
                    {"label": "Major Flood", "color": "#cc33ff", "symbol": "circle"},
                    {"label": "Moderate Flood", "color": "#ff0000", "symbol": "circle"},
                    {"label": "Minor Flood", "color": "#ff9900", "symbol": "circle"},
                    {"label": "Action", "color": "#ffff00", "symbol": "circle"},
                    {"label": "No Flood", "color": "#00ff00", "symbol": "circle"},
                ],
            }
        )

        layer = builder.build()
        # What a feature shows: "click" (the default) opens the attribute table
        # on click, "hover" shows a tooltip, "both" does both and "none" neither.
        layer["tablePopupType"] = "click"
        return layer
