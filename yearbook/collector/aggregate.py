"""Pure, deterministic aggregation. All timestamps are UTC ISO-8601."""
from collections import Counter
from datetime import datetime
from fnmatch import fnmatchcase
from functools import lru_cache
import math
import re
from achievements import award, catalog

BUG_LABEL = re.compile(r"^(?:(?:kind|type)[/: -]+)?bug$", re.I)

def bug_labelled(item):
    return any(BUG_LABEL.fullmatch(label.strip()) for label in item.get("labels", []))

COMMAND = re.compile(r"^\s*/(?:lgtm|approve)(?:\s*$|\s+[^\r\n]+$)", re.M | re.I)
CANCEL = re.compile(r"^\s*/(?:lgtm|approve)\s+cancel\s*$", re.M | re.I)

def load_optout(path):
    """One GitHub login per line; blank lines and #-comments ignored; case-insensitive."""
    try:
        lines = open(path, encoding="utf-8").read().splitlines()
    except FileNotFoundError:
        return set()
    return {l.split("#")[0].strip().lstrip("@").lower() for l in lines if l.split("#")[0].strip()}


def is_bot(login, patterns):
    login = login.lower()
    # Brackets are literal in logins ("dependabot[bot]"); don't let fnmatch read them as character classes.
    return login.endswith("[bot]") or any(fnmatchcase(login, p.lower().replace("[", "[[]")) for p in patterns)


def make_human(config, optout=()):
    """Predicate for 'a real person who has not opted out'. Applied to every actor."""
    bots, out = config.get("bots", []), {x.lower() for x in optout}
    def human(a):
        if not (a and a.get("id") and a.get("login") and a.get("kind", "User") == "User"):
            return False
        return not is_bot(a["login"], bots) and a["login"].lower() not in out
    return human


@lru_cache(maxsize=None)
def rx(pattern):
    return re.compile(pattern)

def components(pr, config):
    """Areas touched by a PR, per file. A file with no path match (or only peripheral matches such as
    Docs/Tests) is attributed to its repo's default area, so e.g. every core trainer file counts as Trainer."""
    repo = pr["repo"]
    exclusive = config.get("repo_exclusive", {})
    if repo in exclusive:
        return [exclusive[repo]]
    default = config.get("repo_areas", {}).get(repo)
    peripheral = set(config.get("peripheral_areas", []))
    comps = config["components"]
    areas = set()
    for path in pr.get("files") or [""]:
        hits = {name for name, pats in comps.items() if path and any(rx(p).search(path) for p in pats)}
        if default and not (hits and hits <= peripheral):
            hits.add(default)
        areas |= hits
    return sorted(areas) or ["Other contributions"]


