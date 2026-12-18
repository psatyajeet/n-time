# Layouts and live previews

Run commands from the [project folder](../README.md). On Windows, use `py -3` in place of `python3`.

Data comes from [511](https://511.org), [Lyft Bike’s Bay Area GBFS feed](https://lyftbikes.com/system-data), and [MTA subway arrivals via SubwayInfo.nyc](https://subwayinfo.nyc/docs).

## Live preview

For Bay Area transit only, get a [free 511 token](https://511.org/open-data/token) and [look up your two stop IDs](https://511.org/travel/transit/stop-id). Choose the direction for each stop. Opposite sides of the same street can have different IDs. Use `SF` for Muni.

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

Choose **Download layout**. After [installing the firmware](../README.md#set-up-the-display), copy the downloaded `layout.json` to the top of the `CIRCUITPY` drive and press Reset once. Open the same file in the editor to revise it. Older settings-only boards can return to their preset by renaming the file to `layout-backup.json` and restarting. If `BOARD_SOURCE` is `rows`, keep the matching layout and settings together or rerun setup. Existing boards can also keep their original **Classic** layout.
