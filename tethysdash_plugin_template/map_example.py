from tethysapp.tethysdash.plugin_helpers import TethysDashPlugin

LAYER_NAME = "RFC Max Forecast"


class MapExample(TethysDashPlugin):
    """Example of the ``map`` visualization: a whole map, built by the plugin.

    ``run()`` returns ``{"baseMap", "layers", "map_extent", "layerControl"}``.
    Each entry in ``layers`` has the same shape a ``map_layer`` plugin returns
    (see map_layer_example.py), so ``LayerConfigurationBuilder(...).build()``
    output can go straight in.
    """

    name = "map_example"
    args = {}
    group = "Example"
    label = "Map Example"
    type = "map"
    tags = [
        "example",
        "map",
    ]
    description = "An example plugin for the map visualization"

    def run(self):

        return {
            "baseMap": "https://server.arcgisonline.com/arcgis/rest/services/Canvas/World_Light_Gray_Base/MapServer",  # noqa: E501
            "layers": [
                {
                    "configuration": {
                        "type": "ImageLayer",
                        "props": {
                            "name": LAYER_NAME,
                            "source": {
                                "type": "ESRI Image and Map Service",
                                "props": {
                                    "url": "https://maps.water.noaa.gov/server/rest/services/rfc/rfc_max_forecast/MapServer"  # noqa: E501
                                },
                            },
                        },
                    },
                    # Clicking a feature of the "Max Status - Forecast Trend"
                    # sublayer sets the "Location" variable input to its nws_lid.
                    "attributeVariables": {
                        "Max Status - Forecast Trend": {"nws_lid": "Location"}
                    },
                    "legend": {
                        "title": "Max Forecast Status",
                        "items": [
                            {
                                "label": "Major Flood",
                                "color": "#cc33ff",
                                "symbol": "circle",
                            },
                            {
                                "label": "Moderate Flood",
                                "color": "#ff0000",
                                "symbol": "circle",
                            },
                            {
                                "label": "Minor Flood",
                                "color": "#ff9900",
                                "symbol": "circle",
                            },
                            {
                                "label": "Action",
                                "color": "#ffff00",
                                "symbol": "circle",
                            },
                            {
                                "label": "No Flood",
                                "color": "#00ff00",
                                "symbol": "circle",
                            },
                        ],
                    },
                },
            ],
            # The opening view, in EPSG:3857 (web mercator) coordinates: either
            # "x,y,zoom" or "min x,min y,max x,max y". Add "viewGroup": "<name>"
            # to pan and zoom this map together with the dashboard's other maps
            # in the same view group.
            "map_extent": {"extent": "-10686671.12,4721671.57,4.5"},
            "layerControl": True,
        }
