"""Draw the static figures from public/data.json (written by project_data.py) into src/figures/*.html.

The page inlines them at build time, so the ladder and the schema draw with scripts off. Colours come
from CSS classes in src/site.css, never from attributes, so both colour schemes apply.
"""
import json
import os

HERE = os.path.dirname(__file__)
DATA = os.path.join(HERE, "..", "public", "data.json")
OUT = os.path.join(HERE, "..", "src", "figures")


def short(name):
    return name.split(" (relational")[0]


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def ladder(data, width, height, names=True, label_cuts=False):
    """The cut ladder: one row per entry in board order, a dot at its board mean, a link to the next
    row when their gap is unresolved and a cut across the row gap when it resolves."""
    entries, gaps = data["entries"], data["gaps"]
    n = len(entries)
    top, bottom = 16, 44
    pitch = (height - top - bottom) / (n - 1)
    lo, hi = 0.48, 0.83
    x0, x1 = (8, width - 12)

    def x(v):
        return x0 + (v - lo) / (hi - lo) * (x1 - x0)

    def y(i):
        return top + i * pitch

    out = []
    for t in (0.5, 0.6, 0.7, 0.8):
        out.append(f'<line class="lad-grid" x1="{x(t):.1f}" y1="{top - 8}" x2="{x(t):.1f}" y2="{height - bottom + 8:.1f}"/>')
        out.append(f'<text class="lad-axis" x="{x(t):.1f}" y="{height - 12}" text-anchor="middle">{t:.1f}</text>')
    for g in gaps:
        i = g["position"] - 1
        a, b = entries[i], entries[i + 1]
        if g["resolved"]:
            ym = (y(i) + y(i + 1)) / 2
            out.append(f'<line class="lad-cut" x1="{x0}" y1="{ym:.1f}" x2="{x1}" y2="{ym:.1f}"/>')
        else:
            out.append(f'<line class="lad-link" x1="{x(a["board_mean"]):.1f}" y1="{y(i):.1f}" x2="{x(b["board_mean"]):.1f}" y2="{y(i + 1):.1f}"/>')
    for i, e in enumerate(entries):
        cx, cy = x(e["board_mean"]), y(i)
        out.append(f'<circle class="lad-dot" cx="{cx:.1f}" cy="{cy:.1f}" r="4.5"/>')
        if names:
            right = cx < x0 + 0.42 * (x1 - x0)
            tx = cx + 12 if right else cx - 12
            anchor = "start" if right else "end"
            out.append(f'<text class="lad-name" x="{tx:.1f}" y="{cy + 4.5:.1f}" text-anchor="{anchor}">{esc(short(e["name"]))}</text>')
    return out


def hero_svg(data):
    w, h = 628, 716
    body = ladder(data, w, h)
    body.append(f'<text class="lad-axis" x="{w - 12}" y="{h - 30}" text-anchor="end">board-mean AUROC</text>')
    return (f'<svg class="ladder ladder--wide" viewBox="0 0 {w} {h}" role="img" aria-labelledby="ladder-hero-t">'
            f'<title id="ladder-hero-t">The classification board in published order, best at the top. Each dot is an entry at its board-mean AUROC. '
            f'A red cut between two rows marks a gap that holds at 95% when test entities are resampled; a grey link joins two entries the resampling cannot separate.</title>'
            + "".join(body) + "</svg>")


def hero_phone_svg(data):
    w, h = 342, 300
    body = ladder(data, w, h, names=False)
    body.append(f'<text class="lad-axis" x="{w - 12}" y="{h - 30}" text-anchor="end">board-mean AUROC</text>')
    return (f'<svg class="ladder ladder--phone" viewBox="0 0 {w} {h}" role="img" aria-labelledby="ladder-phone-t">'
            f'<title id="ladder-phone-t">The classification board as dots in published order, with red cuts where a gap holds at 95% and grey links where it does not.</title>'
            + "".join(body) + "</svg>")


