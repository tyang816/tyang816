import os
import requests

from hf_stats import USERNAME, get_hf_downloads, read_lines

GITHUB_ORGS = ["SpiriteinTech"]
README_PATH = "README.md"
GITHUB_REPO_FILE = "extra_github_repos.txt"


def github_get(url, **kwargs):
    token = os.environ.get("GITHUB_TOKEN")
    headers = {"Authorization": "Bearer " + token} if token else {}
    response = requests.get(url, headers=headers, timeout=30, **kwargs)
    response.raise_for_status()
    return response.json()


def list_public_repos(owner, org=False):
    repos = []
    page = 1
    base = "orgs" if org else "users"
    while True:
        url = f"https://api.github.com/{base}/{owner}/repos"
        data = github_get(
            url,
            params={"per_page": 100, "page": page, "type": "public" if org else "owner"},
        )
        if not data:
            break
        repos.extend(data)
        if len(data) < 100:
            break
        page += 1
    return repos

def get_github_stats(username, extra_repos, orgs):
    total_stars = 0
    total_forks = 0
    seen = set()

    def add_repo(repo):
        nonlocal total_stars, total_forks
        full_name = repo.get("full_name", "").lower()
        if not full_name or full_name in seen:
            return
        seen.add(full_name)
        total_stars += repo.get("stargazers_count", 0)
        total_forks += repo.get("forks_count", 0)

    for repo in list_public_repos(username):
        add_repo(repo)

    for org in orgs:
        for repo in list_public_repos(org, org=True):
            add_repo(repo)

    for full_name in extra_repos:
        if full_name.lower() in seen:
            continue
        owner, repo_name = full_name.split("/")
        repo_url = f"https://api.github.com/repos/{owner}/{repo_name}"
        add_repo(github_get(repo_url))

    return total_stars, total_forks


def format_star_count(count):
    return f"{int(count):,}"

def format_download_count(count):
    """超过 1000 显示 k，超过 1000000 显示 M，保留一位小数并去掉末尾 .0。"""
    count = int(count or 0)
    if count >= 1_000_000:
        scaled, suffix = count / 1_000_000, "M"
    elif count >= 1_000:
        scaled, suffix = count / 1_000, "k"
    else:
        return str(count)
    # 四舍五入后跨过 1000k 时直接显示成 M，避免出现 1000k。
    if suffix == "k" and scaled >= 999.95:
        scaled, suffix = count / 1_000_000, "M"
    text = f"{scaled:.1f}".rstrip("0").rstrip(".")
    return f"{text}{suffix}"

def update_readme(stars, forks, model_downloads, dataset_downloads):
    star_label = format_star_count(stars).replace(",", "%2C")
    model_label = format_download_count(model_downloads)
    dataset_label = format_download_count(dataset_downloads)

    with open(README_PATH, "r", encoding="utf-8") as f:
        lines = f.readlines()

    for i, line in enumerate(lines):
        if "<!-- 🔄 stars -->" in line:
            lines[i] = f"![Total Stars](https://img.shields.io/badge/Stars-{star_label}-blue?logo=github&style=flat-square) <!-- 🔄 stars -->\n"
        if "<!-- 🔄 forks -->" in line:
            lines[i] = f"![Total Forks](https://img.shields.io/badge/Forks-{forks}-blue?logo=github&style=flat-square) <!-- 🔄 forks -->\n"
        if "<!-- 🔄 total_hf_models -->" in line:
            lines[i] = f"![Model Downloads](https://img.shields.io/badge/Model%20Downloads-{model_label}-orange?logo=huggingface&style=flat-square) <!-- 🔄 total_hf_models -->\n"
        if "<!-- 🔄 total_hf_datasets -->" in line:
            lines[i] = f"![Dataset Downloads](https://img.shields.io/badge/Dataset%20Downloads-{dataset_label}-orange?logo=huggingface&style=flat-square) <!-- 🔄 total_hf_datasets -->\n"


    with open(README_PATH, "w", encoding="utf-8") as f:
        f.writelines(lines)

if __name__ == "__main__":
    extra_repos = read_lines(GITHUB_REPO_FILE)
    stars, forks = get_github_stats(USERNAME, extra_repos, GITHUB_ORGS)
    model_downloads, dataset_downloads = get_hf_downloads()
    update_readme(stars, forks, model_downloads, dataset_downloads)
    print(f"Updated README with {stars:,} stars and {forks:,} forks.")
