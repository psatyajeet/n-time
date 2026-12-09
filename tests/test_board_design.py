"""Verify exported proposals drive the same fields and data on the device."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from device.board_design import load_design
from device.board_layout import BIKE_FIELDS, FIELD_NAMES, PRESETS
from device.public_feeds import bike_stations, ebike_counts


class DesignTests(unittest.TestCase):
    def setUp(self):
        self.fields = dict(zip(FIELD_NAMES, PRESETS["rows"]))
        self.stations = [{"id": "north", "label": "N"}, {"id": "south", "label": "S"}]

    def config(self, source, bikes, **kwargs):
        doc = {
            "version": 1,
            "feed": {"source": source, **kwargs},
            "bikes": bikes,
            "fields": self.fields,
        }
        with TemporaryDirectory() as folder:
            path = Path(folder) / "layout.json"
            path.write_text(json.dumps(doc))
            return load_design(lambda key: None, path)

    def test_source_overrides_do_not_need_original_511_settings(self):
        subway = self.config("subway", [], station="L08", line="L")
        self.assertEqual(
            ("subway", "L08", "L"), tuple(subway["stops"][0][k] for k in ("source", "station", "line"))
        )
        bikes = self.config("ebikes", self.stations)
        self.assertEqual(["north", "south"], [r["station"] for r in bikes["stops"]])
        self.assertEqual(["N", "S"], [row["label"] for row in bikes["stops"]])

    def test_overlay_fields_and_distinct_ids_are_required(self):
        with self.assertRaises(ValueError):
            self.config("subway", self.stations, station="L08", line="L")
        self.fields.update(dict.fromkeys(BIKE_FIELDS, (0, 0, 1, 1)))
        design = self.config("subway", self.stations, station="L08", line="L")
        self.assertEqual(["subway", "subway", "lyft", "lyft"], [r["source"] for r in design["stops"]])
        self.assertEqual(list(self.fields["bikeCount2"]), design["fields"]["value4"])
        with self.assertRaises(ValueError):
            self.config("ebikes", [self.stations[0]] * 2)

    def test_single_stream_preserves_station_order_and_counts_only_ebikes(self):
        records = [
            {
                "station_id": id_,
                "num_bikes_available": 12,
                "num_ebikes_available": count,
                "is_renting": renting,
                "is_installed": 1,
            }
            for id_, count, renting in [("south", 0, 1), ("closed", 9, 0), ("north", 3, 1)]
        ]
        body = json.dumps({"data": {"stations": records}}).encode()
        chunks = (body[i : i + 13] for i in range(0, len(body), 13))
        self.assertEqual(
            [3, 0, None], ebike_counts(bike_stations(chunks, ["north", "south", "closed"]))
        )
