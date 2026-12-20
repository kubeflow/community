"""Resolve static social preview URLs for the target GitHub Pages site."""
import html
import os
import sys
from pathlib import Path


def public_base_url(repository, override=""):
    owner, repo = repository.split("/", 1)
    owner = owner.lower()
    if override.strip():
        return override.strip().rstrip("/") + "/"
    path = "" if repo.lower() == f"{owner}.github.io" else f"{repo}/"
    return f"https://{owner}.github.io/{path}"


def stamp_social_meta(source, repository, override=""):
    return source.replace(
        "__YEARBOOK_BASE_URL__",
        html.escape(public_base_url(repository, override), quote=True),
    )


if __name__ == "__main__":
    path = Path(sys.argv[1])
    path.write_text(stamp_social_meta(
        path.read_text(encoding="utf-8"),
        os.environ["GITHUB_REPOSITORY"],
        os.environ.get("YEARBOOK_PUBLIC_URL", ""),
    ), encoding="utf-8")
