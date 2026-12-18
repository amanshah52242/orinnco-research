"""Small SVG pictures for Laboratory Tools results (gels, plates, slides, tubes)."""
import math


def _wrap(w, h, body, bg="#0b1022"):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" style="max-width:{w}px;'
            f'background:{bg};border-radius:10px">{body}</svg>')


def gel(lanes, labels, ladder=None, dark="#111827", band="#fde68a", title="", ran_off=False, background=0.0):
    """lanes: list of [(pos 0..1 from wells, intensity 0..1, label?)]. pos > 1 means the band ran off."""
    n = len(lanes)
    W, H, top = 70 + n * 62, 330, 40
    body = [f'<rect x="20" y="20" width="{W - 40}" height="{H - 40}" rx="6" fill="{dark}"/>']
    if background:
        body.append(f'<rect x="20" y="20" width="{W - 40}" height="{H - 40}" rx="6" fill="{band}" opacity="{background * 0.35:.2f}"/>')
    for i, (lane, lab) in enumerate(zip(lanes, labels)):
        x = 45 + i * 62
        body.append(f'<rect x="{x}" y="{top - 8}" width="44" height="6" fill="#374151"/>')
        body.append(f'<text x="{x + 22}" y="16" fill="#cbd5e1" font-size="10" text-anchor="middle">{lab}</text>')
        for b in lane:
            pos, inten = b[0], b[1]
            if pos > 1.0 or inten <= 0.01:
                continue
            y = top + pos * (H - top - 40)
            hgt = 3 + 4 * min(inten, 1.5)
            body.append(f'<rect x="{x + 2}" y="{y:.1f}" width="40" height="{hgt:.1f}" rx="2" fill="{band}" '
                        f'opacity="{min(1.0, 0.15 + inten):.2f}"/>')
            if len(b) > 2 and b[2]:
                body.append(f'<text x="{x - 3}" y="{y + 4:.1f}" fill="#94a3b8" font-size="8" text-anchor="end">{b[2]}</text>')
    if title:
        body.append(f'<text x="{W / 2}" y="{H - 6}" fill="#94a3b8" font-size="11" text-anchor="middle">{title}</text>')
    if ran_off:
        body.append(f'<text x="{W / 2}" y="{H - 24}" fill="#f87171" font-size="11" text-anchor="middle">Some bands ran off the gel</text>')
    return _wrap(W, H, "".join(body))


def plate(colonies, colour="#fef3c7", agar="#e8d9a8", title="", confluent=0.0, size=260):
    """colonies: list of (x, y, r) in -1..1 coordinates."""
    c, R = size / 2, size / 2 - 14
    body = [f'<circle cx="{c}" cy="{c}" r="{R + 8}" fill="#cbd5e1" opacity="0.5"/>',
            f'<circle cx="{c}" cy="{c}" r="{R}" fill="{agar}"/>']
    if confluent:
        body.append(f'<circle cx="{c}" cy="{c}" r="{R * 0.95}" fill="{colour}" opacity="{min(confluent, 1) * 0.85:.2f}"/>')
    for x, y, r in colonies:
        body.append(f'<circle cx="{c + x * R:.1f}" cy="{c + y * R:.1f}" r="{r:.1f}" fill="{colour}" stroke="#a16207" stroke-width="0.5"/>')
    if title:
        body.append(f'<text x="{c}" y="{size - 2}" fill="#94a3b8" font-size="11" text-anchor="middle">{title}</text>')
    return _wrap(size, size + 6, "".join(body))


def tube(layers, title="", pellet=0.0, pellet_colour="#92400e"):
    """layers: list of (fraction of height, colour, label) from top to bottom."""
    W, H = 220, 300
    x, y0, w, h = 80, 30, 60, 230
    body = [f'<rect x="{x}" y="{y0}" width="{w}" height="{h}" rx="8" fill="#e0f2fe" opacity="0.25" stroke="#94a3b8"/>']
    y = y0 + 20
    for frac, col, lab in layers:
        hh = (h - 30) * frac
        body.append(f'<rect x="{x + 3}" y="{y:.1f}" width="{w - 6}" height="{hh:.1f}" fill="{col}" opacity="0.9"/>')
        if lab:
            body.append(f'<text x="{x + w + 8}" y="{y + hh / 2 + 4:.1f}" fill="#cbd5e1" font-size="11">{lab}</text>')
        y += hh
    if pellet:
        body.append(f'<ellipse cx="{x + w / 2}" cy="{y0 + h - 10}" rx="{12 + 14 * pellet:.1f}" ry="{4 + 5 * pellet:.1f}" fill="{pellet_colour}"/>')
        body.append(f'<text x="{x + w + 8}" y="{y0 + h - 6}" fill="#cbd5e1" font-size="11">pellet</text>')
    if title:
        body.append(f'<text x="{W / 2}" y="{H - 6}" fill="#94a3b8" font-size="11" text-anchor="middle">{title}</text>')
    return _wrap(W, H, "".join(body))


