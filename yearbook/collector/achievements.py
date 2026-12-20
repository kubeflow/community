"""Public, deterministic achievement rules. Titles are celebratory, not role assignments."""
RULES = [
    ("First Step", "🌱", "First merged PR in the configured repositories (per the cohort file) falls in this edition's year."),
    ("Rising Star", "🏅", "First Step plus at least 3 merged PRs and 4 active weeks."),
    ("Pillar of Kubeflow", "👑", "Top 5% of merged-PR authors or reviewers (at least 20 eligible people) and 20 active weeks."),
    ("Review Champion", "🛡️", "At least 10 reviewed PRs and top 10% of reviewers (at least 10 eligible people)."),
    ("Community Mentor", "🌟", "Reviewed PRs from at least 3 distinct first-time merged-PR authors this year; a proxy for welcoming newcomers, not proof of mentorship."),
    ("Master Architect", "🏛️", "At least 5 merged PRs touching core component areas (Pipelines, Trainer, Katib, Notebooks, Model Registry, Spark Operator) across at least 2 of them; a path-based proxy, not a formal architect role."),
    ("Bug Hunter", "🐛", "At least 1 bug-labelled issue opened or bug-labelled PR merged during the edition."),
    ("Knowledge Keeper", "📚", "At least 1 merged or reviewed PR in the Docs area."),
    ("Silent Hero", "💎", "At least 5 reviewed PRs and at most 2 merged PRs."),
    ("Bridge Builder", "🌉", "At least 2 merged/reviewed PR contributions in each of 3 distinct named areas."),
    ("Constant Force", "🔥", "Contributed in at least 30 distinct ISO calendar weeks."),
    ("Open Source Explorer", "✨", "Participation recognition for contributors who do not qualify for another achievement."),
]
DOCS_AREA = "Docs"


def catalog():
    return [{"name": name, "icon": icon, "rule": rule} for name, icon, rule in RULES]


def award(row):
    s = row["stats"]

    def top(metric, percent, population):
        rank = row["ranks"].get(metric, {})
        return rank.get("population", 0) >= population and rank.get("top_percent", 101) <= percent
    first = row["newcomer"]
    areas = {x["name"]: x["count"] for x in row["components"]}
    eligible = {
        "First Step": first,
        "Rising Star": first and s["merged"] >= 3 and s["weeks"] >= 4,
        "Pillar of Kubeflow": s["weeks"] >= 20 and (top("merged", 5, 20) or top("reviewed", 5, 20)),
        "Review Champion": s["reviewed"] >= 10 and top("reviewed", 10, 10),
        "Community Mentor": s["newcomers"] >= 3,
        "Master Architect": s.get("architecture_prs", 0) >= 5 and s.get("architecture_areas", 0) >= 2,
        "Bug Hunter": s.get("bug_reports", 0) + s.get("bug_fixes", 0) >= 1,
        "Knowledge Keeper": areas.get(DOCS_AREA, 0) >= 1,
        "Silent Hero": s["reviewed"] >= 5 and s["merged"] <= 2,
        "Bridge Builder": sum(v >= 2 for k, v in areas.items() if k != "Other contributions") >= 3,
        "Constant Force": s["weeks"] >= 30,
    }
    return [name for name, _, _ in RULES if eligible.get(name)] or ["Open Source Explorer"]
