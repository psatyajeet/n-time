# N Time

A 64×32 LED board for Bay Area transit arrivals, Lyft bike availability, or NYC subway countdowns. Choose a source and layout during setup.

![N Judah LED board showing the next two trains in each direction](docs/board-photo-wide.jpg)

Data comes from [511](https://511.org), [Lyft Bike’s Bay Area GBFS feed](https://lyftbikes.com/system-data), and [MTA subway arrivals via SubwayInfo.nyc](https://subwayinfo.nyc/docs).

## Try the board before buying parts

1. [Download the project ZIP](https://github.com/psatyajeet/n-time/archive/refs/heads/main.zip), unzip it, and double-click **Open board editor.html**. The preview works offline with sample arrivals and counts.
2. Choose **Keep Muni and add two e-bike stations** or **Set up an NYC subway board**. Search for each bike station, or pick one subway station and line for both directions. Check the readings beside the preview and drag any field to move it.
3. Choose **Use this layout & download**. Move the downloaded `layout.json` into the unzipped project folder beside this README. When you have the parts, follow [Set up the display](#set-up-the-display). Setup uses your saved station choices.

For a custom text request, see [Edit the layout visually](#edit-the-layout-visually). To check live arrivals on your laptop, use the optional terminal preview below.

## Optional terminal preview

For Bay Area transit only, get a [free 511 token](https://511.org/open-data/token) and [look up your two stop IDs](https://511.org/travel/transit/stop-id). Choose the direction for each stop. Opposite sides of the same street can have different IDs. Use `SF` for Muni.

[Download the project](https://github.com/psatyajeet/n-time/archive/refs/heads/main.zip), unzip it, and open the folder containing this README. On Mac, type `cd ` (with a space) in Terminal, drag that folder into the window, and press Return. On Windows, type `powershell` in the folder's address bar and press Enter.

Run these commands one at a time with [Python 3.11 or newer](https://www.python.org/downloads/). On Windows, use `py -3` for `python3`.

```sh
python3 tools/setup.py
python3 -m muni_board --matrix
```

Choose what the board shows:

| Source | What you choose | What appears |
| --- | --- | --- |
| Bay Area transit | Two 511 stops and routes | Arrivals at each stop |
| Lyft bikes | Search for a Bay Area station by street or station name | Available bikes and open docks. A dash means rentals or returns are unavailable. |
| NYC subway | Search for a station and choose a line | Next trains for both MTA directions, labeled N and S |

The bike and subway modes need only Wi-Fi on the board. Setup uses the laptop to find the station once. The board then fetches its own data every minute.

To check any 511 stop, replace `STOP_ID`:

```sh
python3 tools/live.py STOP_ID
```

511 setup names the rows `ROW1` and `ROW2`. To change the text on the display, edit `.env` before preparing the board:

| Setting | Length | Example |
| --- | --- | --- |
| `BOARD_BADGE` | 1 to 2 characters | `N` |
| `BOARD_TITLE` | 1 to 8 characters | `JUDAH` |
| `BOARD_ROW1_LABEL`, `BOARD_ROW2_LABEL` | 1 to 4 characters | `EAST`, `WEST` |

## Edit the layout visually

```sh
python3 tools/layout_editor.py
```

This opens a local editor in your browser. Keep the terminal running while you edit. With a signed-in Codex CLI, type a change and choose **Preview change**. For example, “Keep my Muni arrivals and add available e-bikes at Powell St BART North and Powell St BART South.” In the standalone HTML editor, to use an existing LLM chat, open **Advanced · use another chat**, copy the request, and paste its JSON reply into the editor. Click a reading under **On your board** to edit its station directly. The station setup buttons work offline.

Describe the whole board or ask for an edit in your own words. For example, “Keep one Muni arrival, show the northbound L at Bedford Av, and tell me how many docks are free at Powell St BART North.” The panel fits one to four rows. The editor preloads station directories and route choices. If the service is unclear, Codex can ask a follow-up in the same text box. Missing stations, directions, or bike metrics appear as controls in the proposal.

Review the proposed station matches, choose any missing stations or subway line, and drag the fields on the board. Counts and arrivals in the editor are samples. **Discard** restores the previous design. **Use this layout & download** saves the accepted design in this browser and downloads it for the board. Install the updated firmware once so it can read designs that include data sources.

Choose **More options**, select **Muni**, then choose **Add a row to this board** to keep both configured stops and add a third arrival row. Search by stop name or 511 stop ID, then select the route. The picker uses the [511 regional GTFS feed](https://511.org/open-data/transit).

Adding e-bikes keeps the configured transit feed and adds two Lyft e-bike counts. Asking for only e-bikes uses the two station counts as the main display. Switching to NYC subway replaces the transit source and shows both directions. Designs can be shared as a single `layout.json` file. Each board uses its own Wi-Fi credentials from setup. The station picker uses bundled snapshots of [Lyft station information](https://gbfs.lyft.com/gbfs/1.1/bay/en/station_information.json) and the [MTA station directory](https://data.ny.gov/resource/39hk-dx4f.json).

Choose **Columns** for large bike counts or whole minutes, or **Rows** for the next countdown and following train. Choose sample data, then drag a field or set its pixel coordinates, size, and color. Preview text lets you try long labels or values such as DUE. Set permanent labels in your board settings.

To check a downloaded design against live feeds, run `python3 -m muni_board --layout layout.json` from the project folder. Add `--watch` for continuous updates. Saved Muni rows use the stops in your local `.env`. You can also pick stops directly in the editor. The preview uses the same request grouping, countdowns and refresh intervals as the device.

Choose **Download layout**. After installing the firmware below, copy the downloaded `layout.json` to the top of the `CIRCUITPY` drive and press Reset once. Open the same file in the editor to revise it. Older settings-only boards can return to their preset by renaming the file to `layout-backup.json` and restarting. If `BOARD_SOURCE` is `rows`, keep the matching layout and settings together or rerun setup. Existing boards can also keep their original **Classic** layout.

## Set up the display

1. Assemble the MatrixPortal M4 and LED panel with the power disconnected. [Parts list](SHOPPING_CHECKLIST.md) · [Assembly photos](https://learn.adafruit.com/adafruit-matrixportal-m4/prep-the-matrixportal)
2. Plug the MatrixPortal into your computer with a USB-C cable that supports data. Press and release the small **Reset** button on the MatrixPortal twice quickly, like double-clicking a mouse. Its light should turn green. Look for a new drive called `MATRIXBOOT` in Finder (Mac) or File Explorer (Windows). [Photo showing the Reset button](https://learn.adafruit.com/adafruit-matrixportal-m4/install-circuitpython)
3. Download the [CircuitPython .uf2 file for the MatrixPortal M4](https://circuitpython.org/board/matrixportal_m4/) and drag it onto `MATRIXBOOT`. Wait for the board to restart. When a drive called `CIRCUITPY` appears, the installation is complete.
4. Download and unzip the [Adafruit .mpy library bundle](https://circuitpython.org/libraries) that matches the first number of your CircuitPython version (for example, **10.x .mpy** for 10.2.1). Open Terminal in the unzipped project folder. Use Python 3.11 or newer. On Windows, substitute `py -3` for `python3`. Replace the quoted example path below with the path to the unzipped folder containing `lib`.

   ```sh
   python3 tools/setup.py --prepare "/path/to/unzipped-bundle"
   ```

5. Setup reads `layout.json` beside this README. A design that includes Bay Area transit also needs your 511 token and stops. Enter your 2.4 GHz Wi-Fi name and password when prompted. Open the `N-Time-board-…` folder printed in the terminal. Open `CIRCUITPY` in a second window. Copy everything inside the generated folder except `code.py` directly into that drive, then copy `code.py` last. This starts the display. Keep the generated folder private because `settings.toml` holds your Wi-Fi password and any 511 token.

[Board checks and troubleshooting](BUILD_CHECKLIST.md)

## Adding a transit provider

For example, imagine a rail API that returns both directions in one station response. A board showing eastbound and westbound trains should make one request. The provider maps that response back to the two rows, even if the user puts westbound first.

The following example assumes a public endpoint returning `{"E": [90, 360], "W": [240]}` in seconds. Replace the example URL and adapt the reader to your feed.

```python
def read_rail(response, rows, tick):
    arrivals = response.json()
    return [sorted(arrivals[row["direction"]]) for row in rows]


PROVIDERS["rail"] = {
    "editor": {
        "name": "Example Rail",
        "catalog": "rail",
        "directions": ["E", "W"],
        "directionNames": {"E": "Eastbound", "W": "Westbound"},
        "metrics": {"arrivals": "Arrivals"},
    },
    "group": ("station",),
    "interval": 60,
    "url": lambda row, token: "https://example.org/arrivals/" + row["station"],
    "read": read_rail,
}
```

For this example, add `"rail": [["Central", "central"]]` to the station directory. If the API also needs a line, set `"route": True`, list each station’s lines, and include `"line"` in the request URL and group key.

1. Add a provider entry in [device/providers.py](device/providers.py) and a reader beside it. The URL builder receives one row and the provider’s optional token. The reader receives the response, all rows sharing it, and a watchdog callback for long reads. Return one result per row in order. Use seconds remaining for `arrivals` and an integer or `None` for counts.
2. Set `group` to the fields that identify one request, such as `("station", "line")`. An empty tuple shares one request across the service. Set `interval` in seconds. For a quota shared across requests, `shared_quota` multiplies that interval by the number of distinct requests. If authentication is required, set `token` to the private environment variable name.
3. Set the editor name, metrics, optional route and directions, and catalog key. Add or reuse a directory in `tools/stations.json` with entries like `["Station name", "id", ["L"]]`. Rebuild with `python3 tools/layout_editor.py --output "Open board editor.html"`. The service appears under **More options** and in the text editor’s available services.
4. Add a representative response fixture and check the exported layout with `--layout`. Run `python3 -m unittest discover -s tests`. [The provider tests](tests/test_provider_runtime.py) show a fourth service using the same scheduler. If you split out a new device module, include it in `tools/firmware_files.py`.

## Set up with a coding agent

```text
Help me build https://github.com/psatyajeet/n-time. Download it and
read the README first. Ask what computer I use and which data I want on the board. Help me find my stations and choose a layout.
Check that I have Python 3.11 or newer. Give me the exact setup
command to run in my own terminal, where I'll enter any required token and
Wi-Fi password. Don't ask for them in chat or open .env or
settings.toml. Once setup is saved, run the preview and check the
directions with me before I buy parts. Then walk me through the
hardware one step at a time.
```
