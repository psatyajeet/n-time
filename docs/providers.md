# Adding a transit provider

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

1. Add a provider entry in [device/providers.py](../device/providers.py) and a reader beside it. The URL builder receives one row and the provider’s optional token. The reader receives the response, all rows sharing it, and a watchdog callback for long reads. Return one result per row in order. Use seconds remaining for `arrivals` and an integer or `None` for counts.
2. Set `group` to the fields that identify one request, such as `("station", "line")`. An empty tuple shares one request across the service. Set `interval` in seconds. For a quota shared across requests, `shared_quota` multiplies that interval by the number of distinct requests. If authentication is required, set `token` to the private environment variable name.
3. Set the editor name, metrics, optional route and directions, and catalog key. Add or reuse a directory in `tools/stations.json` with entries like `["Station name", "id", ["L"]]`. Rebuild with `python3 tools/layout_editor.py --output "Open board editor.html"`. The service appears under **More options** and in the text editor’s available services.
4. Add a representative response fixture and check the exported layout with `--layout`. Run `python3 -m unittest discover -s tests`. [The provider tests](../tests/test_provider_runtime.py) show a fourth service using the same scheduler. If you split out a new device module, include it in `tools/firmware_files.py`.
