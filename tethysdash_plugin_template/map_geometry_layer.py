from tethysapp.tethysdash.plugin_helpers import (
    LayerConfigurationBuilder,
    TethysDashPlugin,
)

LAYER_NAME = "Population Density Per KM2"

# Fill colors by density, lowest first. Rules are applied in order, so each
# later rule a feature matches overrides the ones before it.
DENSITY_CLASSES = [
    ("200", "#deebf7"),
    ("500", "#9ecae1"),
    ("1000", "#6a51a3"),
    ("3000", "#dd1c77"),
    ("10000", "#980043"),
]


class MapGeometryLayerExample(TethysDashPlugin):
    """The map layer that goes with map_geometry.py.

    Census blocks colored by population density, from an ESRI Feature Service.
    Draw a polygon on the map to chart the blocks it covers.
    """

    name = "map_geometry_layer_example"
    args = {}
    group = "Example"
    label = "Map Geometry Example Layer"
    type = "map_layer"
    tags = ["example", "map", "map_layer"]
    description = "A layer for the map geometry example plugin"

    def run(self):
        """
        Return map layer configuration
        """
        builder = LayerConfigurationBuilder(LAYER_NAME, "ESRI Feature Service")
        builder.set_source_properties(
            url="https://p3eplmys2rvchkjx.svcs.arcgis.com/P3ePLMYs2RVChkJx/arcgis/rest/services/USA_Census_2020_DHC_Total_Population/FeatureServer",  # noqa: E501
            layer="3",
        )
        # The blocks are only drawn from zoom level 9 in, where there are few
        # enough of them to load quickly.
        builder.set_min_zoom(9)
        # Highest threshold first, so later (lower) rules override it and each
        # block takes the color of the smallest bound at or above its density.
        builder.set_style(
            {
                "rules": [
                    {
                        "geometryType": "polygon",
                        "conditionField": "P001_calc_pctPopDensity",
                        "conditionType": "<=",
                        "conditionValue": bound,
                        "fill": color,
                        "name": f"lte {bound}",
                    }
                    for bound, color in reversed(DENSITY_CLASSES)
                ],
                "default": {},
            }
        )
        # "default" builds the legend from the layer's style.
        builder.set_legend("default")

        layer = builder.build()
        layer["tablePopupType"] = "click"
        return layer