def aggregate(prs, issues, config, start, end, cohort, optout=()):
    """`cohort` maps lowercase login -> date (YYYY-MM-DD) of that person's first merged PR before the year,
    from data/cohort.json. A contributor is a newcomer if they merged this year and are not in it."""
    human = make_human(config, optout)
    core_areas = set(config.get("core_areas", []))
    profiles = {}
    first = {}
    def in_year(t):
        return bool(t and start <= t <= end)
    def remember(actor):
        if not human(actor):
            return None
        uid = actor["id"]
        p = profiles.setdefault(uid, dict(id=uid, login=actor["login"], name=actor.get("name") or actor["login"],
             avatar=actor.get("avatar"), merged=set(), opened=set(), reviewed=set(), approved=set(), issues=set(),
             weeks=set(), collaborators=Counter(), newcomers=set(), components=Counter(),
             additions=0, deletions=0, first_reviewer=None, earliest_activity=None,
             bug_reports=set(), bug_fixes=set(), architecture_prs=set(), architecture_areas=set()))
        return p
    def activity(p, date):
        if not p or not in_year(date):
            return
        y, w, _ = datetime.fromisoformat(date.replace("Z","+00:00")).isocalendar()
        p["weeks"].add((y,w))
        if p["earliest_activity"] is None or date < p["earliest_activity"]:
            p["earliest_activity"] = date
    # Earliest merged PR this year per person. Anything before the year comes from the cohort file.
    for pr in prs:
        a = pr.get("author")
        t = pr.get("merged")
        if human(a) and in_year(t):
            old = first.get(a["id"])
            if old is None or (t,pr["key"]) < (old["merged"],old["key"]):
                first[a["id"]] = pr
    seen_before = {login for login, d in cohort.items() if d < start[:10]}
    new_ids = {uid for uid, pr in first.items() if pr["author"]["login"].lower() not in seen_before}
    for pr in prs:
        key = pr["key"]
        author = pr.get("author")
        a = remember(author) if in_year(pr.get("created")) or in_year(pr.get("merged")) else None
        areas = components(pr, config)
        if a and in_year(pr.get("created")):
            a["opened"].add(key); activity(a, pr["created"])
        if a and in_year(pr.get("merged")):
            a["merged"].add(key); activity(a, pr["merged"]); a["components"].update(areas)
            a["additions"] += pr.get("additions", 0); a["deletions"] += pr.get("deletions", 0)
            if bug_labelled(pr):
                a["bug_fixes"].add(key)
            core = set(areas) & core_areas
            if core:
                a["architecture_prs"].add(key); a["architecture_areas"].update(core)
        reviewers = {}
        for e in pr.get("reviews", []):
            actor = e.get("actor")
            if not human(actor) or (human(author) and actor["id"] == author["id"]) or not in_year(e.get("date")):
                continue
            if e.get("state") == "PENDING":
                continue
            reviewers.setdefault(actor["id"], []).append(e)
        for e in pr.get("comments", []):
            actor = e.get("actor")
            if not human(actor) or (human(author) and actor["id"] == author["id"]) or not in_year(e.get("date")):
                continue
            if COMMAND.search(e.get("body", "")) and not CANCEL.search(e.get("body", "")):
                reviewers.setdefault(actor["id"], []).append(dict(e, state="PROW"))
        for uid, events in reviewers.items():
            p = remember(events[0]["actor"])
            p["reviewed"].add(key); p["components"].update(areas)
            for e in events:
                activity(p, e["date"])
            if any(e.get("state") in ("APPROVED", "PROW") for e in events):
                p["approved"].add(key)
            if human(author):
                p["collaborators"][author["login"]] += 1
                if author["id"] in new_ids:
                    p["newcomers"].add(author["id"])
                if a:
                    a["collaborators"][p["login"]] += 1
        if a and a["id"] in new_ids and first[a["id"]]["key"] == key:
            # Earliest submitted review on their first merged PR.
            candidates = [e for e in pr.get("reviews", []) if human(e.get("actor")) and e["actor"]["id"] != a["id"] and e.get("date") and e["date"] <= end and e.get("state") != "PENDING"]
            if candidates:
                a["first_reviewer"] = min(candidates,key=lambda e:e["date"])["actor"]["login"]
    for issue in issues:
        if in_year(issue.get("created")) and human(issue.get("author")):
            p = remember(issue["author"]); p["issues"].add(issue["key"]); activity(p, issue["created"])
            if bug_labelled(issue): p["bug_reports"].add(issue["key"])
    rows = []
    for uid,p in profiles.items():
        if not p["weeks"]:
            continue
        f = first.get(uid) if uid in new_ids else None
        metrics = {k:len(p[k]) for k in ("merged","opened","reviewed","approved","issues","weeks","bug_reports","bug_fixes","architecture_prs","architecture_areas")}
        metrics.update(collaborators=len(p["collaborators"]), newcomers=len(p["newcomers"]), additions=p["additions"], deletions=p["deletions"])
        row = {k:p[k] for k in ("id","login","name","avatar","earliest_activity","first_reviewer")}
        row.update(stats=metrics, first={"date":f["merged"],"title":f["title"],"url":f["url"],"repo":f["repo"]} if f else None,
                   newcomer=uid in new_ids, components=[{"name":n,"count":v} for n,v in p["components"].most_common(5)],
                   collaborators=[{"login":n,"count":v} for n,v in p["collaborators"].most_common(5)], ranks={}, badges=[])
        rows.append(row)
    rows.sort(key=lambda r:r["login"].lower())
    for metric in ("merged","reviewed"):
        eligible = [r for r in rows if r["stats"][metric]>0]
        frequencies = Counter(r["stats"][metric] for r in eligible)
        higher = 0; ranks = {}; percentiles = {}
        for value,count in sorted(frequencies.items(),reverse=True):
            ranks[value] = higher+1; higher += count; percentiles[value] = math.ceil(100*higher/len(eligible))
        for r in eligible:
            rank=ranks[r["stats"][metric]]
            r["ranks"][metric]={"rank":rank,"population":len(eligible),"top_percent":percentiles[r["stats"][metric]]}
    for r in rows:
        r["badges"] = award(r)
    def board(metric):
        eligible=sorted((r for r in rows if r["stats"][metric]),key=lambda r:(-r["stats"][metric],r["login"].lower()))
        return [{"id":r["id"],"login":r["login"],"name":r["name"],"avatar":r["avatar"],"count":r["stats"][metric],"rank":r["ranks"][metric]["rank"]} for r in eligible[:20]]
    community={"contributors":len(rows),"newcomers":sum(r["newcomer"] for r in rows),"merged":sum(r["stats"]["merged"] for r in rows),"reviewed":sum(r["stats"]["reviewed"] for r in rows),"opened":sum(r["stats"]["opened"] for r in rows),"issues_opened":sum(r["stats"]["issues"] for r in rows),
               "review_definition":"Unique reviewer–PR pairs with a submitted review or positive Prow command; excludes self-reviews, bots and opted-out people.",
               "newcomer_definition":"First merged PR in the configured repositories (per the committed cohort file), not necessarily first open-source contribution."}
    return {"people":rows,"community":community,"achievement_rules":catalog(),"boards":{"merged":board("merged"),"reviewed":board("reviewed")}}
