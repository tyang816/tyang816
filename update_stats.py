import requests
from huggingface_hub import HfApi
from pathlib import Path

USERNAME = "tyang816"
GITHUB_ORGS = ["SpiriteinTech"]
README_PATH = "README.md"

GITHUB_REPO_FILE = "extra_github_repos.txt"
HF_MODEL_FILE = "extra_hf_models.txt"
HF_DATASET_FILE = "extra_hf_datasets.txt"

def read_lines(filepath):
    path = Path(filepath)
    if not path.exists():
        return []
    with open(path, "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]

def list_public_repos(owner, org=False):
    repos = []
    page = 1
    base = "orgs" if org else "users"
    while True:
        url = f"https://api.github.com/{base}/{owner}/repos"
        response = requests.get(
            url,
            params={"per_page": 100, "page": page, "type": "public" if org else "owner"},
        )
        data = response.json()
        if isinstance(data, dict) and "message" in data:
            raise Exception(f"GitHub API error for {owner}: {data['message']}")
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
        resp = requests.get(repo_url)
        if resp.status_code == 200:
            add_repo(resp.json())
        else:
            print(f"⚠️ Failed to fetch {full_name}: {resp.status_code}")

    return total_stars, total_forks

# `downloads` 是近 30 天；累计下载必须显式展开 downloadsAllTime。
HF_DOWNLOAD_EXPAND = ["downloadsAllTime"]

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

def all_time_downloads(info, repo_id):
    total = getattr(info, "downloads_all_time", None)
    if total is None:
        raise ValueError(f"Hugging Face did not return downloadsAllTime for {repo_id}")
    return int(total)

def get_hf_downloads(username, extra_models, extra_datasets):
    api = HfApi()
    models = api.list_models(author=username, expand=HF_DOWNLOAD_EXPAND)
    datasets = api.list_datasets(author=username, expand=HF_DOWNLOAD_EXPAND)

    seen_models = set()
    model_downloads = 0
    for model in models:
        seen_models.add(model.id)
        model_downloads += all_time_downloads(model, model.id)

    seen_datasets = set()
    dataset_downloads = 0
    for dataset in datasets:
        seen_datasets.add(dataset.id)
        dataset_downloads += all_time_downloads(dataset, dataset.id)

    for model_id in extra_models:
        if model_id in seen_models:
            continue
        try:
            info = api.model_info(model_id, expand=HF_DOWNLOAD_EXPAND)
            model_downloads += all_time_downloads(info, model_id)
        except Exception as e:
            print(f"⚠️ Failed to fetch model {model_id}: {e}")

    for dataset_id in extra_datasets:
        if dataset_id in seen_datasets:
            continue
        try:
            info = api.dataset_info(dataset_id, expand=HF_DOWNLOAD_EXPAND)
            dataset_downloads += all_time_downloads(info, dataset_id)
        except Exception as e:
            print(f"⚠️ Failed to fetch dataset {dataset_id}: {e}")

    return model_downloads, dataset_downloads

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
            lines[i] = f"![Total Model Downloads](https://img.shields.io/badge/Total%20Model%20Downloads-{model_label}-orange?logo=huggingface&style=flat-square) <!-- 🔄 total_hf_models -->\n"
        if "<!-- 🔄 total_hf_datasets -->" in line:
            lines[i] = f"![Total Dataset Downloads](https://img.shields.io/badge/Total%20Dataset%20Downloads-{dataset_label}-orange?logo=huggingface&style=flat-square) <!-- 🔄 total_hf_datasets -->\n"
        
        
    with open(README_PATH, "w", encoding="utf-8") as f:
        f.writelines(lines)

if __name__ == "__main__":
    try:
        extra_repos = read_lines(GITHUB_REPO_FILE)
        extra_models = read_lines(HF_MODEL_FILE)
        extra_datasets = read_lines(HF_DATASET_FILE)

        stars, forks = get_github_stats(USERNAME, extra_repos, GITHUB_ORGS)
        model_downloads, dataset_downloads = get_hf_downloads(USERNAME, extra_models, extra_datasets)

        update_readme(stars, forks, model_downloads, dataset_downloads)
        print(
            f"✅ Updated README.md — ⭐ {format_star_count(stars)}, 🍴 {forks}, "
            f"🤗 Models: {model_downloads} ({format_download_count(model_downloads)}), "
            f"📊 Datasets: {dataset_downloads} ({format_download_count(dataset_downloads)})"
        )
    except Exception as e:
        print(f"❌ Error: {e}")
