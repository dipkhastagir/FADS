# FADS: Figure Generation

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch

from common import FIGURES, load

_AVAILABLE = {f.name for f in font_manager.fontManager.ttflist}
FONT = next((f for f in ("TeX Gyre Pagella", "Palatino Linotype", "Book Antiqua") if f in _AVAILABLE), "DejaVu Serif")
FS = 7.5
INK, LINE, GRID = "#1f2933", "#222222", "#e9e9e9"
RED, TEAL, AMBER, GREY = "#C8504B", "#0F766E", "#E3A030", "#94A3B8"

plt.rcParams.update({
    "font.family": FONT, "font.size": FS, "axes.titlesize": FS, "axes.labelsize": FS,
    "xtick.labelsize": FS, "ytick.labelsize": FS, "legend.fontsize": FS, "axes.linewidth": 0.7,
})


def style(ax, title):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(True, color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.set_title(title, pad=5)


def pipeline():
    fig, ax = plt.subplots(figsize=(7.0, 1.75), dpi=300)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 22.5)
    ax.axis("off")
    fs = 5.2

    def box(x, y, w, h, text, fc):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.6",
                                    fc=fc, ec=LINE, lw=0.7, zorder=3))
        if text:
            ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, zorder=4, linespacing=1.25)

    def arrow(x1, y1, x2, y2, label=None, dy=1.0):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), zorder=5,
                    arrowprops=dict(arrowstyle="-|>", lw=0.7, color=LINE, mutation_scale=7, shrinkA=0, shrinkB=0))
        if label:
            ax.text((x1 + x2) / 2, y1 + dy, label, ha="center", va="center", fontsize=fs, zorder=6)

    box(0.3, 7.5, 13.2, 9, "Business events\ninvoices, stock,\nattendance,\npayroll", "#E8EEF7")
    box(16.3, 7.5, 13.7, 9, "Trigger engine\nconditions,\ntemplates,\ncooldown dedup", "#E8EEF7")
    box(32.8, 7.5, 17.6, 9, "SQL message queue\nlease-based claim\n(UPDLOCK, READPAST)\n+ fencing token", "#EEF5EA")
    box(53.2, 0.6, 24.3, 21.4, None, "#FFF8EC")
    ax.text(65.35, 20.3, "FADS scheduler (proposed)", ha="center", va="center", fontsize=fs, weight="bold", zorder=4)
    parts = ["Failure classifier\npermanent / transient / 429", "Token-bucket pacer\nshared provider rate",
             "Backoff with jitter\ntransient errors only", "Circuit breaker\npause during outages"]
    for i, text in enumerate(parts):
        box(54.6, 14.6 - i * 4.45, 21.5, 3.7, text, "#FFE9C2")
    box(85, 10, 14.7, 8, "SMS / Email\ngateway", "#F6E9EE")
    box(85, 1, 14.7, 6, "Delivery log\nper attempt", "#F6E9EE")
    arrow(13.5, 12, 16.3, 12)
    arrow(30, 12, 32.8, 12)
    arrow(50.4, 12, 53.2, 12)
    arrow(77.5, 15.5, 85, 15.5, "send")
    arrow(85, 12.5, 77.5, 12.5, "outcome", dy=-1.1)
    arrow(92.35, 10, 92.35, 7)
    fig.savefig(FIGURES / "fig1_pipeline.png", bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)


def policies():
    rows = load("exp1_policy_comparison")
    labels = [r["policy"] for r in rows]
    colors = [GREY, GREY, GREY, TEAL]
    fig, axs = plt.subplots(1, 3, figsize=(7.0, 2.1), dpi=300)
    fig.subplots_adjust(left=0.07, right=0.99, bottom=0.17, top=0.88, wspace=0.38)
    panels = [("delivered_pct", "(a) Delivered (%)", (96, 100.2)),
              ("requests_per_msg", "(b) Gateway requests per message", (0, 1.6)),
              ("latency_p95_min", "(c) 95th-percentile latency (min)", (0, 50))]
    for ax, (key, title, lim) in zip(axs, panels):
        style(ax, title)
        vals = [r[key] for r in rows]
        bars = ax.bar(labels, vals, color=colors, width=0.62, zorder=3)
        ax.set_ylim(*lim)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + (lim[1] - lim[0]) * 0.015, f"{v:g}",
                    ha="center", va="bottom", fontsize=FS - 0.5)
    fig.savefig(FIGURES / "fig2_policy_comparison.png")
    plt.close(fig)


