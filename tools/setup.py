"""Find routes for your stops and prepare your N Time display."""

import argparse
import json
import os
import shutil
import sys
import time
import warnings
from getpass import GetPassWarning, getpass
from pathlib import Path
from tempfile import NamedTemporaryFile, mkdtemp

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from device.board_config import SettingsError, load_board_config
from device.board_design import MUNI_FIELDS, design_config
from device.board_layout import BIKE_FIELDS, validate_layout
from device.row_sources import credential_keys
from muni_board.api import ApiError, fetch_stop, parse_511_time
from muni_board.cli import public_board
from muni_board.core import PayloadError, build_board, route_choices
from muni_board.public import snapshot, stations
from muni_board.render import render_human, terminal_text
from muni_board.settings import PROJECT_ROOT, load_env_file, load_settings
from tools.firmware_files import BOARD_FILES


def prompt(label, default=""):
    suffix = f" [{default}]" if default else ""
    while True:
        value = input(f"{label}{suffix}: ").strip() or default
        if value:
            return value
        print("Enter a value to continue.")


def confirm(label):
    return input(f"{label} [y/N] ").strip().lower() in ("y", "yes")


def write_private_file(path, lines, replace):
    with NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, prefix=".env-", delete=False
    ) as temp:
        temp_path = Path(temp.name)
        try:
            temp.writelines(lines)
            temp.close()
            if replace:
                os.replace(temp_path, path)
            else:
                os.link(temp_path, path)
        finally:
            temp_path.unlink(missing_ok=True)


def secret(label):
    with warnings.catch_warnings():
        warnings.simplefilter("error", GetPassWarning)
        value = getpass(f"{label} (hidden): ")
    if not value.strip():
        raise SettingsError(f"Enter your {label}.")
    return value


def choose_route(routes):
    if routes:
        print("Routes reporting at this stop:")
        choices = list(routes)
        for number, (route, destinations) in enumerate(routes.items(), 1):
            description = f" toward {', '.join(destinations)}" if destinations else ""
            print(f"  {number}. Route {terminal_text(route + description)}")
        while True:
            answer = prompt("Choose a number, or enter M to type your route")
            if answer.lower() == "m":
                break
            if answer.isascii() and answer.isdecimal() and 1 <= int(answer) <= len(choices):
                return choices[int(answer) - 1]
            print("Choose one of the listed numbers or enter M.")
    else:
        print("511 has no routes to show for this stop right now.")
    return prompt("Enter the route shown on your transit map (for example, 38R)")


def setup_stops(path, replace, layout="classic"):
    print("Request a 511 token at https://511.org/open-data/token")
    print("Look up your stops at https://511.org/travel/transit/stop-id")
    token = secret("511 API token").strip()
    values = {"TRANSIT_511_TOKEN": token, "BOARD_LAYOUT": layout}
    payloads = {}
    for number in (1, 2):
        print(f"\nDisplay row {number}")
        prefix = f"BOARD_ROW{number}_"
        agency = prompt("Transit agency code (SF for Muni)", "SF")
        stop_code = prompt("Stop ID from 511")
        values[prefix + "AGENCY"] = agency
        values[prefix + "STOP"] = stop_code
        try:
            payload = fetch_stop(token, agency, stop_code)
            routes = route_choices(payload)
        except (ApiError, PayloadError) as error:
            print(f"Could not check this stop. {terminal_text(str(error))}", file=sys.stderr)
            print("Check your 511 token, agency code, and stop ID, then run setup again.")
            return 1
        payloads[f"row{number}"] = payload
        values[prefix + "ROUTE"] = choose_route(routes)
        values[prefix + "LABEL"] = f"ROW{number}"

    route = values["BOARD_ROW1_ROUTE"].upper()
    values["BOARD_BADGE"] = (
        route if len(route) <= 2 and route.isascii() and route.isalnum() else "RT"
    )
    values["BOARD_TITLE"] = "TRANSIT"
    values["BOARD_POLL_SECONDS"] = "150"
    settings = load_board_config(values.get)
    save_config(path, values, replace)
    print("\nSaved your two stops to .env.")
    board = build_board(payloads, settings, time.time(), parse_511_time)
    print(render_human(board))
    if any(not row["arrivals"] for row in board["directions"].values()):
        print("For a row with no arrivals, check the stop and route again during service.")
    print('\nOnce you have the hardware, see "Set up the display" in README.md.')
    return 0


def save_config(path, values, replace):
    for key, value in values.items():
        if not value.isprintable():
            raise SettingsError(f"{key} contains a control character. Check the value and try again.")
    lines = (f'{key}="{value}"\n' for key, value in values.items())
    write_private_file(path, lines, replace)


