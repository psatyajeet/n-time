import json
import unittest
from types import SimpleNamespace

from device.board_layout import FIELD_NAMES, PRESETS, validate_layout
from device.public_feeds import bike_station
from test_firmware_states import Simulation


class PublicBoardTests(unittest.TestCase):
    def test_chunks_with_nested_objects_and_braces_in_strings(self):
        station = {"station_id": "target", "extension": {"text": 'brace } and "quote"'}}
        body = json.dumps({"data": {"stations": [{"station_id": "other"}, station]}}).encode()
        for size in (1, 3, 31, 1024):
            chunks = (body[i:i + size] for i in range(0, len(body), size))
            self.assertEqual(station, bike_station(chunks, "target"))
        with self.assertRaises(ValueError):
            bike_station([body], "absent")

    def test_bikes_zero_closed_and_failure_keep_meaning(self):
        sim = Simulation(seconds=65, settings={"BOARD_SOURCE": "bikes", "BOARD_STATION": "bike",
                         "BOARD_POLL_SECONDS": 60, "TRANSIT_511_TOKEN": ""})
        body = json.dumps({"data": {"stations": [{"station_id": "bike", "is_installed": 1,
                          "is_renting": 1, "num_bikes_available": 0, "is_returning": 0}]}}).encode()
        calls = []
        def get(url, **kwargs):
            calls.append(url)
            if len(calls) == 2:
                raise OSError()
            return SimpleNamespace(status_code=200, iter_content=lambda n: [body], close=lambda: None)
        sim.get = get
        self.assertEqual(["CONNECT", "BUS", "API ERR"], sim.run())
        self.assertEqual((("0", ""), ("--", "")), sim.rows[-1][1:])
        self.assertEqual(2, len(calls))

    def test_subway_firmware_countdown_by_direction_and_route(self):
        sim = Simulation(settings={"BOARD_SOURCE": "subway", "BOARD_STATION": "L08",
                                  "BOARD_LINE": "L", "TRANSIT_511_TOKEN": ""}, seconds=2)
        sim.payload = {"stationId": "L08", "lastUpdated": "2026-01-01T12:00:00Z",
                       "arrivals": [{"line": line, "direction": direction, "arrivalTime": eta}
                                    for line, direction, eta in [
                                        ("L", "S", "2026-01-01T12:01:30Z"),
                                        ("L", "N", "2026-01-01T12:00:20Z"),
                                        ("G", "N", "2026-01-01T12:12:00Z")]]}
        self.assertEqual(["CONNECT", "BUS"], sim.run())
        self.assertEqual((("DUE", ""), ("1:28", "")), sim.rows[-1][1:])

    def test_presets_and_export_bounds(self):
        for fields in PRESETS.values():
            validate_layout(dict(zip(FIELD_NAMES, fields)))
        bad = dict(zip(FIELD_NAMES, PRESETS["rows"]))
        bad["badge"] = [64, 0, 1, 0xffffff]
        with self.assertRaises(ValueError):
            validate_layout(bad)
