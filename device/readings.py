"""Shared polling and freshness rules. All timestamps use a monotonic clock."""

try:
    from .muni_logic import arrival_pair_texts
    from .providers import PROVIDERS, fetch_group
    from .row_sources import scheduled_groups
except (ImportError, ValueError):
    from muni_logic import arrival_pair_texts
    from providers import PROVIDERS, fetch_group
    from row_sources import scheduled_groups

STALE_SECONDS = 600
EXPIRED_SECONDS = 1800


class Poll:
    """One request, its deadlines, and its last complete result."""

    def __init__(self, rows, interval):
        self.rows = rows
        self.interval = interval
        self.due = 0
        self.updated = None
        self.failed = False
        self.values = [None] * len(rows)

    def refresh(self, session, credentials, clock, tick=lambda: None, timeout=5):
        token = PROVIDERS[self.rows[0]["source"]].get("token")
        try:
            self.values = fetch_group(session, credentials.get(token), self.rows, tick, timeout)
            self.updated = clock()
            self.failed = False
        except Exception:
            self.failed = True
            raise
        finally:
            self.due = clock() + self.interval

    def status(self, now):
        if self.updated is None or now - self.updated > EXPIRED_SECONDS:
            return "NO DATA"
        if self.failed and now - self.updated > STALE_SECONDS:
            return "STALE"
        return "API ERR" if self.failed else ""

    def pairs(self, now):
        status = self.status(now)
        for row, value in zip(self.rows, self.values):
            if status in ("NO DATA", "STALE"):
                pair = (status, "")
            elif row["metric"] == "arrivals":
                pair = arrival_pair_texts(value, now - self.updated)
            else:
                pair = ("--" if value is None else str(value), "")
            yield row["key"], pair


def schedule(rows):
    return [Poll(group, interval) for group, interval in scheduled_groups(rows)]
