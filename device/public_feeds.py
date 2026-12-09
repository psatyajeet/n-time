"""Key-free station feeds shared by CircuitPython and the laptop."""

import json

BIKE_BASE = "https://gbfs.lyft.com/gbfs/1.1/bay/en/"
SUBWAY_BASE = "https://subwayinfo.nyc/api/"


def status_url(config):
    if config["source"] == "bikes":
        return BIKE_BASE + "station_status.json"
    return SUBWAY_BASE + "arrivals?station_id=" + config["station"] + "&line=" + config["line"]


def bike_station(chunks, station_id, tick=lambda: None):
    return bike_stations(chunks, [station_id], tick)[0]


def bike_stations(chunks, station_ids, tick=lambda: None, partial=False):
    """Stream GBFS station objects. The citywide response exceeds the M4 heap."""
    marker = b'"stations"'
    prefix = b""
    started = quoted = escaped = False
    depth = 0
    record = bytearray()
    pending = {station_id.encode(): station_id for station_id in station_ids}
    found = {}
    for chunk in chunks:
        tick()
        if not started:
            prefix += chunk
            index = prefix.find(marker)
            if index < 0:
                prefix = prefix[-len(marker):]
                continue
            index = prefix.find(b"[", index + len(marker))
            if index < 0:
                continue
            chunk = prefix[index + 1:]
            prefix = b""
            started = True
        for byte in chunk:
            if not depth:
                if byte == 93:
                    if partial:
                        return [found.get(key) for key in station_ids]
                    raise ValueError("Station missing from Lyft feed")
                if byte != 123:
                    continue
            record.append(byte)
            if len(record) > 8192:
                raise ValueError("Oversized Lyft station record")
            if escaped:
                escaped = False
            elif quoted and byte == 92:
                escaped = True
            elif byte == 34:
                quoted = not quoted
            elif not quoted:
                if byte == 123:
                    depth += 1
                elif byte == 125:
                    depth -= 1
                    if not depth:
                        raw = bytes(record)
                        if any(needle in raw for needle in pending):
                            station = json.loads(raw.decode())
                            station_id = station["station_id"]
                            if station_id.encode() in pending:
                                found[station_id] = station
                                del pending[station_id.encode()]
                                if not pending:
                                    return [found[key] for key in station_ids]
                        record = bytearray()
    raise ValueError("Incomplete Lyft bike feed")


def public_values(config, payload, parse_time):
    if config["source"] == "bikes":
        values = []
        for flag, count in (("is_renting", "num_bikes_available"),
                            ("is_returning", "num_docks_available")):
            if payload["is_installed"] and payload[flag]:
                count_value = payload[count]
                if type(count_value) is not int or count_value < 0:
                    raise ValueError("Invalid station count")
                values.append(count_value)
            else:
                values.append(None)
        return values
    if payload["stationId"] != config["station"]:
        raise ValueError("Unexpected subway station")
    updated = parse_time(payload["lastUpdated"])
    rows = [[], []]
    for arrival in payload["arrivals"]:
        if arrival["line"] == config["line"] and arrival["direction"] in ("N", "S"):
            seconds = parse_time(arrival["arrivalTime"]) - updated
            if seconds >= -30:
                rows[0 if arrival["direction"] == "N" else 1].append(seconds)
    return [sorted(row)[:3] for row in rows]


def ebike_counts(stations):
    counts = []
    for station in stations:
        count = station.get("num_ebikes_available")
        usable = station["is_installed"] and station["is_renting"]
        counts.append(count if usable and type(count) is int and count >= 0 else None)
    return counts
