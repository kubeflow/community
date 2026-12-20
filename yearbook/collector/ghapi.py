"""Minimal GitHub GraphQL client with retry/backoff, plus date-windowed search.

GitHub search returns at most 1000 hits per query, so `search_nodes` splits the
date range in half until every window fits. Nothing here pages "all history".
"""
import json, os, time
from datetime import datetime, timedelta, timezone
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ISO = "%Y-%m-%dT%H:%M:%SZ"
RETRY_STATUS = (403, 429, 500, 502, 503, 504)
MAX_ATTEMPTS = 8

ACTOR = "login avatarUrl ... on User { id name } __typename"
PAGE = "pageInfo { hasNextPage endCursor }"


def actor(a):
    if not a:
        return None
    return {"id": a.get("id"), "login": a["login"], "name": a.get("name"),
            "avatar": a.get("avatarUrl"), "kind": a.get("__typename")}


class GitHub:
    def __init__(self, token=None, opener=urlopen, sleep=time.sleep):
        self.token = token or os.getenv("GH_TOKEN") or os.getenv("GITHUB_TOKEN")
        if not self.token:
            raise RuntimeError("GH_TOKEN or GITHUB_TOKEN is required")
        self.opener, self.sleep = opener, sleep

    def query(self, query, variables=None):
        req = Request("https://api.github.com/graphql",
                      data=json.dumps({"query": query, "variables": variables or {}}).encode(),
                      headers={"Authorization": "Bearer " + self.token, "Content-Type": "application/json",
                               "User-Agent": "kubeflow-yearbook", "Accept": "application/json"})
        for attempt in range(MAX_ATTEMPTS):
            last = attempt == MAX_ATTEMPTS - 1
            try:
                with self.opener(req, timeout=90) as response:
                    payload = json.load(response)
                errors = payload.get("errors")
                if errors:
                    if any(e.get("type") == "RATE_LIMITED" for e in errors) and not last:
                        self._wait(min(60 * (attempt + 1), 900), "GraphQL rate limit")
                        continue
                    raise RuntimeError("GraphQL failed: " + json.dumps(errors))
                return payload["data"]
            except HTTPError as e:
                if e.code not in RETRY_STATUS or last:
                    raise
                delay = max(2 ** attempt, int(e.headers.get("Retry-After") or 0))
                if e.headers.get("X-RateLimit-Remaining") == "0":
                    delay = max(delay, int(e.headers.get("X-RateLimit-Reset") or 0) - int(time.time()) + 2)
                self._wait(min(delay, 900), f"HTTP {e.code}")
            except (TimeoutError, URLError):
                if last:
                    raise
                self._wait(2 ** attempt, "network error")

    def _wait(self, seconds, why):
        print(f"{why}; retrying in {seconds}s", flush=True)
        self.sleep(seconds)


def _t(s):
    return datetime.strptime(s, ISO).replace(tzinfo=timezone.utc)


def search_nodes(api, base, qualifier, start, end, selection, size=50):
    """Yield every node matching `base` with `qualifier:start..end` (ISO timestamps).

    `selection` is a GraphQL selection applied to each hit, e.g. "... on PullRequest { id }".
    """
    q = """query($q:String!, $n:Int!, $cursor:String) {
      search(query:$q, type:ISSUE, first:$n, after:$cursor) {
        issueCount nodes { %s } %s } }""" % (selection, PAGE)
    stack = [(start, end)]
    while stack:
        a, b = stack.pop()
        query = f"{base} {qualifier}:{a}..{b}"
        cursor, first_page = None, True
        while True:
            s = api.query(q, {"q": query, "n": size, "cursor": cursor})["search"]
            if first_page and s["issueCount"] > 1000 and _t(b) - _t(a) >= timedelta(seconds=2):
                mid = _t(a) + (_t(b) - _t(a)) / 2
                mid = mid.replace(microsecond=0)
                stack += [(( mid + timedelta(seconds=1)).strftime(ISO), b), (a, mid.strftime(ISO))]
                break
            if first_page and s["issueCount"] > 1000:
                print(f"WARNING: >1000 hits within one second for {query}; truncated", flush=True)
            first_page = False
            yield from (n for n in s["nodes"] if n)
            if not s["pageInfo"]["hasNextPage"]:
                break
            cursor = s["pageInfo"]["endCursor"]