def choose(label, options):
    for i, option in enumerate(options, 1):
        print(f"  {i}. {terminal_text(option)}")
    while True:
        answer = prompt(label, "1")
        if answer.isascii() and answer.isdecimal() and 1 <= int(answer) <= len(options):
            return int(answer) - 1
        print("Choose a number from the list.")


def setup_source(path, replace):
    source = ("511", "bikes", "subway")[choose("Board source", [
        "Bay Area transit (511)", "Lyft bikes (Bay Area)", "NYC subway"])]
    layouts = ["classic", "rows", "columns"] if source == "511" else ["columns", "rows", "classic"]
    descriptions = {"classic": "Classic · header and two countdown rows",
                    "rows": "Rows · compact labels and two values per row",
                    "columns": "Columns · two large counts or minutes"}
    layout = layouts[choose("Display layout", [descriptions[name] for name in layouts])]
    print("To customize this layout visually, run python3 tools/layout_editor.py.")
    if source == "511":
        return setup_stops(path, replace, layout)
    directory = stations(source) if source == "bikes" else None
    while True:
        term = prompt("Search for your station by name").casefold()
        if source == "subway":
            directory = stations(source, term)
        matches = sorted(row for row in directory if term in row[0].casefold() or term == row[1].casefold())
        if not matches or len(matches) > 24:
            print(f"{len(matches)} matches. Try a different name or a more specific street.")
            continue
        names = [f"{name} ({', '.join(lines) or station_id})" for name, station_id, lines in matches]
        _, station_id, lines = matches[choose("Station", names)]
        break
    bikes = source == "bikes"
    values = {"BOARD_SOURCE": source, "BOARD_STATION": station_id, "BOARD_LAYOUT": layout,
              "BOARD_BADGE": "SF", "BOARD_TITLE": "BIKES" if bikes else "SUBWAY",
              "BOARD_ROW1_LABEL": "BIKE" if bikes else "N",
              "BOARD_ROW2_LABEL": "DOCK" if bikes else "S", "BOARD_POLL_SECONDS": "60"}
    if not bikes:
        line = lines[choose("Subway line", lines)]
        values.update(BOARD_LINE=line, BOARD_BADGE=line)
    config = load_board_config(values.get)
    _, counts = snapshot(config)
    print(render_human(public_board(config, counts)))
    save_config(path, values, replace)
    print("Saved board settings to .env.")
    return 0


def setup_board(path, replace, *, announce=True, settings=None):
    if settings is None:
        settings = load_settings(PROJECT_ROOT / ".env")
    values = {
        "CIRCUITPY_WIFI_SSID": prompt("Your 2.4 GHz Wi-Fi network name"),
        "CIRCUITPY_WIFI_PASSWORD": secret("Wi-Fi password"),
        "BOARD_SOURCE": settings["source"],
        "BOARD_LAYOUT": settings["layout"],
        "BOARD_BADGE": settings["badge"],
        "BOARD_TITLE": settings["title"],
    }
    if settings["source"] == "rows":
        for key in credential_keys(settings["stops"]):
            values[key] = settings.get("credentials", {}).get(key) or os.getenv(key) or secret(key + " (private)").strip()
        for row in settings["stops"]:
            if row.get("saved"):
                prefix = f"BOARD_ROW{row['saved']}_"
                values.update({prefix+"STOP":row["station"], prefix+"ROUTE":row["line"], prefix+"AGENCY":row["agency"]})
    elif settings["source"] == "511":
        values["TRANSIT_511_TOKEN"] = settings["token"]
    else:
        values["BOARD_STATION"] = settings["station"]
        if settings["source"] == "subway":
            values["BOARD_LINE"] = settings["line"]
    for number, stop in enumerate(settings["stops"], 1):
        prefix = f"BOARD_ROW{number}_"
        if settings["source"] == "511":
            values[prefix + "AGENCY"] = stop["agency"]
            values[prefix + "STOP"] = stop["stop_code"]
            values[prefix + "ROUTE"] = stop["route"]
        values[prefix + "LABEL"] = stop["label"]
    lines = [f"{key} = {json.dumps(value, ensure_ascii=False)}\n" for key, value in values.items()]
    lines.append(f"BOARD_POLL_SECONDS = {settings['poll_seconds']}\n")
    write_private_file(path, lines, replace)
    if announce:
        print("Saved device/settings.toml. Drag it onto the CIRCUITPY drive.")
    return 0


BOARD_LIBRARIES = (
    "adafruit_bitmap_font", "adafruit_bus_device", "adafruit_display_text",
    "adafruit_esp32spi", "adafruit_connection_manager.mpy", "adafruit_requests.mpy",
    "adafruit_ticks.mpy",
)


