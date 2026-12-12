"""Read the GitHub contribution calendar as an anonymous visitor."""

import re
import time
from datetime import date, timedelta
from html.parser import HTMLParser
from http.client import HTTPException
from pathlib import Path
from urllib.request import Request, urlopen


URL = "https://github.com/users/sunshine-code8/contributions"
COUNT = re.compile(r"^(No|[0-9]+(?:,[0-9]{3})*)\s+contributions?\s+on\s+")


def _fetch() -> str:
    request = Request(URL, headers={
        "Accept-Language": "en-US,en;q=0.9",
        "User-Agent": "sunshine-code8-profile/1.0",
    })
    for attempt in range(3):
        try:
            with urlopen(request, timeout=20) as response:
                return response.read().decode("utf-8")
        except (OSError, HTTPException):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


class _Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}
        self.counts = {}
        self.target = None
        self.label = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "td" and "data-date" in attrs:
            key = attrs.get("id")
            if not key or key in self.days:
                raise ValueError("Missing or duplicate calendar cell ID")
            self.days[key] = date.fromisoformat(attrs["data-date"])
        elif tag == "tool-tip":
            self.target = attrs.get("for")
            self.label = []

    def handle_data(self, data):
        if self.target:
            self.label.append(data)

    def handle_endtag(self, tag):
        if tag != "tool-tip" or not self.target:
            return
        match = COUNT.match("".join(self.label).strip())
        if match:
            if self.target in self.counts:
                raise ValueError("Duplicate daily contribution count")
            value = match.group(1)
            self.counts[self.target] = 0 if value == "No" else int(value.replace(",", ""))
        self.target = None


def load_calendar(path=None) -> dict[date, int]:
    """Return the latest 365 consecutive dates, oldest first."""
    calendar = _Calendar()
    calendar.feed(_fetch() if path is None else Path(path).read_text(encoding="utf-8"))
    calendar.close()
    if calendar.days.keys() != calendar.counts.keys():
        raise ValueError("Calendar cells and daily counts do not match")

    # GitHub groups cells by weekday and may pad the year to a full week.
    days = sorted((day, calendar.counts[key]) for key, day in calendar.days.items())
    if not 365 <= len(days) <= 372:
        raise ValueError("Unexpected number of days in annual contribution calendar")
    if any(b[0] - a[0] != timedelta(days=1) for a, b in zip(days, days[1:])):
        raise ValueError("Duplicate or missing calendar date")
    return dict(days[-365:])
