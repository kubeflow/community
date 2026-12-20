"""Decide whether a workflow run may collect and publish, using UTC dates.

- schedule:           only in December, current UTC year.
- workflow_dispatch:  any time, but the year must be given explicitly (one-off edition).
- anything else:      never (push/PR runs only test).
"""
import os
from datetime import datetime, timezone

FIRST_YEAR = 2017  # Kubeflow's first commits; earlier years are meaningless.


def publication_window(now: datetime, event: str, requested_year: str = "") -> dict[str, str]:
    utc = now.astimezone(timezone.utc)
    if event == "schedule":
        if utc.month != 12:
            return {"publish": "false"}
        return {"publish": "true", "year": str(utc.year)}
    if event == "workflow_dispatch":
        if not requested_year.strip().isdigit():
            raise ValueError("workflow_dispatch requires an explicit numeric 'year' input")
        year = int(requested_year)
        if not FIRST_YEAR <= year <= utc.year:
            raise ValueError(f"year must be between {FIRST_YEAR} and {utc.year}")
        return {"publish": "true", "year": str(year)}
    return {"publish": "false"}


if __name__ == "__main__":
    result = publication_window(datetime.now(timezone.utc), os.environ["EVENT_NAME"],
                                os.environ.get("REQUESTED_YEAR", ""))
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
        for key, value in result.items():
            print(f"{key}={value}", file=output)
    if result["publish"] == "false":
        print("Not a publishing run (outside December UTC, or not a schedule/dispatch trigger).")
