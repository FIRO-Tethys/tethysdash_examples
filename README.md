# TethysDash Examples

Example plugins and dashboards for [TethysDash](https://github.com/FIRO-Tethys/tethysdash).
Each plugin in `tethysdash_plugin_template/` shows one visualization type or
feature and can be copied as the starting point for your own.

## Installation

Install into the same environment as TethysDash, then restart the portal so the
plugins are discovered:

```bash
pip install -e .
```

Plugins are registered as Intake drivers in `pyproject.toml`
(`[project.entry-points."intake.drivers"]`). Add an entry for every new plugin.
A saved dashboard refers to a plugin by its entry point name, and a variable
input to a plugin arg's options by "Group: Label - Arg", so renaming an entry
point, or a plugin's `group`, `label` or args, breaks the dashboards that use
it.

## Writing a plugin

A plugin subclasses `TethysDashPlugin`, sets `name`, `group`, `label`, `type`
and `args`, and implements `run()`, which returns the data in the shape its
`type` expects. Each arg is available as an attribute (`self.my_arg`).

- `self.send_update("message", percentage_complete)` shows progress in the tile
  while the plugin runs.
- Raise `tethysapp.tethysdash.exceptions.VisualizationError` with a message to
  show it in the tile. From `run()`, any other exception shows only a generic
  failure. From a dynamic layer's `fetch_features()` or `fetch_source()` the
  text of every exception is shown, so catch library errors there (a request
  error quotes its URL) and raise a `VisualizationError` of your own.
- Set `restricted = True` to limit the plugin to the users and groups granted
  it in TethysDash's visualization permissions.

## Plugin examples by visualization type

| Type | File | Shows |
| --- | --- | --- |
| `plotly` | `plot_example.py` | A plotly express figure from a dropdown arg |
| `plotly` | `plot_subplots_example.py` | `toggle_subplots` and `min_plot_height` beside the figure |
| `plotly` | `machine_learning.py` | A scikit-learn model fit, plotted |
| `plotly` | `map_geometry.py` | A chart of an area drawn on a map (drawing variable input) |
| `table` | `table_example.py` | Rows as a list of dicts |
| `table` | `arg_types_example.py` | The common arg types, and what each one arrives as in Python |
| `card` | `card_example.py` | Statistics with colors and icons |
| `text` | `text_example.py` | HTML text |
| `image` | `image_example.py` | A single image URL |
| `imageCollection` | `image_collection_example.py` | A grid of image URLs |
| `variable_input` | `variable_input_example.py` | A dropdown variable input with plugin-supplied options |
| `map` | `map_example.py` | A whole map: base map, layers, legend, opening extent |
| `map_layer` | `map_layer_example.py` | A layer template built with `LayerConfigurationBuilder` |
| `map_layer` | `map_geometry_layer.py` | A feature service layer with rule-based styling |
| `map_layer` (dynamic) | `dynamic_map_layer_example.py` | GeoJSON fetched each time the map renders (`fetch_features`) |
| `map_layer` (dynamic) | `dynamic_raster_layer_example.py` | A GeoTIFF chosen each time the map renders (`fetch_source`) |

`custom` plugins load a React component through Module Federation; see
[tethysdash_custom_visualization_example](https://github.com/FIRO-Tethys/tethysdash_custom_visualization_example).

### Args

`arg_types_example.py` covers the common kinds: `"text"`, `"number"`, `"checkbox"`,
`"date"` (parsed into a `datetime`, except the "Latest" preset, which arrives as
`"latest"`), dropdowns (a list of values or of `{"label", "value"}` dicts),
dropdowns whose options bring their own args (`sub_args`, read with
`get_arg("parent.child")`), `optional_args`, and `"secret"` args for
credentials. Any arg but a secret can be bound to a dashboard variable input
with `${Variable Name}`, and then takes whatever value a viewer's request
sends, so check values that go into a query or URL.

### Dynamic map layers

A `map_layer` plugin with `dynamic_map_layer = True` fetches its data when the
map renders, and again when a variable input in its args changes. It is listed
under "Dynamic Map Layers" in the layer editor's source type. `run()` returns
the layer's starting style, legend and popups, which the editor loads once every
arg has a value (or when the author presses "Fetch defaults"); from there they
are the author's to change. Then:

- `dynamic_map_layer_source = "GeoJSON"` (the default): override
  `fetch_features()` to return a FeatureCollection with a `crs`.
- `dynamic_map_layer_source = "GeoTIFF"`: override `fetch_source()` to return
  `geotiff_source(url)`. The browser reads the file itself, so it must be a
  Cloud Optimized GeoTIFF served with CORS and HTTP range requests.

In `run()`, `set_plugin_source()` marks the layer as dynamic; give it the
plugin's entry point name and no args (the editor saves the author's own). Never
pass it `self.received_args`, which holds the value of any secret arg.

## Example dashboards

`dashboard_examples/` holds dashboards to import into TethysDash. Each one runs
on a fresh TethysDash with this package installed, and needs no plugins from
anywhere else.

- **River Forecast Viewer**: uses no plugins at all. Click a river gauge on the
  NOAA RFC maximum forecast map to see its flood stages, its forecast
  hydrograph and its HEFS ensemble forecast. HEFS forecasts are published for
  only some gauges.
- **Dynamic Map Layers**: the two dynamic map layer examples, one per tab.
  The Earthquakes tab fetches earthquakes for the chosen dates and minimum
  magnitude, and clicking one shows its details. The Sentinel-2 tab shows the
  least cloudy Sentinel-2 image of the chosen area in the 30 days up to the
  chosen date.
- **NYC Car Theft Stats Viewer** and **Wildfire Visualizer**: built on the full
  examples below.

## Full examples

`plugin_examples/` holds plugins built for complete dashboards, which are in
`dashboard_examples/`.

- **NYC Car Theft Stats Viewer** (`nyc_car_theft/`): a map and chart from NYC
  Open Data. The data covers the current year only, so set the dashboard's
  dates within it.
- **Wildfire Visualizer** (`wildfire_visualizer/`): active fires from NASA
  FIRMS. It needs a free
  [FIRMS map key](https://firms.modaps.eosdis.nasa.gov/api/map_key/), entered
  in the map tile's `firms_map_key` setting after importing the dashboard. It
  is a secret arg, so it is stored encrypted and never shown to the dashboard's
  viewers.
- **GeoGLOWS Forecast Plot** (`tutorials/geoglows_plot.py`): the plugin built
  in the GeoGLOWS tutorial.