def field(objects, mode="bright", blur=0.0, title="", scale_label="", size=300, bright=1.0):
    """A round microscope field of view. objects: list of dicts (shape, x, y, rx, ry, rot, fill, stroke)."""
    bgs = {"bright": "#f8fafc", "phase": "#9ca3af", "fluor": "#020617", "dark": "#020617", "polar": "#0b0b12",
           "stereo": "#e7e5e4", "sem": "#1f2937", "tem": "#d1d5db", "afm": "#1e1b4b", "confocal": "#020617"}
    c, R = size / 2, size / 2 - 8
    bg = bgs.get(mode, "#f8fafc")
    flt = f'<filter id="b"><feGaussianBlur stdDeviation="{blur:.2f}"/></filter>' if blur > 0.05 else ""
    body = [f'<defs><clipPath id="cp"><circle cx="{c}" cy="{c}" r="{R}"/></clipPath>{flt}</defs>',
            f'<circle cx="{c}" cy="{c}" r="{R + 6}" fill="#000"/>',
            f'<g clip-path="url(#cp)"><rect width="{size}" height="{size}" fill="{bg}" opacity="{min(1, 0.25 + 0.75 * bright):.2f}"/>',
            '<g filter="url(#b)">' if flt else '<g>']
    for o in objects:
        x, y = c + o["x"] * R, c + o["y"] * R
        rot = o.get("rot", 0)
        fill, stroke = o.get("fill", "#7c3aed"), o.get("stroke", "none")
        op = o.get("op", 0.9)
        if o.get("shape") == "rect":
            body.append(f'<rect x="{x - o["rx"]:.1f}" y="{y - o["ry"]:.1f}" width="{2 * o["rx"]:.1f}" height="{2 * o["ry"]:.1f}" '
                        f'rx="{min(o["rx"], o["ry"]):.1f}" fill="{fill}" stroke="{stroke}" opacity="{op}" '
                        f'transform="rotate({rot} {x:.1f} {y:.1f})"/>')
        elif o.get("shape") == "path":
            body.append(f'<path d="{o["d"]}" transform="translate({x:.1f} {y:.1f}) rotate({rot})" fill="none" '
                        f'stroke="{fill}" stroke-width="{o.get("w", 2)}" opacity="{op}"/>')
        else:
            body.append(f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{o["rx"]:.1f}" ry="{o["ry"]:.1f}" fill="{fill}" '
                        f'stroke="{stroke}" stroke-width="{o.get("w", 1)}" opacity="{op}" transform="rotate({rot} {x:.1f} {y:.1f})"/>')
    body.append('</g>')
    if bright < 0.35:
        body.append(f'<rect width="{size}" height="{size}" fill="#000" opacity="{0.8 - bright:.2f}"/>')
    if bright > 1.6:
        body.append(f'<rect width="{size}" height="{size}" fill="#fff" opacity="{min(0.8, (bright - 1.4) * 0.6):.2f}"/>')
    body.append('</g>')
    if scale_label:
        body.append(f'<rect x="{size - 92}" y="{size - 30}" width="60" height="4" fill="#facc15"/>'
                    f'<text x="{size - 62}" y="{size - 36}" fill="#facc15" font-size="11" text-anchor="middle">{scale_label}</text>')
    if title:
        body.append(f'<text x="{c}" y="{size + 14}" fill="#94a3b8" font-size="11" text-anchor="middle">{title}</text>')
    return _wrap(size, size + 22, "".join(body))


