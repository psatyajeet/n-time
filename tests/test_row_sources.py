import unittest

from device.board_layout import validate_layout
from device.row_sources import request_groups, row_config
from device.providers import fetch_group
from types import SimpleNamespace
import json


class RowSourceTests(unittest.TestCase):
    def test_mixed_board_uses_saved_stop_and_batches_bike_metrics(self):
        rows = [
            dict(source="muni", saved=1, label="IN", metric="arrivals"),
            dict(source="lyft", station="p", label="BIKE", metric="bikes"),
            dict(source="lyft", station="p", label="DOCK", metric="docks"),
            dict(source="lyft", station="q", label="EBIK", metric="ebikes"),
        ]
        keys = ["badge", "title"] + [
            k + str(i) for i in range(1, 5) for k in ("label", "value", "follow")
        ]
        doc = dict(rows=rows, fields=dict.fromkeys(keys, [0, 0, 1, 1]), title="TRANSIT", badge="SF")
        config = row_config(
            doc, {"BOARD_ROW1_STOP": "13364", "BOARD_ROW1_ROUTE": "28"}.get, validate_layout
        )
        transit, bikes = request_groups(config["stops"])
        self.assertEqual("13364", transit[0]["stop_code"])
        stations = [
            dict(
                station_id=i,
                is_installed=1,
                is_renting=1,
                is_returning=1,
                num_bikes_available=7,
                num_docks_available=0,
                num_ebikes_available=3,
            )
            for i in ("q", "p")
        ]
        data = json.dumps({"data": {"stations": stations}}).encode()
        response = SimpleNamespace(
            status_code=200, iter_content=lambda n: [data], close=lambda: None
        )
        session = SimpleNamespace(get=lambda *a, **kw: response)
        self.assertEqual([7, 0, 3], fetch_group(session, None, bikes))

    def test_unknown_metric_cannot_be_exported_to_device(self):
        with self.assertRaisesRegex(ValueError, "metric"):
            row_config(
                {"rows": [dict(source="lyft", station="1", metric="speed", label="MPH")]},
                {}.get,
                validate_layout,
            )
