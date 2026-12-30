"""Public Hugging Face downloads shared by the README and the monthly chart."""
from pathlib import Path
import re

import requests

USERNAME = "tyang816"


def read_lines(filepath):
    rows = [s.strip() for s in Path(filepath).read_text(encoding="utf-8").splitlines()
            if s.strip() and not s.lstrip().startswith("#")]
    if not rows or any(not re.fullmatch(r"[\w-]+/[\w.-]+", s) for s in rows):
        raise ValueError(f"Invalid repository list: {filepath}")
    return rows


def list_repos(kind, owner):
    # One paginated request per owner and type instead of one per repository.
    base = f"https://huggingface.co/api/{kind}"
    url = f"{base}?author={owner}&expand=downloadsAllTime&expand=downloads"
    seen = set()
    while url:
        if url in seen or not url.startswith(base + "?"):
            raise ValueError("Unexpected Hugging Face pagination")
        seen.add(url)
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        rows = response.json()
        if not isinstance(rows, list):
            raise ValueError(f"Invalid {kind} listing for {owner}")
        yield from rows
        url = response.links.get("next", {}).get("url")


def sum_downloads(kind, extras, metric):
    requested = {name.casefold() for name in extras}
    # The Hub's author filter is case-sensitive. Normalize only for matching.
    owners = {USERNAME: USERNAME}
    for repo in extras:
        author = repo.split("/")[0]
        owners.setdefault(author.casefold(), author)
    counts = {}
    for owner, author in owners.items():
        for row in list_repos(kind, author):
            key = row["id"].casefold()
            if not key.startswith(owner + "/"):
                raise ValueError(f"Unexpected owner for {key}")
            if owner != USERNAME and key not in requested:
                continue
            value = row.get(metric)
            if type(value) is not int or value < 0:
                raise ValueError(f"Missing {metric} for {key}")
            counts[key] = value

    missing = requested - counts.keys()
    if missing or not any(key.startswith(USERNAME + "/") for key in counts):
        raise ValueError(f"Incomplete {kind} response. Missing repositories: {sorted(missing)}")
    print(f"HF {kind}: {len(counts)} distinct repositories, {sum(counts.values()):,} {metric}")
    return sum(counts.values())


def get_hf_downloads(*, monthly=False):
    # Hub downloads is a rolling 30-day count. Only the badges use downloadsAllTime.
    metric = "downloads" if monthly else "downloadsAllTime"
    return (sum_downloads("models", read_lines("extra_hf_models.txt"), metric),
            sum_downloads("datasets", read_lines("extra_hf_datasets.txt"), metric))
