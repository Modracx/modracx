"""Draw the "one order, start to finish" animation as SVG, for light and dark themes.

    python3 scripts/generate_order_story.py

Every element's resting style is the finished scene, with the parcel delivered.
Visitors who ask for reduced motion see that still picture instead.
"""
from generate_charts import ROOT, THEMES, WIDTH, rule, svg, text

LOOP = 16  # seconds
HEIGHT = 452
TITLE = "What happens when someone presses Buy"

LEFT, WALL_1, WALL_2, RIGHT = 27, 249, 471, 693
ROOF, FLOOR, GROUND = 80, 250, 420
SHAFT = 672          # the order drops to the lower floor here
UPPER, LOWER = 241, 411  # height of the order's centre on each floor
FALL = "cubic-bezier(.5,0,.9,.6)"

rules = []  # CSS collected while drawing


def animate(name, resting, *frames):
    """Register keyframes given in seconds; returns the class attribute."""
    steps = "".join(f"{second / LOOP * 100:.2f}%{{{css}}}" for second, css in frames)
    rules.append(f".{name}{{{resting};animation:{name} {LOOP}s cubic-bezier(.45,0,.2,1) infinite}}"
                 f"@keyframes {name}{{{steps}}}")
    return f'class="{name}"'


def appear(name, start, length=.35, end=15.2):
    """Fade in at start, stay, and fade out before the loop restarts."""
    return animate(name, "opacity:1", (0, "opacity:0"), (start, "opacity:0"), (start + length, "opacity:1"),
                   (end, "opacity:1"), (end + .5, "opacity:0"), (LOOP, "opacity:0"))


def move(x, y, extra=""):
    return f"transform:translate({x}px,{y}px);{extra}"


def box(x, y, w, h, fill="none", stroke=None, rx=0):
    line = f' stroke="{stroke}" stroke-width="2"' if stroke else ""
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{rx}" fill="{fill}"{line}/>'


def building(t):
    ink = t["ink"]
    path = (f"M{LEFT} {GROUND}V{ROOF}H{RIGHT}V{GROUND}"
            f"M{LEFT} {FLOOR}H{SHAFT - 16}"
            # inner walls stop short of each floor, leaving a doorway
            f"M{WALL_1} {ROOF}V{FLOOR - 36}M{WALL_2} {ROOF}V{FLOOR - 36}"
            f"M{WALL_1} {FLOOR}V{GROUND - 40}M{WALL_2} {FLOOR}V{GROUND - 40}"
            f"M0 {GROUND}H{WIDTH}")
    out = [f'<path d="{path}" fill="none" stroke="{ink}" stroke-width="2"/>']
    for x, y, name, tool in (
        (LEFT, ROOF, "Storefront", "Pascal, frontend-dev-tools"), (WALL_1, ROOF, "Server", "Webadmin"),
        (WALL_2, ROOF, "Database", "Dabiro"), (WALL_2, FLOOR, "Admin", "admin-dev-tools"),
        (WALL_1, FLOOR, "Stock", "Invyte"), (LEFT, FLOOR, "Doorstep", "Delivered"),
    ):
        out.append(text(x + 14, y + 25, name, ink, 18, display=True))
        label = text(x + 14, y + 43, tool, t["dim"])
        out.append(f'<g {appear("delivered", 12.8)}>{label}</g>' if name == "Doorstep" else label)
    return out


