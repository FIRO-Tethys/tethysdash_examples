from datetime import datetime, timedelta, timezone
from io import StringIO
import json
import math
import os

import pandas as pd
import requests
from tethysapp.tethysdash.exceptions import VisualizationError
from tethysapp.tethysdash.plugin_helpers import TethysDashPlugin

script_dir = os.path.dirname(os.path.abspath(__file__))
extents_path = os.path.join(script_dir, "country_extents.json")
with open(extents_path) as f:
    COUNTRY_EXTENTS = json.load(f)

# The radius of the sphere Web Mercator (EPSG:3857) is drawn on, in meters.
WEB_MERCATOR_RADIUS = 6378137


def mercator_to_lon_lat(x, y):
    """Convert a Web Mercator point, in meters, to degrees of lon and lat."""
    lon = math.degrees(x / WEB_MERCATOR_RADIUS)
    lat = math.degrees(2 * math.atan(math.exp(y / WEB_MERCATOR_RADIUS)) - math.pi / 2)
    return max(-180.0, min(180.0, lon)), max(-90.0, min(90.0, lat))


class Map(TethysDashPlugin):
    """Active fires from NASA FIRMS in and around a country, on a map.

    FIRMS no longer answers requests by country, so the plugin asks for the
    fires in the country's bounding box, which takes in some of its
    neighbors. A country that crosses the date line has a box that spans the
    globe. FIRMS takes 1 to 5 days for such a request, counted forward from
    the date it is given, so the plugin starts the request early enough to
    end on the chosen date.

    ``firms_map_key`` is a secret arg: the dashboard author enters their FIRMS
    map key (free from https://firms.modaps.eosdis.nasa.gov/api/map_key/) once
    in the tile editor. TethysDash stores it encrypted, never saves it in the
    dashboard or sends it to the browser, and hands it to the plugin as a
    string. Viewers of the dashboard never see it.
    """

    name = "wildfire_visualizer_map"
    args = {
        "satellite": [
            {"label": "MODIS (URT+NRT)", "value": "MODIS_NRT"},
            {"label": "VIIRS NOAA-20 (URT+NRT)", "value": "VIIRS_NOAA20_NRT"},
            {"label": "VIIRS NOAA-21 (URT+NRT)", "value": "VIIRS_NOAA21_NRT"},
            {"label": "LANDSAT (NRT) [US/Canada Only]", "value": "LANDSAT_NRT"},
        ],
        "days": [str(i) for i in range(1, 6)],
        "date": "date",
        "color_code": ["Confidence", "Fire Radiative Power (FRP)"],
        "country": [
            {"label": name, "value": data["code"]}
            for name, data in COUNTRY_EXTENTS.items()
        ],
        "firms_map_key": "secret",
    }
    tags = ["wildfire", "fire", "map"]
    description = "Active fires detected by satellite, from NASA FIRMS"
    group = "Wildfire Visualizer"
    label = "Map"
    type = "map"

    def run(self):
        # Args bound to variable inputs take whatever values a viewer's request
        # sends, and these go into the FIRMS URL, so check them first.
        satellites = [option["value"] for option in self.args["satellite"]]
        if self.satellite not in satellites or self.days not in self.args["days"]:
            raise VisualizationError("Unknown satellite or number of days.")
        extent = self.get_box_by_code()

        # The "Latest" date preset arrives as the string "latest"; every other
        # date arrives parsed into a datetime.
        if self.date == "latest":
            end_date = datetime.now(timezone.utc)
        else:
            end_date = self.date
        # FIRMS returns the days from the date it is given onward, so start
        # early enough that the last day is the chosen date.
        start_date = end_date - timedelta(days=int(self.days) - 1)
        formatted_date = start_date.strftime("%Y-%m-%d")
        self.send_update("Requesting active fires from NASA FIRMS")
        raw_data = self.fetch_api_data(self.firms_map_key, date=formatted_date)
        geojson_data, legend = self.convert_api_to_geojson(raw_data)

        wildfire_layer = {
            "configuration": {
                "type": "VectorLayer",
                "props": {
                    "name": "Wildfires",
                    "source": {
                        "type": "GeoJSON",
                        "props": {},
                        "geojson": geojson_data,
                    },
                },
                "style": {
                    "version": 8,
                    "sources": {"Wildfires": {"type": "geojson"}},
                    "layers": [
                        {
                            "id": "confidence-frp-style",
                            "type": "circle",
                            "source": "Wildfires",
                            "filter": ["==", "$type", "Point"],
                            "paint": {
                                "circle-radius": 8,
                                "circle-color": [
                                    "match",
                                    ["get", "color"],
                                    "#cccccc",
                                    "#cccccc",
                                    "#1f77b4",
                                    "#1f77b4",
                                    "#ff7f0e",
                                    "#ff7f0e",
                                    "#d62728",
                                    "#d62728",
                                    "#33a02c",
                                    "#33a02c",
                                    "#999999",
                                ],
                                "circle-stroke-width": 2,
                                "circle-stroke-color": "#FFFFFF",
                            },
                        }
                    ],
                },
            },
        }

        if legend:
            wildfire_layer["legend"] = {
                "items": [
                    {
                        "color": color,
                        "label": label,
                        "symbol": "circle",
                    }
                    for label, color in legend["legend_data"].items()
                ],
                "title": legend["title"],
            }

        return {
            "baseMap": "https://server.arcgisonline.com/arcgis/rest/services/World_Topo_Map/MapServer",
            "layers": [wildfire_layer],
            "map_extent": {"extent": extent},
            "layerControl": True,
        }

    def get_country_box(self):
        """The country's bounding box, in Web Mercator meters."""
        for info in COUNTRY_EXTENTS.values():
            if info["code"] == self.country:
                return info["box"]
        raise VisualizationError(f"Unknown country code: {self.country}")

    def get_box_by_code(self):
        return ",".join(str(x) for x in self.get_country_box())

    def get_firms_area(self):
        """The country's box as FIRMS takes it: west,south,east,north in degrees."""
        min_x, min_y, max_x, max_y = self.get_country_box()
        west, south = mercator_to_lon_lat(min_x, min_y)
        east, north = mercator_to_lon_lat(max_x, max_y)
        return ",".join(f"{value:.4f}" for value in (west, south, east, north))

    def fetch_api_data(self, map_key, date):
        # The map key is part of the URL, so neither the URL nor an exception
        # that quotes it goes into the error a dashboard shows.
        url = f"https://firms.modaps.eosdis.nasa.gov/api/area/csv/{map_key}/{self.satellite}/{self.get_firms_area()}/{self.days}/{date}"  # noqa: E501
        try:
            response = requests.get(url, timeout=30)
        except requests.RequestException:
            raise VisualizationError(
                "Could not reach NASA FIRMS. Try again later."
            ) from None
        if not response.ok:
            # FIRMS says why in a short line of text, such as "Invalid MAP_KEY."
            # TethysDash removes the key from any error it shows, should FIRMS
            # ever quote it.
            reason = " ".join(response.text.split())[:200]
            if not reason or reason.startswith("<"):
                reason = "Check the FIRMS map key and the other settings."
            raise VisualizationError(
                f"NASA FIRMS refused the request (HTTP {response.status_code}): "
                f"{reason}"
            )
        return response.text

    def convert_api_to_geojson(self, data):
        df = pd.read_csv(StringIO(data)) if data.strip() else pd.DataFrame()
        if not {"latitude", "longitude"} <= set(df.columns):
            raise VisualizationError(
                "NASA FIRMS sent back no fire data to show. Check the FIRMS map key."
            )

        has_no_data_color = False

        geojson = {
            "type": "FeatureCollection",
            "crs": {
                "type": "name",
                "properties": {
                    "name": "EPSG:4326"  # Use 4326 for latitude/longitude; 3857 is for projected meters
                },
            },
        }
        legend = {}
        features = []

        for _, row in df.iterrows():
            wildfire = {
                "type": "Feature",
                "properties": self.format_wildfire_metadata(row),
                "geometry": {
                    "type": "Point",
                    "coordinates": [row.get("longitude"), row.get("latitude")],
                },
            }

            if self.color_code == "Confidence":
                wildfire["properties"]["color"] = self.get_color_from_confidence(
                    row.get("confidence")
                )
                if isinstance(row.get("confidence"), str):
                    type_of_confidence = "string"
                else:
                    type_of_confidence = "numeric"

            elif self.color_code == "Fire Radiative Power (FRP)":
                wildfire["properties"]["color"] = self.get_color_from_frp(
                    row.get("frp")
                )

            if wildfire["properties"]["color"] == "#cccccc":
                has_no_data_color = True

            features.append(wildfire)

        if features:
            legend_data_options = {
                "Confidence": {
                    "string": {
                        "Low": "#1f77b4",
                        "Nominal": "#ff7f0e",
                        "High": "#d62728",
                    },
                    "numeric": {"<30": "#1f77b4", "<80": "#ff7f0e", ">=80": "#d62728"},
                },
                "Fire Radiative Power (FRP)": {
                    "<10": "#33a02c",
                    "<30": "#1f77b4",
                    "<50": "#ff7f0e",
                    ">=50": "#d62728",
                },
            }

            if self.color_code == "Confidence":
                legend_data = legend_data_options[self.color_code][type_of_confidence]
            else:
                legend_data = legend_data_options[self.color_code]

            if has_no_data_color:
                legend_data["N/A"] = "#cccccc"

            legend_title = self.color_code
            legend = {
                "title": legend_title,
                "legend_data": legend_data,
            }

        geojson["features"] = features
        return geojson, legend

    def format_wildfire_metadata(self, data):
        metadata = {}
        if data.get("acq_date") is not None:
            metadata["Acquisition Date"] = data.get("acq_date")
        if data.get("acq_time") is not None:
            acq_time = str(data.get("acq_time"))
            acq_time = acq_time[:-2] + ":" + acq_time[-2:]
            metadata["Acquisition Time"] = acq_time
        if data.get("satellite") is not None:
            metadata["Satellite"] = data.get("satellite")
        if data.get("instrument") is not None:
            metadata["Instrument"] = data.get("instrument")
        if data.get("confidence") is not None:
            if isinstance(data.get("confidence"), str):
                confidence = str(data.get("confidence")).lower()
                if confidence == "l":
                    metadata["Confidence"] = "Low"
                elif confidence == "n":
                    metadata["Confidence"] = "Nominal"
                elif confidence == "h":
                    metadata["Confidence"] = "High"
            else:
                confidence = data.get("confidence")
                metadata["Confidence"] = confidence
        if data.get("frp") is not None:
            metadata["Fire Radiative Power (FRP)"] = data.get("frp")
        if data.get("bright_ti4") is not None:
            metadata["Brightness Temperatrue I4"] = data.get("bright_ti4")
        if data.get("bright_ti5") is not None:
            metadata["Brightness Temperature I5"] = data.get("bright_ti5")
        if data.get("scan") is not None:
            metadata["Scan"] = data.get("scan")
        if data.get("track") is not None:
            metadata["Track"] = data.get("track")
        if data.get("version") is not None:
            metadata["Version"] = data.get("version")
        if data.get("daynight") is not None:
            if data.get("daynight").lower() == "d":
                metadata["Day/Night"] = "Day"
            elif data.get("daynight").lower() == "n":
                metadata["Day/Night"] = "Night"

        return metadata

    def get_color_from_confidence(self, confidence):
        if pd.isna(confidence):
            return "#cccccc"

        if isinstance(confidence, str):
            confidence = confidence.lower()
            if confidence == "l":
                return "#1f77b4"
            elif confidence == "n":
                return "#ff7f0e"
            elif confidence == "h":
                return "#d62728"

        elif isinstance(confidence, (int, float)):
            if confidence < 30:
                return "#1f77b4"
            elif confidence < 80:
                return "#ff7f0e"
            else:
                return "#d62728"

        return "#cccccc"

    def get_color_from_frp(self, frp):
        if pd.isna(frp):
            return "#cccccc"
        elif frp < 10:
            return "#33a02c"
        elif frp < 30:
            return "#1f77b4"
        elif frp < 50:
            return "#ff7f0e"
        else:
            return "#d62728"