def tlc(spots, labels, front=0.9, title="", paper=False):
    """spots: per lane list of (Rf, colour). Rf can be None for no spot."""
    n = len(spots)
    W, H = 60 + n * 60, 320
    base, top = H - 40, 30
    fy = base - front * (base - top)
    body = [f'<rect x="20" y="15" width="{W - 40}" height="{H - 30}" rx="4" fill="{"#fef3c7" if paper else "#f1f5f9"}"/>',
            f'<line x1="24" y1="{base}" x2="{W - 24}" y2="{base}" stroke="#64748b" stroke-dasharray="4 3"/>',
            f'<line x1="24" y1="{fy:.1f}" x2="{W - 24}" y2="{fy:.1f}" stroke="#0ea5e9" stroke-dasharray="2 2"/>',
            f'<text x="{W - 26}" y="{fy - 4:.1f}" fill="#0369a1" font-size="9" text-anchor="end">solvent front</text>']
    for i, (lane, lab) in enumerate(zip(spots, labels)):
        x = 50 + i * 60
        body.append(f'<text x="{x}" y="{H - 20}" fill="#334155" font-size="10" text-anchor="middle">{lab}</text>')
        for rf, col in lane:
            y = base - rf * front * (base - top)
            body.append(f'<ellipse cx="{x}" cy="{y:.1f}" rx="9" ry="6" fill="{col}" opacity="0.85"/>')
    if title:
        body.append(f'<text x="{W / 2}" y="{H - 4}" fill="#94a3b8" font-size="11" text-anchor="middle">{title}</text>')
    return _wrap(W, H, "".join(body))


def swatch(rgb, label):
    r, g, b = (max(0, min(255, int(v))) for v in rgb)
    return _wrap(260, 120, f'<rect x="20" y="15" width="220" height="70" rx="10" fill="rgb({r},{g},{b})"/>'
                           f'<text x="130" y="108" fill="#cbd5e1" font-size="12" text-anchor="middle">{label}</text>')


def wells(values, lo=0.0, hi=3.0, labels_rows="ABCDEFGH", title=""):
    """96-well plate heat map (8 × 12 values)."""
    W, H = 12 * 30 + 50, 8 * 30 + 50
    body = [f'<rect x="10" y="10" width="{W - 20}" height="{H - 20}" rx="12" fill="#e2e8f0"/>']
    for r in range(8):
        body.append(f'<text x="24" y="{44 + r * 30}" fill="#334155" font-size="10">{labels_rows[r]}</text>')
        for c in range(12):
            v = values[r][c]
            t = 0 if hi == lo else max(0.0, min(1.0, (v - lo) / (hi - lo)))
            col = f"rgb({int(250 - 30 * t)},{int(250 - 120 * t)},{int(235 - 220 * t)})"
            body.append(f'<circle cx="{50 + c * 30}" cy="{40 + r * 30}" r="12" fill="{col}" stroke="#94a3b8" stroke-width="0.6"/>')
    for c in range(12):
        body.append(f'<text x="{50 + c * 30}" y="22" fill="#334155" font-size="9" text-anchor="middle">{c + 1}</text>')
    if title:
        body.append(f'<text x="{W / 2}" y="{H - 2}" fill="#94a3b8" font-size="11" text-anchor="middle">{title}</text>')
    return _wrap(W, H + 4, "".join(body), bg="#0b1022")


def surface(rows, title=""):
    """AFM-like height map from a 2D list of 0..1 heights."""
    n = len(rows)
    cell = 260 / n
    body = []
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            v = max(0.0, min(1.0, v))
            col = f"rgb({int(40 + 215 * v)},{int(20 + 150 * v * v)},{int(90 - 60 * v)})"
            body.append(f'<rect x="{10 + j * cell:.1f}" y="{10 + i * cell:.1f}" width="{cell + 0.5:.1f}" height="{cell + 0.5:.1f}" fill="{col}"/>')
    if title:
        body.append(f'<text x="140" y="288" fill="#94a3b8" font-size="11" text-anchor="middle">{title}</text>')
    return _wrap(280, 296, "".join(body))


def ring(n, r, seed_angle=0.0):
    """n points on a circle (helper for drawing)."""
    return [(r * math.cos(seed_angle + 2 * math.pi * k / n), r * math.sin(seed_angle + 2 * math.pi * k / n)) for k in range(n)]
