"""CircuitPython firmware for the MatrixPortal M4 transit board."""

import gc
import os
import time

import adafruit_connection_manager
import adafruit_requests
import board
import busio
import displayio
import framebufferio
import microcontroller
import rgbmatrix
import terminalio
from adafruit_display_text.label import Label
from adafruit_esp32spi import adafruit_esp32spi
from board_config import SettingsError
from board_design import load_design
from board_layout import (
    FIELD_NAMES,
    LABEL_LAYOUT,
    PRESETS,
    ROW_LAYOUT,
    draw_small,
    follow_x,
    paint_field,
)
from diagnostics import boot as diagnostics_boot
from diagnostics import record as diagnostics_record
from digitalio import DigitalInOut
from fontio import Glyph
from readings import EXPIRED_SECONDS, schedule
from row_sources import credential_keys
from watchdog import WatchDogMode

REQUEST_TIMEOUT = 5  # The HTTP library tries twice, so two waits must fit in the watchdog window.
WATCHDOG_TIMEOUT = 16

class CountdownFont:
    def get_bounding_box(self):
        return terminalio.FONT.get_bounding_box()

    def get_glyph(self, codepoint):
        glyph = terminalio.FONT.get_glyph(codepoint)
        if glyph is None or codepoint != ord(":"):
            return glyph
        # Keep the existing glyph, with two fewer pixels on each side of the colon.
        return Glyph(
            glyph.bitmap,
            glyph.tile_index,
            glyph.width,
            glyph.height,
            glyph.dx - 2,
            glyph.dy,
            glyph.shift_x - 4,
            glyph.shift_y,
        )


def make_display(config):
    displayio.release_displays()
    matrix = rgbmatrix.RGBMatrix(
        width=64,
        height=32,
        bit_depth=3,
        rgb_pins=(
            board.MTX_R1,
            board.MTX_G1,
            board.MTX_B1,
            board.MTX_R2,
            board.MTX_G2,
            board.MTX_B2,
        ),
        addr_pins=(board.MTX_ADDRA, board.MTX_ADDRB, board.MTX_ADDRC, board.MTX_ADDRD),
        clock_pin=board.MTX_CLK,
        latch_pin=board.MTX_LAT,
        output_enable_pin=board.MTX_OE,
    )
    display = framebufferio.FramebufferDisplay(matrix, auto_refresh=True)
    group = displayio.Group()
    fields = config.get("fields")
    if fields is None and config.get("layout", "classic") != "classic":
        fields = dict(zip(FIELD_NAMES, PRESETS[config["layout"]]))
    if fields is not None:
        bitmap = displayio.Bitmap(64, 32, len(fields) + 1)
        palette = displayio.Palette(len(fields) + 1)
        for i, name in enumerate(fields):
            palette[i + 1] = fields[name][3]
        group.append(displayio.TileGrid(bitmap, pixel_shader=palette))
        display.root_group = group
        return display, {"fields": fields, "bitmap": bitmap, "config": config,
                         "inks": {name: i + 1 for i, name in enumerate(fields)}}
    countdown_font = CountdownFont()
    labels = {}
    for name, (x, y, color) in LABEL_LAYOUT.items():
        font = countdown_font if name.endswith("_next") else terminalio.FONT
        text = config["badge"] if name == "route" else ""
        labels[name] = Label(font, text=text, color=color, x=x, y=y)
        group.append(labels[name])

    for row, (x, y, color) in zip(config["stops"], ROW_LAYOUT):
        palette = displayio.Palette(2)
        palette.make_transparent(0)
        palette[1] = color
        bitmap = displayio.Bitmap(15, 7, 2)
        draw_small(bitmap, row["label"])
        group.append(displayio.TileGrid(bitmap, pixel_shader=palette, x=x, y=y))
    display.root_group = group
    return display, labels


DISPLAY = None
LABELS = None
WATCHDOG_ACTIVE = False
LAST_LABEL_TEXT = {}


def start_watchdog():
    global WATCHDOG_ACTIVE
    try:
        microcontroller.watchdog.timeout = WATCHDOG_TIMEOUT
        microcontroller.watchdog.mode = WatchDogMode.RESET
        microcontroller.watchdog.feed()
        WATCHDOG_ACTIVE = True
        print("MUNI watchdog_started timeout=" + str(WATCHDOG_TIMEOUT))
        diagnostics_record("watchdog_started", timeout=WATCHDOG_TIMEOUT)
    except Exception as error:
        WATCHDOG_ACTIVE = False
        print("Watchdog unavailable: " + type(error).__name__)
        diagnostics_record("watchdog_unavailable", error=type(error).__name__)


def feed_watchdog():
    if WATCHDOG_ACTIVE:
        microcontroller.watchdog.feed()


def sleep_with_watchdog(seconds):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        feed_watchdog()
        remaining = deadline - time.monotonic()
        # The deadline can pass between the two clock reads.
        time.sleep(max(0, min(1, remaining)))


def set_label_text(name, value):
    if LAST_LABEL_TEXT.get(name) == value:
        return
    if name.endswith("_follow"):
        LABELS[name].x = follow_x(value)
    LABELS[name].text = value
    LAST_LABEL_TEXT[name] = value