def sensitivity():
    out = load("exp2_outage_sensitivity")
    lim = load("exp5_rate_limit_sensitivity")
    lease = load("exp3_lease_fencing")
    fig, axs = plt.subplots(1, 3, figsize=(7.0, 2.1), dpi=300)
    fig.subplots_adjust(left=0.07, right=0.99, bottom=0.2, top=0.88, wspace=0.38)
    kw = dict(lw=1.5, ms=3.8)

    ax = axs[0]
    style(ax, "(a) Outage length")
    for p, c, m, name in (("P0", RED, "o", "Existing"), ("P2", TEAL, "s", "FADS")):
        pts = [r for r in out if r["policy"] == p]
        ax.plot([r["outage_mean_min"] for r in pts], [r["delivered_pct"] for r in pts], f"{m}-", color=c, label=name, **kw)
    ax.set_xlabel("Mean outage length (min)")
    ax.set_ylabel("Delivered (%)")
    ax.legend(frameon=False, loc="lower left")

    ax = axs[1]
    style(ax, "(b) Provider rate limit")
    for p, c, m, name in (("P0", RED, "o", "Existing"), ("P2", TEAL, "s", "FADS")):
        pts = [r for r in lim if r["policy"] == p]
        ax.plot([r["provider_limit_per_min"] for r in pts], [r["delivered_pct"] for r in pts], f"{m}-", color=c, label=name, **kw)
    ax.set_xlabel("Provider limit (requests/min)")
    ax.set_ylabel("Delivered (%)")
    ax.legend(frameon=False, loc="lower right")

    ax = axs[2]
    style(ax, "(c) Lease timeout")
    x = [r["lease_min"] for r in lease]
    ax.plot(x, [r["duplicates_per_10k_unfenced"] for r in lease], "o-", color=RED, label="Without fencing", **kw)
    ax.plot(x, [r["duplicates_per_10k_fenced"] for r in lease], "s-", color=TEAL, label="With fencing", **kw)
    ax.set_yscale("log")
    ax.set_xlabel("Lease timeout (min)")
    ax.set_ylabel("Duplicates per 10k messages")
    ax.legend(frameon=False, loc="upper right")
    fig.savefig(FIGURES / "fig3_sensitivity.png")
    plt.close(fig)


def ablation():
    rows = load("exp4_ablation")
    fig, axs = plt.subplots(1, 2, figsize=(7.0, 2.1), dpi=300)
    fig.subplots_adjust(left=0.2, right=0.99, bottom=0.2, top=0.88, wspace=0.35)
    names = ["Existing", "+ 429 deferral", "+ pacer", "+ backoff", "+ circuit breaker"]
    colors = [GREY, AMBER, AMBER, AMBER, TEAL]
    for ax, key, title, xlab in ((axs[0], "abandoned_per_10k", "(a) Abandoned messages", "Abandoned per 10k"),
                                 (axs[1], "requests_per_msg", "(b) Gateway load", "Requests per message")):
        style(ax, title)
        vals = [r[key] for r in rows]
        ax.barh(names, vals, color=colors, height=0.6, zorder=3)
        ax.invert_yaxis()
        ax.set_xlabel(xlab)
        for i, v in enumerate(vals):
            ax.text(v, i, f" {v:g}", va="center", fontsize=FS - 0.5)
        if ax is axs[1]:
            ax.set_yticklabels([])
        ax.set_xlim(0, max(vals) * 1.2)
    fig.savefig(FIGURES / "fig4_ablation.png")
    plt.close(fig)


def main():
    FIGURES.mkdir(exist_ok=True)
    pipeline()
    policies()
    sensitivity()
    ablation()


if __name__ == "__main__":
    main()