def storefront(t):
    ink, soft, accent, panel = t["ink"], t["soft"], t["accent"], t["panel"]
    shirt = "M88 172l9-5q6 6 12 0l9 5 5 11-8 4-3-4v23H94v-23l-3 4-8-4z"
    page = appear("page", .35, .3)
    loading = animate("loading", "transform-origin:62px 0;transform:scaleX(1)",
                      (0, "transform:scaleX(0);opacity:1"), (.1, "transform:scaleX(0)"), (.6, "transform:scaleX(1)"),
                      (15.2, "transform:scaleX(1);opacity:1"), (15.7, "transform:scaleX(1);opacity:0"),
                      (LOOP, "transform:scaleX(1);opacity:0"))
    press = animate("press", "transform-origin:170px 205px", (0, "transform:scale(1)"), (1.6, "transform:scale(1)"),
                    (1.75, "transform:scale(.9)"), (1.95, "transform:scale(1)"), (LOOP, "transform:scale(1)"))
    return [
        box(62, 136, 152, 90, panel, ink),  # filled, so the order drops out from behind it
        f'<path {loading} d="M62 149H214" stroke="{accent}" stroke-width="2"/>',
        f"<g {page}>", box(72, 158, 62, 58, soft),
        f'<path d="{shirt}" transform="translate(0 1)" fill="{panel}" stroke="{ink}" stroke-width="1.5" stroke-linejoin="round"/>',
        box(142, 160, 58, 5, ink), box(142, 171, 40, 4, t["mid"]), box(142, 180, 48, 4, t["mid"]),
        f"<g {press}>", box(142, 194, 56, 22, accent), text(170, 210, "Buy", t["on"], 14, "middle", display=True),
        "</g></g>",
    ]


def cursor(t):
    path = animate("cursor", "opacity:0;" + move(180, 206),
                   (0, "opacity:0;" + move(226, 236)), (.7, "opacity:0;" + move(226, 236)),
                   (.9, "opacity:1;" + move(222, 232)), (1.55, "opacity:1;" + move(180, 206)),
                   (2.3, "opacity:1;" + move(180, 206)), (2.7, "opacity:0;" + move(186, 212)),
                   (LOOP, "opacity:0;" + move(186, 212)))
    return [f'<g {path}><path d="M0 0V16l4-4 3 6 3-1.5-3-6h6z" fill="{t["ink"]}" stroke="{t["panel"]}" '
            'stroke-width="1.5" stroke-linejoin="round"/></g>']


def server(t):
    out = []
    for i, load in enumerate((58, 40, 50)):
        y, start = 136 + i * 30, 3.4 + i * .25
        out += [box(290, y, 140, 24, "none", t["ink"]), f'<circle cx="304" cy="{y + 12}" r="4" fill="{t["mid"]}"/>',
                f'<circle {appear(f"lamp{i}", start, .15)} cx="304" cy="{y + 12}" r="4" fill="{t["accent"]}"/>',
                box(356, y + 10, 62, 4, t["mid"])]
        meter = animate(f"meter{i}", "transform-origin:356px 0;transform:scaleX(1)",
                        (0, "transform:scaleX(0)"), (start, "transform:scaleX(0)"), (start + .6, "transform:scaleX(1)"),
                        (15.2, "transform:scaleX(1)"), (15.7, "transform:scaleX(0)"), (LOOP, "transform:scaleX(0)"))
        out.append(f"<g {meter}>{box(356, y + 10, load, 4, t['accent'])}</g>")
    return out


def database(t):
    ink = t["ink"]
    out = [box(512, 136, 140, 18, ink)]
    widths = ((22, 44, 20), (22, 34, 14), (22, 50, 20))
    for i, row in enumerate(widths):
        y = 154 + i * 18
        out += [box(x, y + 7, w, 4, t["mid"]) for x, w in zip((520, 556, 622), row)]
        out.append(rule(512, y + 18, 652, y + 18, t["mid"]))
    row = animate("row", "opacity:1;transform:none", (0, "opacity:0;transform:translateX(-18px)"),
                  (5.6, "opacity:0;transform:translateX(-18px)"), (6.1, "opacity:1;transform:none"),
                  (15.2, "opacity:1;transform:none"), (15.7, "opacity:0;transform:none"), (LOOP, "opacity:0;transform:none"))
    out += [f"<g {row}>", box(512, 208, 140, 18, t["accent"]),
            *[box(x, 215, w, 4, t["on"]) for x, w in ((520, 22), (556, 40), (622, 20))], "</g>"]
    out += [box(x, 136, 1.5, 90, t["panel"]) for x in (548, 614)]
    out.append(box(512, 136, 140, 90, "none", ink))
    return out


