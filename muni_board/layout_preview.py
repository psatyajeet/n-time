"""Run an exported layout with the device scheduler and a desktop HTTP transport."""

import json
import os
import sys
import time
from urllib.request import Request, urlopen

from device.board_design import load_design
from device.readings import schedule
from device.row_sources import credential_keys

from .settings import SettingsError, load_env_file


class Response:
    def __init__(self, stream):
        self.stream = stream
        self.status_code = stream.status

    def json(self):
        return json.load(self.stream)

    def iter_content(self, size):
        return iter(lambda: self.stream.read(size), b"")

    def close(self):
        self.stream.close()


class Session:
    def get(self, url, headers, timeout):
        return Response(urlopen(Request(url, headers=headers), timeout=timeout))


def preview(path, args):
    load_env_file()
    try:
        config = load_design(os.getenv, path)
        polls = schedule(config["stops"])
        credentials = {key: os.getenv(key) for key in credential_keys(config["stops"])}
        for key, value in credentials.items():
            if not value:
                raise SettingsError(key + " is required for this layout")
        timeout = int(os.getenv("BOARD_HTTP_TIMEOUT_SECONDS", "15"))
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise SettingsError(f"Cannot preview {path}: {error}") from error

    session = Session()
    while True:
        for poll in polls:
            if poll.due > time.monotonic():
                continue
            try:
                poll.refresh(session, credentials, time.monotonic, timeout=timeout)
            except Exception as error:
                # HTTP exceptions can contain a URL with a private API token.
                print(
                    f"{poll.rows[0]['label']} refresh failed ({type(error).__name__})",
                    file=sys.stderr,
                )
        now = time.monotonic()
        pairs = {key: pair for poll in polls for key, pair in poll.pairs(now)}
        errors = {
            row["key"]: poll.status(now) for poll in polls if poll.failed for row in poll.rows
        }
        rows = [
            {
                "label": row["label"],
                "source": row["source"],
                "station": row["station"],
                "metric": row["metric"],
                "value": pairs[row["key"]][0],
                "following": pairs[row["key"]][1],
                "error": errors.get(row["key"]),
            }
            for row in config["stops"]
        ]
        if args.json:
            print(
                json.dumps({"title": config["title"], "badge": config["badge"], "rows": rows}),
                flush=True,
            )
        else:
            print(config["badge"], config["title"])
            for row in rows:
                print(row["label"], row["value"], row["following"], flush=True)
        if not args.watch:
            return int(bool(errors))
        time.sleep(max(0, min(poll.due for poll in polls) - time.monotonic()))
