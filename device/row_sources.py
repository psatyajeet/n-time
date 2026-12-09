"""Data bindings and inspector controls supported by the board."""

try:
    from .providers import PROVIDERS
except (ImportError, ValueError):
    from providers import PROVIDERS


def row_config(doc, getenv, validate_layout):
    rows = doc["rows"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 4:
        raise ValueError("A 64 x 32 board fits one to four rows")
    fields = ["badge", "title"]
    stops = []
    for i, item in enumerate(rows, 1):
        source = item["source"]
        schema = PROVIDERS[source]["editor"]
        row = dict(item)
        if item.get("saved") is not None:
            if source != "muni" or item["saved"] not in (1, 2):
                raise ValueError("Invalid saved stop")
            prefix = "BOARD_ROW" + str(row["saved"]) + "_"
            row.update(
                station=getenv(prefix + "STOP"),
                line=getenv(prefix + "ROUTE"),
                agency=getenv(prefix + "AGENCY") or "SF",
            )
            if not row["station"] or not row["line"]:
                raise ValueError(
                    "Missing "
                    + prefix
                    + "STOP or "
                    + prefix
                    + "ROUTE. Choose the stop in the editor or configure it in .env."
                )
        station = row.get("station") or ""
        if not station or (
            not row.get("saved")
            and any(
                c not in "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ-"
                for c in station
            )
        ):
            raise ValueError("Choose a station for row " + str(i))
        if row["metric"] not in schema["metrics"] or (schema.get("route") and not row.get("line")):
            raise ValueError("Invalid metric or missing route")
        if schema.get("directions") and row.get("direction") not in schema["directions"]:
            raise ValueError("Choose a direction")
        if not row.get("label") or len(row["label"]) > 4:
            raise ValueError("Row labels have one to four characters")
        for internal in ("interval", "key"):
            row.pop(internal, None)
        row.update(
            key="row" + str(i),
            stop_code=station,
            agency=row.get("agency", "SF"),
            route=row.get("line", ""),
        )
        stops.append(row)
        fields.extend(key + str(i) for key in ("label", "value", "follow"))
    validate_layout(doc["fields"], expected=tuple(fields))
    if len(doc["title"]) > 8 or len(doc["badge"]) > 2:
        raise ValueError("Title or badge is too long")
    return {
        "source": "rows",
        "stops": stops,
        "fields": doc["fields"],
        "title": doc["title"],
        "badge": doc["badge"],
        "layout": "rows",
        "poll_seconds": max(interval for _, interval in scheduled_groups(stops)),
    }


def request_groups(rows):
    groups = {}
    for row in rows:
        source = row["source"]
        key = (source,) + tuple(row[name] for name in PROVIDERS[source]["group"])
        groups.setdefault(key, []).append(row)
    return groups.values()


def scheduled_groups(rows):
    groups = list(request_groups(rows))
    for group in groups:
        first = group[0]
        source = first["source"]
        provider = PROVIDERS[source]
        interval = provider["interval"]
        if provider.get("shared_quota"):
            interval *= sum(other[0]["source"] == source for other in groups)
        yield group, first.get("interval", interval)


def credential_keys(rows):
    keys = set()
    for row in rows:
        key = PROVIDERS[row["source"]].get("token")
        if key:
            keys.add(key)
    return keys
