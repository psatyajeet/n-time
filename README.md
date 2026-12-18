# N Time

A 64×32 LED board for Bay Area transit arrivals, Lyft bike availability, or NYC subway countdowns.

![N Judah LED board showing the next two trains in each direction](docs/board-photo-wide.jpg)

## Set up with Claude Code, Codex, or another coding agent

Copy and paste this prompt into your coding agent.

```text
Help me build https://github.com/psatyajeet/n-time. Download it and
read the README first. Ask what computer I use and what I want to
display. Help me find my stations and choose a layout.
Check that I have Python 3.11 or newer. Give me the exact setup
command to run in my own terminal, where I'll enter any required token and
Wi-Fi password. Don't ask for them in chat or open .env or
settings.toml. Once setup is saved, run the preview and check the
directions with me before I buy parts. Then walk me through the
hardware one step at a time.
```

## Try it yourself

[Download the ZIP](https://github.com/psatyajeet/n-time/archive/refs/heads/main.zip), unzip it, and double-click **Open board editor.html**. The editor works offline with sample data.

Choose your stations and drag the fields into place. Click **Use this layout & download**, then move `layout.json` next to this README.

For **live data**, open a terminal in the project folder and run the commands below with [Python 3.11+](https://www.python.org/downloads/). On Windows, use `py -3` instead of `python3`. Bay Area transit needs a [free 511 token](https://511.org/open-data/token) and [stop IDs](https://511.org/travel/transit/stop-id).

```sh
python3 tools/setup.py
python3 -m muni_board --layout layout.json
```

[More layout options and live previews](docs/layouts.md)

## Set up the display

1. Gather the [parts](SHOPPING_CHECKLIST.md) and [connect the MatrixPortal M4 to the panel](https://learn.adafruit.com/adafruit-matrixportal-m4/prep-the-matrixportal) with power disconnected.
2. Connect the board to your computer with a USB-C data cable. Press [Reset](https://learn.adafruit.com/adafruit-matrixportal-m4/install-circuitpython) twice quickly. Drag the [CircuitPython .uf2 file](https://circuitpython.org/board/matrixportal_m4/) onto `MATRIXBOOT`. Wait for `CIRCUITPY` to appear.
3. Unzip the [Adafruit .mpy library bundle](https://circuitpython.org/libraries) matching your CircuitPython major version. Run this from the project folder, replacing the path with the folder containing `lib`.

   ```sh
   python3 tools/setup.py --prepare "/path/to/unzipped-bundle"
   ```

4. Enter your 2.4 GHz Wi-Fi details when prompted. Copy the contents of the generated `N-Time-board-…` folder onto `CIRCUITPY`, **copying `code.py` last**. Keep the folder private. It contains your Wi-Fi password and any 511 token.

[Board checks and troubleshooting](BUILD_CHECKLIST.md) · [Adding a transit provider](docs/providers.md)