def board_svg(data):
    """The full board: the ladder on the left, each entry's 95% rank interval on a rank axis on the right."""
    entries, gaps = data["entries"], data["gaps"]
    w, h = 1280, 640
    n = len(entries)
    top, bottom, pitch = 18, 46, (640 - 18 - 46) / (n - 1)
    name_x, lad0, lad1, rk0, rk1 = 0, 300, 760, 820, 1268
    lo, hi = 0.48, 0.83

    def x(v):
        return lad0 + (v - lo) / (hi - lo) * (lad1 - lad0)

    def xr(r):
        return rk0 + (r - 1) / (n - 1) * (rk1 - rk0)

    def y(i):
        return top + i * pitch

    out = []
    for t in (0.5, 0.6, 0.7, 0.8):
        out.append(f'<line class="lad-grid" x1="{x(t):.1f}" y1="{top - 8}" x2="{x(t):.1f}" y2="{h - bottom + 8}"/>')
        out.append(f'<text class="lad-axis" x="{x(t):.1f}" y="{h - 14}" text-anchor="middle">{t:.1f}</text>')
    for r in (1, 5, 10, 15, 20, 25):
        out.append(f'<line class="lad-grid" x1="{xr(r):.1f}" y1="{top - 8}" x2="{xr(r):.1f}" y2="{h - bottom + 8}"/>')
        out.append(f'<text class="lad-axis" x="{xr(r):.1f}" y="{h - 14}" text-anchor="middle">{r}</text>')
    out.append(f'<text class="lad-axis lad-axis--title" x="{lad1}" y="{h - 30}" text-anchor="end">board-mean AUROC</text>')
    out.append(f'<text class="lad-axis lad-axis--title" x="{rk1}" y="{h - 30}" text-anchor="end">95% rank interval</text>')
    for g in gaps:
        i = g["position"] - 1
        a, b = entries[i], entries[i + 1]
        if g["resolved"]:
            ym = (y(i) + y(i + 1)) / 2
            out.append(f'<line class="lad-cut" x1="{name_x}" y1="{ym:.1f}" x2="{rk1}" y2="{ym:.1f}"/>')
        else:
            out.append(f'<line class="lad-link" x1="{x(a["board_mean"]):.1f}" y1="{y(i):.1f}" x2="{x(b["board_mean"]):.1f}" y2="{y(i + 1):.1f}"/>')
    for i, e in enumerate(entries):
        cy = y(i)
        out.append(f'<text class="lad-rank" x="{name_x + 24}" y="{cy + 4.5:.1f}" text-anchor="end">{e["rank"]}</text>')
        out.append(f'<text class="lad-name" x="{name_x + 36}" y="{cy + 4.5:.1f}">{esc(short(e["name"]))}</text>')
        out.append(f'<circle class="lad-dot" cx="{x(e["board_mean"]):.1f}" cy="{cy:.1f}" r="4.5"/>')
        out.append(f'<line class="lad-span" x1="{xr(e["rank_lo"]):.1f}" y1="{cy:.1f}" x2="{xr(e["rank_hi"]):.1f}" y2="{cy:.1f}"/>')
        out.append(f'<circle class="lad-dot lad-dot--rank" cx="{xr(e["rank"]):.1f}" cy="{cy:.1f}" r="3.5"/>')
    return (f'<svg class="ladder ladder--board" viewBox="0 0 {w} {h}" role="img" aria-labelledby="board-t">'
            f'<title id="board-t">All 27 entries in published order with their board-mean AUROC and their 95% rank interval over 10,000 resamples of test entities. '
            f'Red cuts fall after ranks 1, 3, 16, 23, 24, 25 and 26.</title>' + "".join(out) + "</svg>")


