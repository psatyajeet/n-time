"""Load finalized editor exports while keeping credentials in settings.toml."""

import json

try:
    from .board_config import load_board_config
    from .board_layout import BIKE_FIELDS, validate_layout
    from .row_sources import row_config
except (ImportError, ValueError):
    from board_config import load_board_config
    from board_layout import BIKE_FIELDS, validate_layout
    from row_sources import row_config


MUNI_FIELDS = ("muniLabel", "muniValue", "muniFollow")


def load_design(getenv, path=None):
    """An explicit preview file is required. Firmware can boot from settings alone."""
    try:
        with open(path or "layout.json") as source:
            doc = json.load(source)
    except OSError:
        if path is not None:
            raise
        return runtime_board(load_board_config(getenv))
    return runtime_board(design_config(doc, getenv))


def design_config(doc, getenv):
    """Resolve settings for installation while preserving the original on-disk format."""
    if not isinstance(doc, dict):
        raise ValueError("Expected a board design")
    if doc.get("version") == 2:
        return row_config(doc, getenv, validate_layout)
    if "version" not in doc:
        config = load_board_config(getenv)
        config["fields"] = validate_layout(doc)
        return config
    if doc["version"] != 1:
        raise ValueError("Unsupported board design")
    feed = doc["feed"]
    source = feed["source"]
    if source not in ("configured", "subway", "ebikes"):
        raise ValueError("Unknown source")
    bikes = doc["bikes"]
    if not isinstance(bikes, list) or len(bikes) not in (0, 2):
        raise ValueError("Choose two bike stations")
    for station in bikes:
        if not station["id"] or not station["label"] or len(station["label"]) > 4:
            raise ValueError("Invalid bike station")
    if bikes and bikes[0]["id"] == bikes[1]["id"]:
        raise ValueError("Choose distinct stations")
    override = {}
    if source == "subway":
        override.update(
            BOARD_SOURCE="subway",
            BOARD_STATION=feed["station"],
            BOARD_LINE=feed["line"],
            BOARD_BADGE=feed["line"],
            BOARD_TITLE="SUBWAY",
            BOARD_ROW1_LABEL="N",
            BOARD_ROW2_LABEL="S",
            BOARD_POLL_SECONDS=60,
        )
    if source == "ebikes":
        if not bikes:
            raise ValueError("Missing e-bike stations")
        override.update(
            BOARD_SOURCE="bikes",
            BOARD_STATION=bikes[0]["id"],
            BOARD_BADGE="SF",
            BOARD_TITLE="E-BIKES",
            BOARD_ROW1_LABEL=bikes[0]["label"],
            BOARD_ROW2_LABEL=bikes[1]["label"],
            BOARD_POLL_SECONDS=60,
        )
    config = load_board_config(lambda key: override[key] if key in override else getenv(key))
    overlay = bikes and source != "ebikes"
    extra = BIKE_FIELDS if overlay else ()
    if "muni" in feed:
        stop = feed["muni"]
        if config["source"] != "511" or bikes:
            raise ValueError("The extra Muni stop requires a 511 board")
        if not (stop["id"].isdigit() and stop["line"] and 0 < len(stop["label"]) <= 4):
            raise ValueError("Choose a Muni stop, line, and label")
        config["stops"].append(
            {
                "key": "row3",
                "agency": "SF",
                "stop_code": stop["id"],
                "route": stop["line"],
                "label": stop["label"],
            }
        )
        # Match the original two-stop request rate with three stops.
        config["poll_seconds"] = (config["poll_seconds"] * 3 + 1) // 2
        extra = MUNI_FIELDS
    config["fields"] = validate_layout(doc["fields"], extra)
    if bikes:
        config["bike_stations"] = bikes
        config["bike_overlay"] = bool(overlay)
    return config


def runtime_board(config):
    """Translate old settings and field names once, preserving original pixels."""
    if config["source"] == "rows":
        return config
    source = config["source"]
    rows = []
    fields = dict(config.get("fields", {}))
    for i, stop in enumerate(config["stops"]):
        row = dict(stop)
        row.update(interval=config["poll_seconds"], metric="arrivals")
        if source == "511":
            row.update(source="muni", station=stop["stop_code"], line=stop["route"])
        elif source == "subway":
            row.update(
                source="subway",
                station=config["station"],
                line=config["line"],
                direction=("N", "S")[i],
            )
        else:
            row.update(source="lyft", station=config["station"], metric=("bikes", "docks")[i])
        rows.append(row)
    if len(rows) == 3:
        for old, new in zip(MUNI_FIELDS, ("label3", "value3", "follow3")):
            fields[new] = fields.pop(old)
    for i, station in enumerate(config.get("bike_stations", ()), 1):
        if config["bike_overlay"]:
            number = str(len(rows) + 1)
            row = dict(key="row" + number, label=station["label"], interval=60)
            rows.append(row)
            fields["label" + number] = fields.pop("bikeLabel" + str(i))
            fields["value" + number] = fields.pop("bikeCount" + str(i))
            fields["follow" + number] = (0, 0, 0, 0)
        else:
            row = rows[i - 1]
        row.update(source="lyft", station=station["id"], metric="ebikes")
    return dict(
        source="rows",
        badge=config["badge"],
        title=config["title"],
        layout=config["layout"],
        stops=rows,
        fields=fields or None,
    )