def admin(t):
    ink, accent, mid = t["ink"], t["accent"], t["mid"]
    out = [box(512, 306, 140, 84, "none", ink), rule(512, 322, 652, 322, mid), box(520, 312, 30, 4, mid)]
    # the toolbar at the top of the page, with its switch
    knob = animate("knob", move(10, 0), (0, move(0, 0)), (8.4, move(0, 0)), (8.7, move(10, 0)),
                   (15.2, move(10, 0)), (15.7, move(0, 0)), (LOOP, move(0, 0)))
    out += [box(620, 309, 22, 10, mid, rx=5), f'<g {appear("switch", 8.4, .3)}>{box(620, 309, 22, 10, accent, rx=5)}</g>',
            f'<circle {knob} cx="626" cy="314" r="3.5" fill="{t["panel"]}"/>']
    for i, w in enumerate((62, 48, 56)):
        y = 334 + i * 22
        out += [f'<circle cx="527" cy="{y}" r="6" fill="none" stroke="{mid}" stroke-width="2"/>', box(542, y - 2, w, 4, mid)]
    tick = animate("tick", "stroke-dasharray:12;stroke-dashoffset:0", (0, "stroke-dashoffset:12"),
                   (8.9, "stroke-dashoffset:12"), (9.2, "stroke-dashoffset:0"), (LOOP, "stroke-dashoffset:0"))
    out += [f'<g {appear("done", 8.6, .3)}><circle cx="527" cy="334" r="7" fill="{accent}"/>',
            f'<path {tick} d="M523.5 334l2.5 2.7 4.5-5" fill="none" stroke="{t["on"]}" stroke-width="2"/>',
            box(542, 332, 62, 4, accent), "</g>"]
    return out


def stock(t):
    ink, soft = t["ink"], t["soft"]
    out = [f'<path d="M262 {GROUND}V318M340 {GROUND}V318M262 346H340M262 384H340'
           f'M380 {GROUND}V318M458 {GROUND}V318M380 346H458M380 384H458M262 304H458" fill="none" stroke="{ink}" stroke-width="2"/>']
    out += [box(x, y, w, h, soft, ink) for x, y, w, h in (
        (268, 324, 26, 22), (268, 358, 34, 26), (308, 364, 26, 20), (386, 320, 30, 26), (422, 328, 28, 18), (398, 362, 40, 22))]
    # the hoist trolley and its cable
    trolley = animate("trolley", move(0, 0), (0, move(0, 0)), (9.7, move(0, 0)), (10.1, move(-36, 0)), (10.3, move(-36, 0)),
                      (10.7, move(0, 0)), (LOOP, move(0, 0)))
    cable = animate("cable", "transform-origin:0 306px;transform:scaleY(.1)", (0, "transform:scaleY(.1)"),
                    (10.1, "transform:scaleY(.1)"), (10.3, "transform:scaleY(1)"), (10.7, "transform:scaleY(1)"),
                    (11.2, "transform:scaleY(6.14)"), (11.35, "transform:scaleY(6.14)"), (11.7, "transform:scaleY(.1)"),
                    (LOOP, "transform:scaleY(.1)"))
    out += [f'<g {trolley}><path {cable} d="M360 306V320" stroke="{ink}" stroke-width="1.5"/>', box(353, 300, 14, 8, ink), "</g>"]
    return out


def doorstep(t):
    ink, accent = t["ink"], t["accent"]
    door = animate("door", "transform-origin:62px 0;transform:scaleX(.22)", (0, "transform:scaleX(1)"),
                   (13, "transform:scaleX(1)"), (13.7, "transform:scaleX(.22)"), (15, "transform:scaleX(.22)"),
                   (15.7, "transform:scaleX(1)"), (LOOP, "transform:scaleX(1)"))
    return [
        box(62, 312, 52, 108, t["glow"], ink),
        f"<g {door}>", box(62, 312, 52, 108, t["soft"], ink), f'<circle cx="105" cy="368" r="3" fill="{ink}"/>', "</g>",
        f'<path d="M54 304H122" stroke="{ink}" stroke-width="4"/>',
        box(166, 316, 52, 44, t["soft"], ink),
        f'<g {appear("window", 12.8, .3)}>{box(167, 317, 50, 42, t["glow"])}</g>',
        f'<path d="M192 316V360M166 338H218" stroke="{ink}" stroke-width="2"/>',
        f'<circle cx="138" cy="334" r="5" fill="{t["panel"]}" stroke="{ink}" stroke-width="2"/>',
        f'<circle {appear("lamp", 12.8, .2)} cx="138" cy="334" r="5" fill="{accent}" stroke="{ink}" stroke-width="2"/>',
    ]


