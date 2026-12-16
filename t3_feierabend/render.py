"""Render fixed-size SVG rows and a compact layout for narrow chats."""

from html import escape
from urllib.parse import quote


def departure_marker(minutes, status, x, dark):
    colors = {
        "on": "#53dc9e" if dark else "#00985e",
        "late": "#ff777d" if dark else "#d52234",
    }
    signal = ""
    if status in colors:
        offset = -16 if minutes >= 10 else -12
        signal = (
            f'<path transform="translate({offset} 4)" stroke="{colors[status]}" '
            'stroke-width="1.5" stroke-linecap="round" fill="none" '
            'd="M0 5 A5 5 0 0 1 5 0 M3 5 A2 2 0 0 1 5 3"/>'
            '<circle cy="21" r="1.6"/>'
        )
    if minutes == 0:
        label = '<text y="20" font-size="18">*</text>'
    else:
        value = minutes if minutes is not None else "–"
        label = f'<text y="17">{value}</text>'
    opacity = "1" if signal else "0.65"
    return (
        f'<g transform="translate({x} 0)" text-anchor="middle" opacity="{opacity}" '
        f'font-size="13" font-weight="700">{signal}{label}</g>'
    )


def line_color(route):
    if route.color:
        return route.color
    line = route.line.upper()
    metro = {
        "U1": "#ce151c",
        "U2": "#93519a",
        "U3": "#d75b00",
        "U4": "#008357",
        "U6": "#895328",
    }
    return metro.get(
        line,
        "#175aa1" if line.endswith(("A", "B")) or line.startswith("N") else "#c81018",
    )


def badge(routes, rows, dark, columns, show_direction=False):
    extra = 88 if show_direction else 0
    ink, muted = ("#eef0f4", "#bac2ce") if dark else ("#252f40", "#526074")
    groups = []
    for index, (route, trips) in enumerate(zip(routes, rows, strict=True)):
        row, col = divmod(index, columns)
        count = min(columns, len(routes) - row * columns)
        x = (columns - count + col) * (246 + extra)
        divider = f'<path d="M-12 5v16" stroke="{muted}" opacity=".55"/>' if col else ""
        markers = "".join(
            departure_marker(
                *(trips[i] if i < len(trips) else (None, "scheduled")),
                pos + extra,
                dark,
            )
            for i, pos in enumerate((149, 185))
        )
        box = max(21, len(route.line) * 8 + 9)
        text = route.label + (
            " → " + route.direction.split(",")[0] if show_direction else ""
        )
        label = escape(text)
        fit = (
            f'textLength="{116 + extra - box}" lengthAdjust="spacingAndGlyphs"'
            if len(text) * 7 > 116 + extra - box
            else ""
        )
        groups.append(f"""<g transform="translate({x} {row * 28})">{divider}
          <rect y="3" width="{box}" height="20" rx="5" fill="{line_color(route)}"/>
          <text x="{box / 2}" y="17" text-anchor="middle" font-weight="700" fill="white">{escape(route.line)}</text>
          <text x="{box + 8}" y="17" font-weight="600" {fit}>{label}</text>
          {markers}<text x="{222 + extra}" y="17" text-anchor="end" font-size="10" fill="{muted}">MIN</text>
        </g>""")
    width, height = dimensions(len(routes), columns, show_direction)
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}"><g fill="{ink}" font-family="Arial,sans-serif" font-size="12">{"".join(groups)}</g></svg>'
    return 'url("data:image/svg+xml,' + quote(svg, safe="") + '")'


def dimensions(n, columns, show_direction):
    extra = 88 if show_direction else 0
    return columns * (246 + extra) - 24, 28 * ((n + columns - 1) // columns)


def stylesheet(config, rows, stamp):
    selector = (
        '[data-workspace-area="composer"][data-chat-composer-overlay]:not([inert])'
    )
    n = len(config.routes)
    css = f"""
@keyframes feierabend{stamp} {{ to {{ visibility: hidden }} }}
{selector}::after {{
  content: ""; position: absolute; right: 12px; bottom: 0;
  pointer-events: none; background: right center / contain no-repeat;
  animation: feierabend{stamp} 0s linear {config.refreshSeconds * 3}s forwards;
}}
"""
    for columns in sorted({1, min(2, n), n}):
        width, height = dimensions(n, columns, config.showDirection)
        css += f"""
@media (min-width: {0 if columns == 1 else width + 390}px) {{
  {selector} {{ padding-bottom: {height}px; }}
  {selector}::after {{
    width: min({width}px, calc(100% - 16px)); height: {height}px;
    background-image: {badge(config.routes, rows, False, columns, config.showDirection)};
  }}
  .dark {selector}::after {{ background-image: {badge(config.routes, rows, True, columns, config.showDirection)}; }}
}}
"""
    return css
