import json
import os
from datetime import datetime

from sodapy import Socrata

script_dir = os.path.dirname(os.path.abspath(__file__))
extents_path = os.path.join(script_dir, "borough_extents.json")


def load_borough_extents():
    """Each borough's opening map view, as "x,y,zoom" in EPSG:3857."""
    with open(extents_path) as f:
        return json.load(f)


def resolve_date(value):
    """A date arg as a datetime.

    TethysDash parses "date" args into datetimes, except the "Latest" preset,
    which arrives as the string "latest". Here it means today.
    """
    return datetime.now() if value == "latest" else value


def run_query(borough, start_date, end_date):
    """Run a query to get car theft data for the specified borough and date range.

    Args:
        borough (str): The borough name, e.g. "Bronx".
        start_date (datetime): The first day of the range.
        end_date (datetime): The last day of the range.
    """
    client = Socrata("data.cityofnewyork.us", None)

    # Format the dates for the query
    start_date = start_date.strftime("%Y-%m-%d")
    end_date = end_date.strftime("%Y-%m-%d")

    # Container to hold all results that the API returns
    all_results = []
    # Form the where clause for the query to filter by borough and date range
    where_clause = f"boro_nm='{borough.upper()}' AND cmplnt_fr_dt BETWEEN '{start_date}' AND '{end_date}'"  # noqa: E501

    # Initial offset for the API query
    offset = 0
    while True:
        # Get the next 2000 results
        api_response = client.get(
            "a9pz-ixz5", limit=2000, offset=offset, where=where_clause
        )
        # Break if no more results are returned
        if not api_response:
            break
        # Add the results to the container
        all_results.extend(api_response)
        # Increment the offset to get the next 2000 results
        offset += 2000

    # Format the results for a JSON response
    results = {"results": []}
    for result in all_results:
        results["results"].append(
            {
                "borough": result["boro_nm"].capitalize(),
                "time": result["cmplnt_fr_tm"],
                "date": datetime.strptime(
                    result["cmplnt_fr_dt"].split("T")[0], "%Y-%m-%d"
                ).strftime("%m/%d/%Y"),
                "latitude": result["latitude"],
                "longitude": result["longitude"],
            }
        )

    return results