def order(t):
    """The order itself: a blue square that becomes the label on a parcel."""
    parcel = animate("parcel", "opacity:1;" + move(146, 405),
                     (0, "opacity:0;" + move(324, 332)), (.3, "opacity:0;" + move(324, 332)),
                     (.7, "opacity:1;" + move(324, 332)), (10.3, "opacity:1;" + move(324, 332)),
                     (10.7, "opacity:1;" + move(360, 332)), (11.2, "opacity:1;" + move(360, 405)),
                     (11.7, "opacity:1;" + move(360, 405)), (12.8, "opacity:1;" + move(146, 405)),
                     (15.2, "opacity:1;" + move(146, 405)), (15.6, "opacity:0;" + move(146, 405)),
                     (15.7, "opacity:0;" + move(324, 332)), (LOOP, "opacity:0;" + move(324, 332)))
    token = animate("token", "opacity:1;" + move(146, 405),
                    (0, "opacity:0;" + move(170, 205)), (1.9, "opacity:0;" + move(170, 205, f"animation-timing-function:{FALL}")),
                    (2, "opacity:1;" + move(170, 207, f"animation-timing-function:{FALL}")),
                    (2.4, "opacity:1;" + move(170, UPPER)), (2.6, "opacity:1;" + move(170, UPPER)),
                    (3.5, "opacity:1;" + move(360, UPPER)), (4.5, "opacity:1;" + move(360, UPPER)),
                    (5.5, "opacity:1;" + move(582, UPPER)), (6.4, "opacity:1;" + move(582, UPPER)),
                    (7.1, "opacity:1;" + move(SHAFT, UPPER, f"animation-timing-function:{FALL}")),
                    (7.6, "opacity:1;" + move(SHAFT, LOWER)), (7.75, "opacity:1;" + move(SHAFT, LOWER)),
                    (8.4, "opacity:1;" + move(582, LOWER)), (9.4, "opacity:1;" + move(582, LOWER)),
                    (10.4, "opacity:1;" + move(360, LOWER)), (10.95, "opacity:1;" + move(360, LOWER)),
                    (11.2, "opacity:1;" + move(360, 405)), (11.7, "opacity:1;" + move(360, 405)),
                    (12.8, "opacity:1;" + move(146, 405)), (15.2, "opacity:1;" + move(146, 405)),
                    (15.6, "opacity:0;" + move(146, 405)), (LOOP, "opacity:0;" + move(146, 405)))
    return [f'<g {parcel}>{box(-14, -13, 28, 27, t["soft"], t["ink"])}</g>',
            f'<g {token}>{box(-8, -8, 16, 16, t["accent"])}</g>']


# Extra shades this scene needs, on top of the chart colours.
SHADES = {
    "light": {"soft": "#f1f1ec", "mid": "#b5b5ad", "glow": "#a3abf2", "on": "#f1f1ec"},
    "dark": {"soft": "#2b2b29", "mid": "#5a5a55", "glow": "#5b66cf", "on": "#121212"},
}


def main():
    for theme, shades in SHADES.items():
        rules.clear()
        t = {**THEMES[theme], **shades}
        body = [f'<rect width="{WIDTH}" height="{HEIGHT}" fill="{t["panel"]}"/>', text(LEFT, 48, TITLE, t["ink"], 26, display=True)]
        for draw in (building, server, database, admin, stock, doorstep, order, storefront, cursor):
            body += draw(t)
        still = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
        path = ROOT / "assets" / f"order-story-{theme}.svg"
        path.write_text(svg(WIDTH, HEIGHT, TITLE, body, "".join(rules) + still))
        print(f"Wrote {path} ({path.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
