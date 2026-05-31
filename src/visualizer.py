"""
Visualization module for the VANET Sybil Attack Detection simulation.

Produces three charts saved to the results/ directory:
  1. network_map.png    - node positions, roles, and detection verdicts
  2. metrics_chart.png  - precision / recall / F1 bar chart
  3. detection_pie.png  - TP / FP / FN breakdown pie chart
"""

import os
import math
import matplotlib
matplotlib.use("Agg")   # non-interactive backend, works without a display
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyArrowPatch
from typing import List, Dict

from .vanet_node import VANETNode


RESULTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "results")


# ── colour palette ──────────────────────────────────────────────────────────
C_TRUSTED  = "#2ecc71"   # green  — legitimate + trusted
C_FP       = "#e67e22"   # orange — legitimate + wrongly flagged (false positive)
C_DETECTED = "#e74c3c"   # red    — sybil + detected (true positive)
C_MISSED   = "#9b59b6"   # purple — sybil + missed (false negative)
C_RANGE    = "#dfe6e9"   # light grey — transmission range circle


def _node_colour_and_label(node: VANETNode):
    if not node.is_sybil and not node.flagged_as_sybil:
        return C_TRUSTED, "Legitimate (Trusted)"
    elif not node.is_sybil and node.flagged_as_sybil:
        return C_FP, "Legitimate (False Positive)"
    elif node.is_sybil and node.flagged_as_sybil:
        return C_DETECTED, "Sybil (Detected)"
    else:
        return C_MISSED, "Sybil (Missed)"