def paint_values(values):
    if LAST_LABEL_TEXT.get("pixels") != values:
        bitmap = LABELS["bitmap"]
        bitmap.fill(0)
        for name in values:
            field = LABELS["fields"][name]
            text = values[name]
            if field[2] == 2 and ":" in text:
                text = text.split(":")[0]
            if field[2] == 2 and text == "NO DATA":
                text = "--"
            paint_field(bitmap, text, field, LABELS["inks"][name], name)
        LAST_LABEL_TEXT["pixels"] = values


def show(inbound=("", ""), outbound=("", ""), *, title):
    if LABELS and "fields" in LABELS:
        config = LABELS["config"]
        paint_values({"badge": config["badge"], "title": title})
        return
    set_label_text("title", title)
    set_label_text("in_next", inbound[0])
    set_label_text("in_follow", inbound[1])
    set_label_text("out_next", outbound[0])
    set_label_text("out_follow", outbound[1])


def require_settings(rows):
    keys = {"CIRCUITPY_WIFI_SSID", "CIRCUITPY_WIFI_PASSWORD"}
    keys.update(credential_keys(rows))
    values = {key: os.getenv(key) for key in keys}
    missing = [key for key in keys if not values[key]]
    if missing:
        raise SettingsError("Missing settings: " + ", ".join(missing))
    return values.pop("CIRCUITPY_WIFI_SSID"), values.pop("CIRCUITPY_WIFI_PASSWORD"), values


def make_network(ssid, password):
    spi = busio.SPI(board.SCK, board.MOSI, board.MISO)
    esp = adafruit_esp32spi.ESP_SPIcontrol(
        spi,
        DigitalInOut(board.ESP_CS),
        DigitalInOut(board.ESP_BUSY),
        DigitalInOut(board.ESP_RESET),
    )
    pool = adafruit_connection_manager.get_radio_socketpool(esp)
    ssl_context = adafruit_connection_manager.get_radio_ssl_context(esp)
    return esp, adafruit_requests.Session(pool, ssl_context)


def connect_with_retry(esp, ssid, password):
    while not esp.is_connected:
        show(title="CONNECT")
        feed_watchdog()
        print("MUNI wifi_connect_start")
        try:
            esp.connect_AP(ssid, password)
            print("MUNI wifi_connect_ok")
            diagnostics_record("wifi_connected")
        except Exception as error:  # Keep a useful message on the physical board.
            print("Wi-Fi connection failed: " + type(error).__name__)
            diagnostics_record("wifi_connect_failed", error=type(error).__name__)
            show(title="WIFI!")
            sleep_with_watchdog(15)


def render(config, polls, now):
    pairs = {}
    title = config["title"]
    for poll in polls:
        for key, pair in poll.pairs(now):
            pairs[key] = pair
        if poll.failed:
            if poll.status(now) == "STALE":
                title = "STALE"
            elif title != "STALE":
                title = "API ERR"
    rows = config["stops"]
    if not LABELS or "fields" not in LABELS:
        show(pairs[rows[0]["key"]], pairs[rows[1]["key"]], title=title)
        return
    values = {"badge": config["badge"], "title": title}
    for i, row in enumerate(rows, 1):
        suffix = str(i)
        values["label" + suffix] = row["label"]
        values["value" + suffix], values["follow" + suffix] = pairs[row["key"]]
    paint_values(values)


def run():
    global DISPLAY, LABELS, LAST_LABEL_TEXT
    LAST_LABEL_TEXT = {}
    try:
        config = load_design(os.getenv)
        ssid, password, credentials = require_settings(config["stops"])
        polls = schedule(config["stops"])
    except (KeyError, TypeError, ValueError) as error:
        DISPLAY, LABELS = make_display({"badge": "", "stops": ()})
        show(title="SETUP")
        print(str(error))
        while True:
            time.sleep(60)

    DISPLAY, LABELS = make_display(config)
    start_watchdog()
    esp, session = make_network(ssid, password)
    connect_with_retry(esp, ssid, password)
    next_gc = 0
    last_success = time.monotonic()
    while True:
        feed_watchdog()
        now = time.monotonic()
        due = [poll for poll in polls if now >= poll.due]
        if due and not esp.is_connected:
            try:
                esp.connect_AP(ssid, password)
            except Exception as error:
                diagnostics_record("wifi_reconnect_failed", error=type(error).__name__)
        for poll in due:
            if not esp.is_connected:
                poll.failed = True
                poll.due = time.monotonic() + poll.interval
                continue
            try:
                feed_watchdog()
                poll.refresh(session, credentials, time.monotonic, feed_watchdog, REQUEST_TIMEOUT)
                last_success = poll.updated
            except Exception as error:
                diagnostics_record("fetch_failed", stop=poll.rows[0]["key"], error=type(error).__name__)
            gc.collect()
        now = time.monotonic()
        render(config, polls, now)
        if now - last_success > EXPIRED_SECONDS and all(poll.failed for poll in polls):
            diagnostics_record("no_data_restart")
            raise RuntimeError("no successful fetch")
        if now >= next_gc:
            gc.collect()
            next_gc = now + 30
        sleep_with_watchdog(1)


def restart_after_error(error):
    gc.collect()
    print("Fatal firmware error: " + type(error).__name__)
    diagnostics_record("fatal_error", error=type(error).__name__)
    try:
        show(("ERROR", ""), ("RESET", ""), title="ERROR")
    except Exception:
        pass
    sleep_with_watchdog(3)
    microcontroller.reset()


if __name__ == "__main__":
    while True:
        try:
            diagnostics_boot()
            run()
        except Exception as error:
            restart_after_error(error)
