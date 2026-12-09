"""Shared 511 stop and layout configuration for Python and CircuitPython."""

ROW_CHARACTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 -"
DISPLAY_CHARACTERS = ROW_CHARACTERS + "/&."


class SettingsError(ValueError):
    """A missing or invalid setting."""


def _required(getenv, name):
    value = str(getenv(name) or "").strip()
    if not value:
        raise SettingsError(name + " is required")
    return value


def _display_text(getenv, name, width, characters):
    value = _required(getenv, name).upper()
    if len(value) > width or any(char not in characters for char in value):
        raise SettingsError(name + " must be 1 to " + str(width) + " display characters")
    return value


def load_board_config(getenv):
    """Read the same keys from the laptop environment and device settings.toml."""
    try:
        poll_seconds = int(getenv("BOARD_POLL_SECONDS") or 150)
    except (TypeError, ValueError):
        raise SettingsError("BOARD_POLL_SECONDS must be an integer")
    if poll_seconds < 30:
        raise SettingsError("BOARD_POLL_SECONDS must be at least 30")

    source = getenv("BOARD_SOURCE") or "511"
    layout = getenv("BOARD_LAYOUT") or "classic"
    if source not in ("511", "bikes", "subway"):
        raise SettingsError("Unknown BOARD_SOURCE")
    if layout not in ("classic", "columns", "rows"):
        raise SettingsError("Unknown BOARD_LAYOUT")
    extra = {}
    if source != "511":
        for field in (("station", "line") if source == "subway" else ("station",)):
            value = _required(getenv, "BOARD_" + field.upper())
            if not all(c in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-" for c in value):
                raise SettingsError("Invalid " + field)
            extra[field] = value
    rows = []
    for number in (1, 2):
        prefix = "BOARD_ROW" + str(number) + "_"
        if source != "511":
            rows.append({"key": "row" + str(number),
                         "label": _display_text(getenv, prefix + "LABEL", 4, ROW_CHARACTERS)})
            continue
        rows.append(
            {
                "key": "row" + str(number),
                "agency": _required(getenv, prefix + "AGENCY"),
                "stop_code": _required(getenv, prefix + "STOP"),
                "route": _required(getenv, prefix + "ROUTE"),
                "label": _display_text(getenv, prefix + "LABEL", 4, ROW_CHARACTERS),
            }
        )
    extra.update({
        "source": source, "layout": layout,
        "badge": _display_text(getenv, "BOARD_BADGE", 2, DISPLAY_CHARACTERS),
        "title": _display_text(getenv, "BOARD_TITLE", 8, DISPLAY_CHARACTERS),
        "stops": rows,
        "poll_seconds": poll_seconds,
    })
    return extra


def query_value(value):
    """Encode a URL query value without urllib on CircuitPython."""
    safe = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~"
    return "".join(chr(byte) if byte in safe else "%%%02X" % byte for byte in value.encode("utf-8"))
