"""Laptop station discovery and snapshots for the public feeds."""

import json
from http.client import HTTPException
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from device.public_feeds import BIKE_BASE, SUBWAY_BASE, bike_station, public_values, status_url
from device.muni_logic import parse_iso_seconds
from .api import ApiError


def request(url):
    return Request(url, headers={"User-Agent": "N-Time/1.0 (+https://github.com/psatyajeet/n-time)",
                                 "Accept": "application/json"})


def stations(source, query=""):
    url = BIKE_BASE + "station_information.json" if source == "bikes" else SUBWAY_BASE + "stations?" + urlencode({"query": query, "limit": 25})
    try:
        with urlopen(request(url), timeout=15) as response:
            data = json.load(response)
        if source == "bikes":
            return [(row["name"], row["station_id"], []) for row in data["data"]["stations"]]
        return [(row["name"] + " · " + row["borough"], row["id"], row["lines"]) for row in data]
    except (ValueError, KeyError, OSError, HTTPException) as error:
        raise ApiError("Could not load station directory: " + str(error)) from error


def snapshot(config):
    try:
        with urlopen(request(status_url(config)), timeout=config.get("timeout_seconds", 15)) as response:
            if config["source"] == "bikes":
                payload = bike_station(iter(lambda: response.read(2048), b""), config["station"])
            else:
                payload = json.load(response)
        return payload, public_values(config, payload, parse_iso_seconds)
    except (ValueError, KeyError, TypeError, OSError, HTTPException) as error:
        raise ApiError("Could not read station status: " + str(error)) from error