def schema_svg():
    """rel-f1's tables and their key links, as the hosted manifest lists them; drivers is the entity table of driver-dnf."""
    boxes = {  # name: (x, y)
        "drivers": (24, 200), "results": (232, 115), "qualifying": (232, 200), "standings": (232, 285),
        "races": (440, 115), "constructors": (440, 285), "circuits": (440, 30),
        "constructor_results": (232, 370), "constructor_standings": (232, 455),
    }
    links = [("results", "drivers"), ("qualifying", "drivers"), ("standings", "drivers"), ("results", "races"),
             ("qualifying", "races"), ("standings", "races"), ("races", "circuits"), ("results", "constructors"),
             ("qualifying", "constructors"), ("constructor_results", "constructors"), ("constructor_results", "races"),
             ("constructor_standings", "constructors"), ("constructor_standings", "races")]
    bw, bh = 176, 40
    out = []

    def anchor(a, b):
        (ax, ay), (bx, by) = boxes[a], boxes[b]
        sx = ax + bw if bx > ax else ax
        tx = bx if bx > ax else bx + bw
        if bx == ax:
            sx = tx = ax + bw / 2
        return sx, ay + bh / 2, tx, by + bh / 2

    for a, b in links:
        sx, sy, tx, ty = anchor(a, b)
        out.append(f'<path class="sch-link" d="M{sx:.0f} {sy:.0f} C{(sx + tx) / 2:.0f} {sy:.0f} {(sx + tx) / 2:.0f} {ty:.0f} {tx:.0f} {ty:.0f}"/>')
    for name, (bx, by) in boxes.items():
        cls = "sch-box sch-box--entity" if name == "drivers" else "sch-box"
        out.append(f'<rect class="{cls}" x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="8"/>')
        out.append(f'<text class="sch-name" x="{bx + 16}" y="{by + 25}">{name}</text>')
    return ('<svg class="schema" viewBox="0 0 640 520" role="img" aria-labelledby="schema-t">'
            '<title id="schema-t">The rel-f1 database: nine tables joined by primary and foreign keys. The drivers table is the entity table for the driver-dnf task; '
            'results, qualifying and standings point to drivers, races and constructors, and races point to circuits.</title>' + "".join(out) + "</svg>")


def checks_svg(data):
    """How many board gaps hold under each check: one square per gap, filled when it holds."""
    c = data["checks"]
    rows = [("Clustered, 10,000 resamples", c["clustered"], c["of"])]
    rows += [(f"Stream {i + 1}, 2,000 resamples", v, c["of"]) for i, (k, v) in enumerate(sorted(c["streams"].items()))]
    rows += [("Row-level control", c["row_level"], c["of"]), ("Holm adjusted", c["holm"], c["of"]),
             ("Without development entries", c["excluding_dev"], c["excluding_dev_of"])]
    w, pitch, cell = 600, 52, 14
    h = len(rows) * pitch + 8
    out = []
    for r, (label, held, total) in enumerate(rows):
        y = 8 + r * pitch
        out.append(f'<text class="lad-name" x="0" y="{y + 14}">{esc(label)}</text>')
        out.append(f'<text class="lad-axis" x="{w}" y="{y + 14}" text-anchor="end">{held} of {total}</text>')
        for k in range(total):
            cls = "chk-cell chk-cell--held" if k < held else "chk-cell"
            out.append(f'<rect class="{cls}" x="{k * (cell + 8)}" y="{y + 24}" width="{cell}" height="{cell}" rx="3"/>')
    return (f'<svg class="checks-fig checks-fig--counts" viewBox="0 0 {w} {h}" role="img" aria-labelledby="checks-t">'
            '<title id="checks-t">Board gaps that hold under each check: 7 of 26 clustered and at each of 5 further streams, '
            '7 of 26 row-level, 5 of 26 after Holm adjustment, 4 of 22 without the development entries.</title>' + "".join(out) + "</svg>")


def checks_narrow_svg(data):
    """The same counts drawn for a tablet column: 26 smaller squares a row, so the labels keep their size."""
    c = data["checks"]
    rows = [("Clustered, 10,000 resamples", c["clustered"], c["of"])]
    rows += [(f"Stream {i + 1}, 2,000 resamples", v, c["of"]) for i, (k, v) in enumerate(sorted(c["streams"].items()))]
    rows += [("Row-level control", c["row_level"], c["of"]), ("Holm adjusted", c["holm"], c["of"]),
             ("Without development entries", c["excluding_dev"], c["excluding_dev_of"])]
    w, pitch, cell, step = 292, 44, 8, 11
    h = len(rows) * pitch + 4
    out = []
    for r, (label, held, total) in enumerate(rows):
        y = 4 + r * pitch
        out.append(f'<text class="lad-name" x="0" y="{y + 14}">{esc(label)}</text>')
        out.append(f'<text class="lad-axis" x="{w}" y="{y + 14}" text-anchor="end">{held} of {total}</text>')
        for k in range(total):
            cls = "chk-cell chk-cell--held" if k < held else "chk-cell"
            out.append(f'<rect class="{cls}" x="{k * step + 1}" y="{y + 22}" width="{cell}" height="{cell}" rx="2"/>')
    return (f'<svg class="checks-fig checks-fig--narrow" viewBox="0 0 {w} {h}" role="img" aria-labelledby="checks-n-t">'
            '<title id="checks-n-t">Board gaps that hold under each check: 7 of 26 clustered and at each of 5 further streams, '
            '7 of 26 row-level, 5 of 26 after Holm adjustment, 4 of 22 without the development entries.</title>' + "".join(out) + "</svg>")


