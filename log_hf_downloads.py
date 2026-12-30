import datetime
from pathlib import Path

import matplotlib.pyplot as plt

from hf_stats import get_hf_downloads

MODEL_LOG_FILE = "log_model_download.txt"
DATASET_LOG_FILE = "log_dataset_download.txt"
PLOT_FILE = "hf_downloads_chart.png"


def log_downloads(model_downloads, dataset_downloads):
    today = datetime.date.today().isoformat()
    for filename, value in ((MODEL_LOG_FILE, model_downloads), (DATASET_LOG_FILE, dataset_downloads)):
        path = Path(filename)
        # A re-run replaces the current month's snapshot, never sums overlapping windows.
        rows = [line for line in path.read_text().splitlines() if line and line[:7] != today[:7]]
        path.write_text("\n".join(rows + [f"{today},{value}"]) + "\n")


def draw_plot():
    def history(filename):
        rows = (line.split(",") for line in Path(filename).read_text().splitlines() if line)
        return {date[:7]: int(value) for date, value in rows}

    models, datasets = history(MODEL_LOG_FILE), history(DATASET_LOG_FILE)
    now = datetime.date.today()
    month_index = now.year * 12 + now.month - 1
    months = [divmod(i, 12) for i in range(month_index - 11, month_index + 1)]
    keys = [f"{year}-{month+1:02}" for year, month in months]
    # Keep gaps for months without a measurement.
    model_monthly_values = [models.get(key) for key in keys]
    dataset_monthly_values = [datasets.get(key) for key in keys]
    display_months = [f"{key[-2:]}/{key[:4]}" for key in keys]
    x = range(len(display_months))

    plt.figure(figsize=(12, 6))

    # 设置样式
    plt.style.use('default')

    # 设置背景色和网格
    plt.gca().set_facecolor('#f8f9fa')
    plt.gcf().set_facecolor('white')

    # 绘制折线图
    plt.plot(x, model_monthly_values, label="Models", color="#1f77b4", linewidth=2, marker='o', markersize=6)
    plt.plot(x, dataset_monthly_values, label="Datasets", color="#ff7f0e", linewidth=2, marker='s', markersize=6)

    # 设置x轴标签
    plt.xticks(ticks=x, labels=display_months, rotation=45)

    # 设置y轴标签和标题
    plt.ylabel("Downloads in the preceding 30 days", fontsize=12, fontweight='bold', color='#2c3e50')
    plt.title("Hugging Face Downloads · 30-Day Snapshots", fontsize=14, fontweight='bold', pad=20, color='#2c3e50')

    # 添加图例
    plt.legend(fontsize=10, loc='upper left', framealpha=0.9)

    # 添加网格
    plt.grid(True, linestyle='--', alpha=0.3, color='#bdc3c7')

    # 设置坐标轴颜色
    plt.gca().spines['top'].set_visible(False)
    plt.gca().spines['right'].set_visible(False)
    plt.gca().spines['left'].set_color('#bdc3c7')
    plt.gca().spines['bottom'].set_color('#bdc3c7')

    # 调整布局
    plt.tight_layout()

    # 保存图片
    plt.savefig(PLOT_FILE, dpi=150, bbox_inches="tight")
    plt.close()


if __name__ == "__main__":
    log_downloads(*get_hf_downloads(monthly=True))
    draw_plot()
