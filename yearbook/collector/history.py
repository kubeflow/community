"""Copy committed per-year history (data/history/YYYY.json) into the site, minus opted-out people."""
import json, re, sys
from pathlib import Path
from aggregate import load_optout


def sync(src: Path, dst: Path, optout=()):
    out = {x.lower() for x in optout}
    dst.mkdir(parents=True, exist_ok=True)
    years = []
    for f in sorted(src.glob("????.json")):
        if not re.fullmatch(r"\d{4}", f.stem):
            continue
        h = json.loads(f.read_text(encoding="utf-8"))
        for rows in list(h["boards"].values()) + [h["newcomers"]]:
            rows[:] = [r for r in rows if r["login"].lower() not in out]
        (dst / f.name).write_text(json.dumps(h, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        years.append(f.stem)
    (dst / "index.json").write_text(json.dumps(sorted(years, reverse=True)))
    return years


if __name__ == "__main__":
    src, dst, optout = map(Path, sys.argv[1:4])
    print("history:", sync(src, dst, load_optout(optout)))
