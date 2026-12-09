"""Open a local proposal and layout editor using the firmware's glyphs and presets."""

import argparse
import json
import sys
import tempfile
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from device.providers import PROVIDERS
from tools.proposals import editor_server
from device.board_layout import FIELD_NAMES, LABEL_LAYOUT, PRESETS, ROW_LAYOUT, SMALL_GLYPHS, TERMINAL_ROWS


def build(path):
    data = {"presets": {name: dict(zip(FIELD_NAMES, fields)) for name, fields in PRESETS.items()},
            "glyphs": SMALL_GLYPHS}
    # Classic firmware Label.y is five pixels below the first uppercase ink row.
    classic = dict(zip(("label1", "label2"), [(x, y, 1, c) for x, y, c in ROW_LAYOUT]))
    for name, key in zip(("badge", "title", "value1", "value2", "follow1", "follow2"),
                         ("route", "title", "in_next", "out_next", "in_follow", "out_follow")):
        x, baseline, color = LABEL_LAYOUT[key]
        classic[name] = (x, baseline - 5, 1, color, 1)
    data["presets"]["classic"] = classic
    data["terminal"] = {char: [format(mask, "05b") for mask in rows]
                        for char, rows in TERMINAL_ROWS.items()}
    template = Path(__file__).with_name("layout_editor.html").read_text(encoding="utf-8")
    data["sources"] = {key: provider["editor"] for key, provider in PROVIDERS.items()}
    data["catalog"] = json.loads(Path(__file__).with_name("stations.json").read_text())
    for spec in data["sources"].values():
        if not data["catalog"].get(spec["catalog"]):
            raise ValueError("Missing station directory for " + spec["name"])
    proposal_js = Path(__file__).with_name("proposal_editor.js").read_text()
    page = template.replace("/* PROPOSAL_EDITOR */", proposal_js)
    path.write_text(page.replace("BOARD_EDITOR_DATA", json.dumps(data).replace("<", "\\u003c")), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="write standalone HTML without opening a browser")
    parser.add_argument("--port", type=int, default=8746)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    output = args.output or Path(tempfile.mkdtemp(prefix="n-time-")) / "layout.html"
    build(output)
    print(output.resolve())
    if not args.output:
        with editor_server(output.read_bytes(), args.port) as server:
            url = "http://" + server.authority
            print(url, flush=True)
            if not args.no_browser:
                webbrowser.open(url)
            server.serve_forever()
