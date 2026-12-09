"""Exercise the deployed contracts without network access or a connected panel."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from test_firmware_states import Simulation

from device.board_design import load_design
from device.board_layout import validate_layout
from device.providers import PROVIDERS
from device.readings import schedule
from device.row_sources import row_config
from tools.layout_editor import build


def design(rows):
    keys = ["badge", "title"] + [
        part + str(i + 1) for i in range(len(rows)) for part in ("label", "value", "follow")
    ]
    return {
        "version": 2,
        "badge": "",
        "title": "TEST",
        "rows": rows,
        "fields": {key: [0, 0, 1, 1] for key in keys},
    }


class ProviderRuntimeTests(unittest.TestCase):
    def test_fourth_provider_uses_existing_editor_scheduler_and_display(self):
        # Reuse the subway directory but with a different API and direction codes.
        provider = {
            "editor": {
                "name": "Test rail",
                "catalog": "subway",
                "route": True,
                "directions": ["E", "W"],
                "metrics": {"arrivals": "Trains"},
            },
            "group": ("station",),
            "interval": 45,
            "url": lambda row, token: "https://example.invalid/" + row["station"],
            "read": lambda response, rows, tick: [response.json()[r["direction"]] for r in rows],
        }
        rows = [
            {
                "source": "rail",
                "station": "127",
                "line": "2",
                "direction": d,
                "label": d,
                "metric": "arrivals",
            }
            for d in ("W", "E")
        ]
        with patch.dict(PROVIDERS, rail=provider), TemporaryDirectory() as folder:
            html = Path(folder) / "editor.html"
            build(html)
            self.assertIn('"rail": {"name": "Test rail"', html.read_text())
            config = row_config(design(rows), {}.get, validate_layout)
            (poll,) = schedule(config["stops"])
            response = SimpleNamespace(
                status_code=200, json=lambda: {"E": [40], "W": [150]}, close=lambda: None
            )

            def get(url, **kwargs):
                self.assertEqual("https://example.invalid/127", url)
                return response

            poll.refresh(SimpleNamespace(get=get), {}, lambda: 10)
            self.assertEqual(55, poll.due)
            self.assertEqual({"row1": ("2:20", ""), "row2": ("DUE", "")}, dict(poll.pairs(20)))

    def test_legacy_third_stop_keeps_geometry_and_poll_budget(self):
        sim = Simulation(settings={"BOARD_POLL_SECONDS": 100})
        rows = [None] * 3
        fields = design(rows)["fields"]
        for old, new in zip(
            ("label3", "value3", "follow3"), ("muniLabel", "muniValue", "muniFollow")
        ):
            fields[new] = fields.pop(old)
        fields["muniValue"] = [20, 22, 1, 123, 1]
        doc = {
            "version": 1,
            "fields": fields,
            "bikes": [],
            "feed": {"source": "configured", "muni": {"id": "3", "line": "N", "label": "EX"}},
        }
        with TemporaryDirectory() as folder:
            path = Path(folder) / "layout.json"
            path.write_text(json.dumps(doc))
            config = load_design(sim.settings.get, path)
        self.assertEqual([20, 22, 1, 123, 1], config["fields"]["value3"])
        self.assertEqual([150] * 3, [p.interval for p in schedule(config["stops"])])

    def test_mixed_firmware_polls_independently_and_hides_stale_counts(self):
        sim = Simulation(seconds=680)
        fw = sim.firmware
        rows = [
            {"source": "muni", "saved": i, "metric": "arrivals", "label": str(i)} for i in (1, 2)
        ]
        rows.extend(
            {"source": "lyft", "station": i, "metric": "ebikes", "label": i} for i in ("A", "B")
        )
        config = row_config(design(rows), sim.settings.get, validate_layout)
        config["fields"]["title"] = [0, 0, 0, 1]
        calls = {"muni": [], "bike": []}
        frames = {}

        def get(url, **kwargs):
            if "StopMonitoring" in url:
                calls["muni"].append(sim.now)
                return Simulation.get(sim, url)
            calls["bike"].append(sim.now)
            if sim.now > 0:
                raise OSError("offline")
            # B disappeared from the station directory. A must still update.
            station = {
                "station_id": "A",
                "is_installed": 1,
                "is_renting": 1,
                "num_ebikes_available": 4,
            }
            body = json.dumps({"data": {"stations": [station]}}).encode()
            return SimpleNamespace(
                status_code=200, iter_content=lambda size: [body], close=lambda: None
            )

        sim.get = get
        original = fw.render

        def render(*args):
            fw.LABELS = {"fields": config["fields"]}
            original(*args)

        with (
            patch.object(fw, "load_design", return_value=config),
            patch.object(fw, "render", render),
            patch.object(fw, "paint_values", lambda values: frames.update({sim.now: values})),
        ):
            sim.run()
        self.assertEqual([0, 0, 150, 150, 300, 300, 450, 450, 600, 600], calls["muni"])
        self.assertEqual(list(range(0, 681, 60)), calls["bike"])
        self.assertEqual(("4", "--"), (frames[0]["value3"], frames[0]["value4"]))
        self.assertEqual("STALE", frames[680]["value3"])
        self.assertNotEqual("STALE", frames[680]["value1"])

    def test_partial_env_resolves_only_the_missing_stop_and_round_trips_settings(self):
        import os
        import tomllib

        from tools import setup

        rows = [
            {"source": "muni", "saved": i, "metric": "arrivals", "label": str(i)} for i in (1, 2)
        ]
        with TemporaryDirectory() as folder, patch.dict(os.environ, {}, clear=True):
            root = Path(folder)
            existing = "TRANSIT_511_TOKEN=test\nBOARD_ROW1_STOP=A:100\nBOARD_ROW1_ROUTE=1\n"
            (root / ".env").write_text(existing)
            with (
                patch.object(setup, "PROJECT_ROOT", root),
                patch.object(setup, "prompt", side_effect=["SF", "B:200", "wifi"]),
                patch.object(setup, "secret", return_value="password"),
                patch.object(setup, "fetch_stop", return_value={}) as fetch,
                patch.object(setup, "route_choices", return_value={}),
                patch.object(setup, "choose_route", return_value="2"),
            ):
                settings = setup.resolve_layout(design(rows))
                setup.setup_board(root / "settings.toml", False, announce=False, settings=settings)
            fetch.assert_called_once_with("test", "SF", "B:200")
            self.assertEqual(existing, (root / ".env").read_text())
            env = tomllib.loads((root / "settings.toml").read_text())
            config = row_config(design(rows), env.get, validate_layout)
            self.assertEqual(["A:100", "B:200"], [r["station"] for r in config["stops"]])
            self.assertEqual("test", env["TRANSIT_511_TOKEN"])

    def test_fields_only_layout_preserves_original_font_and_settings(self):
        sim = Simulation(settings={"BOARD_POLL_SECONDS": 90})
        fields = design([None, None])["fields"]
        fields["value1"] = [22, 8, 1, 123, 1]
        with TemporaryDirectory() as folder:
            path = Path(folder) / "layout.json"
            path.write_text(json.dumps(fields))
            config = load_design(sim.settings.get, path)
        self.assertEqual(fields, config["fields"])
        self.assertEqual([90, 90], [poll.interval for poll in schedule(config["stops"])])

    def test_distributed_editor_matches_registry_and_template(self):
        with TemporaryDirectory() as folder:
            page = Path(folder) / "layout.html"
            build(page)
            shipped = Path(__file__).resolve().parents[1] / "Open board editor.html"
            self.assertEqual(
                page.read_bytes(), shipped.read_bytes(), "Rebuild the standalone editor"
            )

    def test_laptop_preview_reads_export_and_batches_both_directions(self):
        import io
        from contextlib import redirect_stdout
        from muni_board.cli import main

        rows = [
            {
                "source": "subway",
                "station": "127",
                "line": "2",
                "direction": direction,
                "metric": "arrivals",
                "label": direction,
            }
            for direction in ("N", "S")
        ]
        payload = {
            "stationId": "127",
            "lastUpdated": "2026-01-01T12:00:00Z",
            "arrivals": [{"line": "2", "direction": "N", "arrivalTime": "2026-01-01T12:02:00Z"}],
        }
        response = SimpleNamespace(status_code=200, json=lambda: payload, close=lambda: None)
        with TemporaryDirectory() as folder:
            path = Path(folder) / "layout.json"
            path.write_text(json.dumps(design(rows)))
            output = io.StringIO()
            with (
                patch("muni_board.layout_preview.load_env_file"),
                patch("muni_board.layout_preview.Session.get", return_value=response) as get,
                patch("muni_board.layout_preview.time.monotonic", return_value=100),
                redirect_stdout(output),
            ):
                self.assertEqual(0, main(["--layout", str(path), "--json"]))
            get.assert_called_once()
            self.assertEqual(
                ["2:00", "--"], [row["value"] for row in json.loads(output.getvalue())["rows"]]
            )
