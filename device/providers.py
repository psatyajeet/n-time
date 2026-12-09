"""Provider registry shared by the editor, laptop and CircuitPython.

A reader returns one value per requested row, in order. Arrival values are
seconds remaining at fetch time. Counts are integers or None when unavailable.
"""

try:
    from .board_config import query_value
    from .muni_logic import parse_iso_seconds, parse_remaining_seconds
    from .public_feeds import BIKE_BASE, bike_stations, ebike_counts, public_values, status_url
except (ImportError, ValueError):
    from board_config import query_value
    from muni_logic import parse_iso_seconds, parse_remaining_seconds
    from public_feeds import BIKE_BASE, bike_stations, ebike_counts, public_values, status_url


def muni_url(row, token):
    return (
        "https://api.511.org/transit/StopMonitoring?api_key="
        + query_value(token)
        + "&agency="
        + query_value(row["agency"])
        + "&stopCode="
        + query_value(row["station"])
        + "&format=json"
    )


def read_muni(response, rows, tick):
    payload = response.json()
    return [parse_remaining_seconds(payload, row["line"]) for row in rows]


def read_subway(response, rows, tick):
    pair = public_values(rows[0], response.json(), parse_iso_seconds)
    return [pair[0 if row["direction"] == "N" else 1] for row in rows]


def read_bikes(response, rows, tick):
    records = bike_stations(
        response.iter_content(1024), [row["station"] for row in rows], tick, partial=True
    )
    result = []
    for row, station in zip(rows, records):
        if station is None:
            result.append(None)
        elif row["metric"] == "ebikes":
            result.append(ebike_counts([station])[0])
        else:
            pair = public_values({"source": "bikes"}, station, parse_iso_seconds)
            result.append(pair[1 if row["metric"] == "docks" else 0])
    return result


# Only "editor" is serialized into the standalone HTML. URLs and credentials
# stay on the host. Group keys describe the scope of one network response.
PROVIDERS = {
    "muni": {
        "editor": {
            "name": "Muni",
            "catalog": "muni",
            "route": True,
            "metrics": {"arrivals": "Arrivals"},
        },
        "group": ("agency", "station"),
        "interval": 75,
        "shared_quota": True,
        "token": "TRANSIT_511_TOKEN",
        "url": muni_url,
        "read": read_muni,
    },
    "subway": {
        "editor": {
            "name": "NYC subway",
            "catalog": "subway",
            "route": True,
            "directions": ["N", "S"],
            "directionNames": {"N": "Northbound", "S": "Southbound"},
            "metrics": {"arrivals": "Arrivals"},
        },
        "group": ("station", "line"),
        "interval": 60,
        "url": lambda row, token: status_url(row),
        "read": read_subway,
    },
    "lyft": {
        "editor": {
            "name": "Lyft",
            "catalog": "bikes",
            "metrics": {
                "ebikes": "Available e-bikes",
                "bikes": "Available bikes",
                "docks": "Open docks",
            },
        },
        "group": (),
        "interval": 60,
        "url": lambda row, token: BIKE_BASE + "station_status.json",
        "read": read_bikes,
    },
}


def fetch_group(session, token, rows, tick=lambda: None, timeout=5):
    provider = PROVIDERS[rows[0]["source"]]
    url = provider["url"](rows[0], token if provider.get("token") else None)
    response = session.get(
        url,
        headers={
            "Accept-Encoding": "identity",
            "User-Agent": "N-Time/1.0 (+https://github.com/psatyajeet/n-time)",
        },
        timeout=timeout,
    )
    try:
        if response.status_code != 200:
            raise RuntimeError("HTTP " + str(response.status_code))
        values = provider["read"](response, rows, tick)
        if len(values) != len(rows):
            raise ValueError("Provider returned the wrong number of readings")
        return values
    finally:
        response.close()