def gnn_lgbm_svg(data):
    """The paper's comparison with the released single runs: GNN minus LightGBM per task, 95% clustered interval."""
    rows = data["gnn_vs_lightgbm"]
    w, pitch, left = 600, 44, 210
    top, h = 12, 12 + len(rows) * 44 + 40
    lo, hi = -0.2, 0.3

    def x(v):
        return left + (v - lo) / (hi - lo) * (w - left - 8)

    out = []
    for t in (-0.2, -0.1, 0.0, 0.1, 0.2, 0.3):
        cls = "gx-zero" if t == 0 else "lad-grid"
        out.append(f'<line class="{cls}" x1="{x(t):.1f}" y1="{top - 6}" x2="{x(t):.1f}" y2="{h - 34}"/>')
        out.append(f'<text class="lad-axis" x="{x(t):.1f}" y="{h - 16}" text-anchor="middle">{t:.1f}</text>')
    for i, r in enumerate(rows):
        y = top + 10 + i * pitch
        out.append(f'<text class="lad-name" x="0" y="{y + 4.5}">{esc(r["task"])}</text>')
        cls = "gx-int gx-int--holds" if r["resolved"] else "gx-int"
        out.append(f'<line class="{cls}" x1="{x(r["lo"]):.1f}" y1="{y}" x2="{x(r["hi"]):.1f}" y2="{y}"/>')
        out.append(f'<circle class="gx-dot" cx="{x(r["diff"]):.1f}" cy="{y}" r="4.5"/>')
    out.append(f'<text class="lad-axis" x="{w - 8}" y="{h - 2}" text-anchor="end">GNN minus LightGBM, AUROC</text>')
    out.append(f'<line class="gx-int gx-int--holds" x1="0" y1="{h - 6.5}" x2="18" y2="{h - 6.5}"/>')
    out.append(f'<text class="lad-axis" x="26" y="{h - 2}">95% interval clear of zero</text>')
    return (f'<svg class="checks-fig checks-fig--wide" viewBox="0 0 {w} {h}" role="img" aria-labelledby="gl-t">'
            '<title id="gl-t">GNN minus LightGBM on each of the 12 classification tasks with its 95% interval over resampled test entities. '
            '8 intervals lie above zero; rel-event/user-repeat, rel-f1/driver-dnf, rel-f1/driver-top3 and rel-trial/study-outcome cross zero.</title>' + "".join(out) + "</svg>")