def plot_network_map(nodes: List[VANETNode], save_path: str = None) -> str:
    """
    Draw a 2-D map of all nodes.

    Shapes:
      Circle  = legitimate node
      X mark  = sybil node
    Colours reflect detection verdict (see palette above).
    Neighbour connections are drawn for the first 8 nodes to avoid clutter.
    """
    fig, ax = plt.subplots(figsize=(11, 10))
    ax.set_facecolor("#f8f9fa")
    fig.patch.set_facecolor("#ffffff")

    # Draw transmission-range circles (subtle) for a sample of nodes
    sample = nodes[:min(6, len(nodes))]
    for node in sample:
        circle = plt.Circle(
            (node.position.x, node.position.y),
            VANETNode.TRANSMISSION_RANGE,
            color=C_RANGE, alpha=0.25, linewidth=0
        )
        ax.add_patch(circle)

    # Draw neighbour edges (only for first 8 legitimate nodes, keep readable)
    legit_nodes = [n for n in nodes if not n.is_sybil][:8]
    drawn_edges = set()
    for node in legit_nodes:
        for nb in node.neighbors:
            edge_key = tuple(sorted([node.node_id, nb.node_id]))
            if edge_key not in drawn_edges:
                ax.plot(
                    [node.position.x, nb.position.x],
                    [node.position.y, nb.position.y],
                    color="#b2bec3", linewidth=0.6, alpha=0.5, zorder=1
                )
                drawn_edges.add(edge_key)

    # Draw sybil cluster convex hulls (highlight groups)
    sybil_by_parent = {}
    for node in nodes:
        if node.is_sybil and node.sybil_parent_id:
            sybil_by_parent.setdefault(node.sybil_parent_id, []).append(node)

    for parent_id, group in sybil_by_parent.items():
        if len(group) < 2:
            continue
        xs = [n.position.x for n in group]
        ys = [n.position.y for n in group]
        cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
        radius = max(
            math.sqrt((x - cx) ** 2 + (y - cy) ** 2) for x, y in zip(xs, ys)
        ) + 18
        cluster_circle = plt.Circle(
            (cx, cy), radius,
            fill=False, edgecolor="#e74c3c",
            linewidth=1.6, linestyle="--", alpha=0.7, zorder=2
        )
        ax.add_patch(cluster_circle)
        ax.text(cx, cy + radius + 6, "Sybil Cluster",
                ha="center", va="bottom", fontsize=7.5,
                color="#c0392b", fontweight="bold")

    # Scatter nodes
    seen_labels = set()
    for node in nodes:
        colour, label = _node_colour_and_label(node)
        marker = "X" if node.is_sybil else "o"
        size   = 130  if node.is_sybil else 90
        lbl    = label if label not in seen_labels else "_nolegend_"
        seen_labels.add(label)
        ax.scatter(
            node.position.x, node.position.y,
            c=colour, marker=marker, s=size,
            edgecolors="white", linewidths=0.8,
            zorder=3, label=lbl
        )
        # Node ID label (short)
        ax.annotate(
            node.node_id[:6],
            (node.position.x, node.position.y),
            textcoords="offset points", xytext=(5, 4),
            fontsize=5.5, color="#2d3436", alpha=0.75
        )

    ax.set_xlim(-30, 1030)
    ax.set_ylim(-30, 1030)
    ax.set_xlabel("X Position (m)", fontsize=11)
    ax.set_ylabel("Y Position (m)", fontsize=11)
    ax.set_title(
        "VANET Network Map — Sybil Attack Detection\n"
        "(dashed circles = detected Sybil clusters, grey rings = TX range samples)",
        fontsize=12, fontweight="bold", pad=14
    )
    ax.legend(loc="upper right", fontsize=9, framealpha=0.9)
    ax.grid(True, linestyle="--", linewidth=0.4, alpha=0.5)

    _add_stats_box(ax, nodes)

    plt.tight_layout()
    path = save_path or os.path.join(RESULTS_DIR, "network_map.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_metrics_chart(metrics: Dict, save_path: str = None) -> str:
    """Horizontal bar chart of Precision, Recall, and F1 Score."""
    labels  = ["Precision", "Recall", "F1 Score"]
    values  = [metrics["precision"], metrics["recall"], metrics["f1_score"]]
    colours = ["#3498db", "#2ecc71", "#e67e22"]

    fig, ax = plt.subplots(figsize=(8, 4))
    ax.set_facecolor("#f8f9fa")
    fig.patch.set_facecolor("#ffffff")

    bars = ax.barh(labels, values, color=colours, height=0.45,
                   edgecolor="white", linewidth=1.2)

    for bar, val in zip(bars, values):
        ax.text(
            min(val + 0.02, 0.97), bar.get_y() + bar.get_height() / 2,
            "{:.1f}%".format(val * 100),
            va="center", ha="left", fontsize=12, fontweight="bold", color="#2d3436"
        )

    ax.set_xlim(0, 1.15)
    ax.set_xlabel("Score", fontsize=11)
    ax.set_title(
        "Detection Performance Metrics",
        fontsize=13, fontweight="bold", pad=12
    )
    ax.axvline(x=1.0, color="#dfe6e9", linewidth=1.2, linestyle="--")
    ax.set_xticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_xticklabels(["0%", "20%", "40%", "60%", "80%", "100%"])
    ax.grid(axis="x", linestyle="--", linewidth=0.4, alpha=0.6)

    # Counts annotation
    tp = metrics["true_positives"]
    fp = metrics["false_positives"]
    fn = metrics["false_negatives"]
    info = "TP={:d}  FP={:d}  FN={:d}".format(tp, fp, fn)
    ax.text(0.98, -0.12, info, transform=ax.transAxes,
            ha="right", fontsize=9, color="#636e72")

    plt.tight_layout()
    path = save_path or os.path.join(RESULTS_DIR, "metrics_chart.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_detection_pie(metrics: Dict, save_path: str = None) -> str:
    """Pie chart breaking down TP / FP / FN (plus true negatives)."""
    tp = metrics["true_positives"]
    fp = metrics["false_positives"]
    fn = metrics["false_negatives"]

    # Derive TN from totals embedded in metrics (not stored directly, so compute)
    total_nodes = tp + fp + fn  # at minimum; TN = all trusted legit
    # We don't have total stored here, but we can still show what we know
    slices  = []
    labels  = []
    colours = []

    if tp > 0:
        slices.append(tp);  labels.append("True Positives\n(Sybil Caught)");  colours.append(C_DETECTED)
    if fp > 0:
        slices.append(fp);  labels.append("False Positives\n(Legit Flagged)"); colours.append(C_FP)
    if fn > 0:
        slices.append(fn);  labels.append("False Negatives\n(Sybil Missed)");  colours.append(C_MISSED)

    if not slices:
        slices  = [1]
        labels  = ["No detections"]
        colours = [C_TRUSTED]

    fig, ax = plt.subplots(figsize=(7, 6))
    fig.patch.set_facecolor("#ffffff")

    wedges, texts, autotexts = ax.pie(
        slices,
        labels=labels,
        colors=colours,
        autopct=lambda p: "{:.0f}%\n({:d})".format(p, int(round(p * sum(slices) / 100))),
        startangle=140,
        pctdistance=0.65,
        wedgeprops={"edgecolor": "white", "linewidth": 2},
    )
    for t in autotexts:
        t.set_fontsize(10)
        t.set_fontweight("bold")
        t.set_color("white")
    for t in texts:
        t.set_fontsize(10)

    ax.set_title(
        "Detection Outcome Breakdown",
        fontsize=13, fontweight="bold", pad=16
    )

    plt.tight_layout()
    path = save_path or os.path.join(RESULTS_DIR, "detection_pie.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


def generate_all(nodes: List[VANETNode], metrics: Dict) -> List[str]:
    """Generate all three charts and return list of saved file paths."""
    os.makedirs(RESULTS_DIR, exist_ok=True)
    paths = [
        plot_network_map(nodes),
        plot_metrics_chart(metrics),
        plot_detection_pie(metrics),
    ]
    return paths


# ── helpers ──────────────────────────────────────────────────────────────────

def _add_stats_box(ax, nodes):
    total     = len(nodes)
    legit     = sum(1 for n in nodes if not n.is_sybil)
    sybil     = sum(1 for n in nodes if n.is_sybil)
    detected  = sum(1 for n in nodes if n.flagged_as_sybil and n.is_sybil)
    false_pos = sum(1 for n in nodes if n.flagged_as_sybil and not n.is_sybil)
    text = (
        "Nodes: {:d} total\n"
        "  Legitimate : {:d}\n"
        "  Sybil      : {:d}\n"
        "  Detected   : {:d}\n"
        "  False +ve  : {:d}"
    ).format(total, legit, sybil, detected, false_pos)
    ax.text(
        0.015, 0.985, text,
        transform=ax.transAxes,
        fontsize=8.5, verticalalignment="top",
        bbox=dict(boxstyle="round,pad=0.5", facecolor="white",
                  edgecolor="#b2bec3", alpha=0.9)
    )