def resolve_layout(design):
    """Fill missing saved references without replacing an existing private .env."""
    load_env_file(PROJECT_ROOT / ".env")
    overrides = {}
    credentials = {}

    def setting(key):
        return overrides.get(key, os.getenv(key))

    for row in design["rows"]:
        if row.get("saved") is None:
            continue
        if row["source"] != "muni" or row["saved"] not in (1, 2):
            raise SettingsError("Invalid saved stop")
        prefix = f"BOARD_ROW{row['saved']}_"
        if setting(prefix + "STOP") and setting(prefix + "ROUTE"):
            continue
        print(f"Choose the 511 stop for {terminal_text(row['label'])}.")
        key = "TRANSIT_511_TOKEN"
        if key not in credentials:
            credentials[key] = setting(key) or secret("511 API token").strip()
        agency = prompt("Transit agency code", setting(prefix + "AGENCY") or "SF")
        stop = prompt("Stop ID from 511", setting(prefix + "STOP") or "")
        payload = fetch_stop(credentials[key], agency, stop)
        overrides[prefix + "AGENCY"] = agency
        overrides[prefix + "STOP"] = stop
        overrides[prefix + "ROUTE"] = choose_route(route_choices(payload))

    settings = design_config(design, setting)
    settings["credentials"] = credentials
    return settings


def prepare_board(bundle):
    library = bundle if bundle.name == "lib" else bundle / "lib"
    for name in BOARD_LIBRARIES:
        source = library / name
        present = source.is_file() if name.endswith(".mpy") else source.is_dir()
        if not present:
            raise SettingsError(f"Missing {name}. Choose the unzipped Adafruit .mpy bundle folder.")

    design_path = PROJECT_ROOT / "layout.json"
    design = None
    settings = None
    if design_path.exists():
        try:
            design = json.loads(design_path.read_text(encoding="utf-8"))
            if not isinstance(design, dict):
                raise ValueError("Expected a board design")
            source = design.get("feed", {}).get("source", "configured")
            # Public-feed designs include all of their station choices.
            if design.get("version") == 2:
                saved = any(row.get("saved") for row in design["rows"])
                if saved and not (PROJECT_ROOT / ".env").exists():
                    print("Set up the two existing transit rows referenced by this design.")
                    result = setup_stops(PROJECT_ROOT / ".env", False)
                    if result:
                        return result
                settings = resolve_layout(design)
            elif source != "configured":
                settings = design_config(design, {}.get)
            else:
                fields = design.get("fields", design)
                extra = MUNI_FIELDS if "muni" in design.get("feed", {}) else ()
                validate_layout(fields, BIKE_FIELDS if design.get("bikes") else extra)
        except (AttributeError, KeyError, TypeError, ValueError) as error:
            raise SettingsError(f"Could not use layout.json: {error}") from error
        print("Using the design from layout.json.")
    if settings is None and not (PROJECT_ROOT / ".env").exists():
        if design is not None:
            print("Choose the 511 stops for the transit portion of your design.")
            result = setup_stops(PROJECT_ROOT / ".env", False)
        else:
            result = setup_source(PROJECT_ROOT / ".env", False)
        if result:
            return result

    output = Path(mkdtemp(prefix="N-Time-board-", dir=PROJECT_ROOT))
    try:
        (output / "lib").mkdir()
        for name in BOARD_LIBRARIES:
            source = library / name
            if source.is_dir():
                shutil.copytree(source, output / "lib" / name)
            else:
                shutil.copyfile(source, output / "lib" / name)
        for name in BOARD_FILES:
            shutil.copyfile(PROJECT_ROOT / "device" / name, output / name)
        if design is not None:
            (output / "layout.json").write_text(json.dumps(design), encoding="utf-8")
        setup_board(output / "settings.toml", False, announce=False, settings=settings)
    except BaseException:
        shutil.rmtree(output)
        raise
    print(f"Open {output}. Copy its contents to CIRCUITPY, copying code.py last.")
    print("This folder contains your Wi-Fi password and any configured 511 token. Keep it private.")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--prepare", metavar="BUNDLE", type=Path, help="assemble all board files from an unzipped Adafruit library bundle")
    mode.add_argument("--board", action="store_true", help="prepare the board's settings.toml")
    args = parser.parse_args(argv)
    relative_path = "device/settings.toml" if args.board else ".env"
    path = PROJECT_ROOT / relative_path
    replace = path.exists() or path.is_symlink()
    try:
        if args.prepare is not None:
            return prepare_board(args.prepare.expanduser())
        if replace and not confirm(f"{relative_path} already exists. Replace it?"):
            print(f"Kept your existing {relative_path}.")
            return 0
        if args.board:
            return setup_board(path, replace)
        return setup_source(path, replace)
    except GetPassWarning:
        print("Run setup in an interactive terminal to enter secrets privately.", file=sys.stderr)
        return 2
    except (SettingsError, OSError, PayloadError, ApiError) as error:
        print(f"Setup error: {error}", file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        print("\nSetup canceled.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