def gnn_lgbm_phone_svg(data):
    """The same comparison drawn for a phone: each task's name above its interval, so the whole axis fits."""
    rows = data["gnn_vs_lightgbm"]
    w, pitch, top = 292, 32, 14
    h = top + len(rows) * pitch + 56
    lo, hi = -0.2, 0.3

    def x(v):
        return 6 + (v - lo) / (hi - lo) * (w - 12)

    out = []
    for t in (-0.2, -0.1, 0.0, 0.1, 0.2, 0.3):
        cls = "gx-zero" if t == 0 else "lad-grid"
        out.append(f'<line class="{cls}" x1="{x(t):.1f}" y1="{top - 6}" x2="{x(t):.1f}" y2="{h - 50}"/>')
        anchor = "start" if t == lo else "end" if t == hi else "middle"
        out.append(f'<text class="lad-axis" x="{x(t):.1f}" y="{h - 34}" text-anchor="{anchor}">{t:.1f}</text>')
    for i, r in enumerate(rows):
        y = top + i * pitch
        out.append(f'<text class="lad-name lad-name--halo" x="6" y="{y + 6}">{esc(r["task"])}</text>')
        cls = "gx-int gx-int--holds" if r["resolved"] else "gx-int"
        out.append(f'<line class="{cls}" x1="{x(r["lo"]):.1f}" y1="{y + 16}" x2="{x(r["hi"]):.1f}" y2="{y + 16}"/>')
        out.append(f'<circle class="gx-dot" cx="{x(r["diff"]):.1f}" cy="{y + 16}" r="4"/>')
    out.append(f'<text class="lad-axis" x="{w - 6}" y="{h - 18}" text-anchor="end">GNN minus LightGBM, AUROC</text>')
    out.append(f'<line class="gx-int gx-int--holds" x1="6" y1="{h - 6.5}" x2="22" y2="{h - 6.5}"/>')
    out.append(f'<text class="lad-axis" x="28" y="{h - 2}">95% interval clear of zero</text>')
    return (f'<svg class="checks-fig checks-fig--phone" viewBox="0 0 {w} {h}" role="img" aria-labelledby="glp-t">'
            '<title id="glp-t">GNN minus LightGBM on each of the 12 classification tasks with its 95% interval over resampled test entities. '
            '8 intervals lie above zero; rel-event/user-repeat, rel-f1/driver-dnf, rel-f1/driver-top3 and rel-trial/study-outcome cross zero.</title>' + "".join(out) + "</svg>")


def seeds_svg(data, variant):
    """The seed strip: each training seed of the retrained rel-f1 GNN as a dot on one AUROC-times-100 axis, the
    paper's mean plus or minus its SD as a band, seed 42 as a ring and the released leaderboard file as a diamond."""
    rows = data["retrain"]
    w, label_w, pitch, top, stacked = {"wide": (1280, 230, 76, 22, False), "mid": (880, 200, 80, 22, False),
                                        "phone": (342, 0, 110, 24, True)}[variant]
    lo, hi = 64.0, 86.0
    ax0, ax1 = (label_w + 16 if not stacked else 8), w - 12
    r = 6 if variant != "phone" else 5

    def x(v):
        return ax0 + (v * 100 - lo) / (hi - lo) * (ax1 - ax0)

    rows_h = len(rows) * pitch
    axis_y = top + rows_h
    legend_y = axis_y + (50 if not stacked else 70)
    h = legend_y + {"wide": 16, "mid": 46, "phone": 64}[variant]
    out = []
    for t in (65, 70, 75, 80, 85):
        xt = ax0 + (t - lo) / (hi - lo) * (ax1 - ax0)
        out.append(f'<line class="lad-grid" x1="{xt:.1f}" y1="{top - 12}" x2="{xt:.1f}" y2="{axis_y}"/>')
        out.append(f'<text class="lad-axis" x="{xt:.1f}" y="{axis_y + 20}" text-anchor="middle">{t}</text>')
    if stacked:
        out.append(f'<text class="lad-axis" x="{ax1}" y="{axis_y + 40}" text-anchor="end">test AUROC times 100</text>')
    else:
        out.append(f'<text class="lad-axis" x="0" y="{axis_y + 20}">test AUROC times 100</text>')
    for i, row in enumerate(rows):
        cy = top + i * pitch + (pitch / 2 if not stacked else 56)
        label = row["task"] + (", control" if row["control"] else "")
        if stacked:
            out.append(f'<text class="lad-name" x="{ax0}" y="{cy - 40}">{esc(label)}</text>')
        else:
            out.append(f'<text class="lad-name" x="0" y="{cy + 5}">{esc(label)}</text>')
        b0, b1 = x(row["paper_mean"] - row["paper_sd"]), x(row["paper_mean"] + row["paper_sd"])
        out.append(f'<rect class="sd-band" x="{b0:.1f}" y="{cy - 22}" width="{max(b1 - b0, 2):.1f}" height="44" rx="3"/>')
        out.append(f'<line class="sd-mean" x1="{x(row["paper_mean"]):.1f}" y1="{cy - 22}" x2="{x(row["paper_mean"]):.1f}" y2="{cy + 22}"/>')
        lanes = [0, -1, 1, -2, 2]
        placed = []
        for v in sorted(row["values"]):
            cx = x(v)
            for lane in lanes:
                if all(abs(cx - px) > 2 * r + 1 for px, pl in placed if pl == lane):
                    break
            placed.append((cx, lane))
            out.append(f'<circle class="sd-seed" cx="{cx:.1f}" cy="{cy + lane * (r + 2):.1f}" r="{r}"/>')
        out.append(f'<circle class="sd-42" cx="{x(row["seed42"]):.1f}" cy="{cy - 3 * (r + 2) - 4:.1f}" r="{r}"/>')
        d, rx = 9 if variant != "phone" else 8, x(row["released"])
        out.append(f'<path class="sd-file" d="M{rx:.1f} {cy - d:.1f} L{rx + d:.1f} {cy:.1f} L{rx:.1f} {cy + d:.1f} L{rx - d:.1f} {cy:.1f} Z"/>')
    items = [("seed", "training seed, 20 a task"), ("ring", "seed 42, rerun"), ("band", "paper mean and SD"), ("file", "released leaderboard file")]
    if stacked:
        pos = [(8, legend_y), (180, legend_y), (8, legend_y + 26), (180, legend_y + 26)]
        items = [("seed", "training seed"), ("ring", "seed 42"), ("band", "paper mean, SD"), ("file", "released file")]
    elif variant == "mid":
        half = (ax1 - ax0) / 2
        pos = [(ax0, legend_y), (ax0 + half, legend_y), (ax0, legend_y + 30), (ax0 + half, legend_y + 30)]
    else:
        step = (ax1 - ax0) / 4
        pos = [(ax0 + k * step, legend_y) for k in range(4)]
    for (kind, text), (lx, ly) in zip(items, pos):
        if kind == "seed":
            out.append(f'<circle class="sd-seed" cx="{lx + 6}" cy="{ly - 5}" r="{r}"/>')
        elif kind == "ring":
            out.append(f'<circle class="sd-42" cx="{lx + 6}" cy="{ly - 5}" r="{r}"/>')
        elif kind == "band":
            out.append(f'<rect class="sd-band" x="{lx}" y="{ly - 13}" width="12" height="16" rx="2"/>')
            out.append(f'<line class="sd-mean" x1="{lx + 6}" y1="{ly - 13}" x2="{lx + 6}" y2="{ly + 3}"/>')
        else:
            out.append(f'<path class="sd-file" d="M{lx + 6} {ly - 13} L{lx + 14} {ly - 5} L{lx + 6} {ly + 3} L{lx - 2} {ly - 5} Z"/>')
        out.append(f'<text class="lad-axis" x="{lx + 22}" y="{ly}">{esc(text)}</text>')
    t3 = next(r_ for r_ in rows if not r_["control"])
    title = (f"Twenty training seeds of the reference rel-f1 GNN, retrained under its default flags, as dots on one axis of test AUROC "
             f"times 100. On driver-top3 the seeds run from {min(t3['values']) * 100:.2f} to {max(t3['values']) * 100:.2f}, the paper's "
             f"band sits at {t3['paper_mean'] * 100:.2f}, and the released leaderboard file, the diamond, lies below every seed at "
             f"{t3['released'] * 100:.2f}. On driver-dnf, the control, the released file sits inside the seeds and the paper's band.")
    return (f'<svg class="seeds seeds--{variant}" viewBox="0 0 {w} {h:.0f}" role="img" aria-labelledby="seeds-{variant}-t">'
            f'<title id="seeds-{variant}-t">{esc(title)}</title>' + "".join(out) + "</svg>")


def main():
    data = json.load(open(DATA))
    os.makedirs(OUT, exist_ok=True)
    figs = {"ladder-hero": hero_svg(data), "ladder-phone": hero_phone_svg(data), "board": board_svg(data), "schema": schema_svg(), "checks": checks_svg(data), "checks-narrow": checks_narrow_svg(data), "gnn-lgbm": gnn_lgbm_svg(data), "gnn-lgbm-phone": gnn_lgbm_phone_svg(data), "seeds": seeds_svg(data, "wide"), "seeds-mid": seeds_svg(data, "mid"), "seeds-phone": seeds_svg(data, "phone")}
    for name, svg in figs.items():
        with open(os.path.join(OUT, f"{name}.html"), "w") as f:
            f.write(svg)
    print("wrote", ", ".join(f"src/figures/{n}.html" for n in figs))


if __name__ == "__main__":
    main()
