#!/usr/bin/env python3
"""Render all profile images and accessible README captions from a local snapshot."""
import argparse
import json
import re
from datetime import date
from html import escape
from pathlib import Path

from hero import write_hero
from update_stats import DAY, metrics

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets'
CYAN, GOLD, INK, MUTED = '#22d3ee', '#f59e0b', '#e6eff9', '#a0b2c9'


def text(x, y, value, size=18, color=INK, weight=500, anchor='start', tracking=0):
    return (f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{anchor}" letter-spacing="{tracking}">{escape(str(value))}</text>')


def icon(x, y, path, color=CYAN, scale=1):
    return (f'<path transform="translate({x} {y}) scale({scale})" d="{path}" stroke="{color}" '
            'stroke-linecap="round" stroke-linejoin="round" stroke-width="1.9" fill="none"/>')


def svg(name, title, body, width=560, height=320):
    content = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title">
<title id="title">{escape(title)}</title>
<style>text{{font-family:Arial,Helvetica,sans-serif}}</style>
<rect x="1" y="1" width="{width-2}" height="{height-2}" rx="18" fill="#0b0f17" stroke="#263448" stroke-width="2"/>
{body}
</svg>
'''
    (ASSETS / f'{name}.svg').write_text(content, encoding='utf-8')


def heading(label, index, color=CYAN):
    return (f'<rect x="26" y="23" width="5" height="20" rx="2" fill="{color}"/>'
            + text(44, 41, label, 21, INK, 700, tracking=1.6)
            + text(532, 40, f'/ 0{index}', 17, color, 700, 'end', 2))


def number(stats, key):
    return f'{stats[key]:,}' if key in stats else '—'


def stat_bar(stats):
    fields = [
        ('repositories', 'Repositories', 'M5 21V5Q5 3 8 3H20V21H8Q5 21 5 18Q5 15 8 15H20M10 7H15'),
        ('stars', 'Stars', 'M12 2L15 8.5L22 9.5L17 14.5L18.3 22L12 18.3L5.7 22L7 14.5L2 9.5L9 8.5Z'),
        ('contributions', 'Contributions', 'M2 12H7L10 3L14 21L17 12H22'),
        ('followers', 'Followers', 'M3 21V19Q3 14 10 14T17 19V21M10 3a4 4 0 1 1 0 8a4 4 0 1 1 0-8M17 4Q23 7 17 11M19 15Q23 16 23 21'),
    ]
    labels = [f'{label}: {number(stats, key)}' for key, label, _ in fields]
    alt = '; '.join(labels) + '. Contributions cover the last 365 days.'
    for columns, suffix in ((4, ''), (2, '-small')):
        body = ''
        for i, (key, label, path) in enumerate(fields):
            x, y = 300 * (i % columns), 116 * (i // columns)
            color = (CYAN, GOLD)[i % 2]
            if x:
                body += f'<path d="M{x} {y+23}v70" stroke="#28384a" stroke-width="2"/>'
            body += f'<rect x="{x+32}" y="{y+29}" width="58" height="58" rx="15" fill="{color}" fill-opacity=".09"/>'
            body += icon(x + 44, y + 41, path, color, 1.4)
            body += text(x + 112, y + 57, number(stats, key), 38, INK, 700)
            body += text(x + 112, y + 84, label, 21, MUTED)
        svg('stats' + suffix, alt, body, 300 * columns, 116 * (4 // columns))
    return alt


TOOLS = {
    'Python': '<path fill="#509ad3" d="M9 14V8Q9 2 20 2T31 8V19Q31 22 26 22H15Q8 22 8 29H6Q1 29 1 20Q1 12 6 12H20V10H9Z"/><path fill="#ffd34e" d="M31 26V32Q31 38 20 38T9 32V27Q9 24 15 24H26Q33 24 33 12H35Q39 12 39 20T34 28H20V30H31Z"/><circle cx="15" cy="6" r="1.7"/><circle cx="25" cy="34" r="1.7"/>',
    'JavaScript': '<rect x="2" y="2" width="36" height="36" rx="4" fill="#f7df1e"/>' + text(35, 33, 'JS', 21, '#151519', 700, 'end'),
    'TypeScript': '<rect x="2" y="2" width="36" height="36" rx="4" fill="#347dcc"/>' + text(35, 33, 'TS', 21, '#ffffff', 700, 'end'),
    'React': '<circle cx="20" cy="20" r="3.8" fill="#61dafb"/>' + ''.join(f'<ellipse cx="20" cy="20" rx="19" ry="7" transform="rotate({a} 20 20)" stroke="#61dafb" stroke-width="1.8" fill="none"/>' for a in (0, 60, 120)),
    'Linux': '<path fill="#080c13" stroke="#8599b1" d="M11 15Q9 1 20 1T29 15Q42 34 27 36H12Q-1 33 11 15Z"/><ellipse cx="20" cy="25" rx="10" ry="11" fill="white"/><path stroke="white" stroke-width="5" stroke-linecap="round" d="M16 9v3M24 9v3"/><path stroke="#111622" stroke-width="2" d="M17 10v2M23 10v2"/><path fill="#ffc044" d="M13 15L20 11L27 15L20 19ZM7 29L18 37L3 36ZM33 29L22 37L37 36Z"/>',
    'Docker': '<g fill="#32a8ff">' + ''.join(f'<rect x="{x*6+2}" y="{y*6+3}" width="5" height="5"/>' for y, row in enumerate(([3], [1, 2, 3], range(5))) for x in row) + '<path d="M1 22H31Q29 18 32 14L36 19H40Q40 23 34 24Q30 35 15 35Q3 35 1 22"/></g>',
    'Git': '<rect x="6" y="6" width="28" height="28" rx="3" transform="rotate(45 20 20)" fill="#f65b42"/><path d="M12 9L28 25M19 16V31" stroke="#111622" stroke-width="3"/>' + ''.join(f'<circle cx="{x}" cy="{y}" r="3.3" fill="#111622"/>' for x, y in ((19, 16), (19, 30), (28, 25))),
    'Figma': '<path fill="#f24e1e" d="M20 2H14a6 6 0 0 0 0 12H20Z"/><path fill="#ff7262" d="M20 2H26a6 6 0 0 1 0 12H20Z"/><path fill="#a259ff" d="M20 14H14a6 6 0 0 0 0 12H20Z"/><circle cx="26" cy="20" r="6" fill="#1abcfe"/><path fill="#0acf83" d="M20 26H14a6 6 0 1 0 6 6Z"/>',
}


def toolkit():
    for columns, suffix in ((4, ''), (2, '-small')):
        body = heading('TOOLKIT', 1) if columns == 4 else text(18, 40, 'TOOLKIT', 24, CYAN, 700, tracking=2)
        for i, (label, logo) in enumerate(TOOLS.items()):
            x = (23 if columns == 4 else 18) + i % columns * 131
            y = 66 + i // columns * 120
            body += (f'<g transform="translate({x} {y})"><rect width="121" height="110" rx="13" fill="#111622" stroke="#233349"/>'
                     f'<g transform="translate(39 15) scale(1.08)">{logo}</g>'
                     + text(60, 88, label, 18, INK, 600, 'middle') + '</g>')
        svg('toolkit-strip' + suffix, ', '.join(TOOLS), body, 560 if columns == 4 else 288, 80 + 120 * (8 // columns))


def projects():
    body = heading('FEATURED PROJECTS', 2, GOLD)
    body += '<rect x="24" y="65" width="512" height="156" rx="14" fill="#111622" stroke="#304057"/>'
    film = '''<g transform="rotate(-9)" fill="none" stroke="#f5ad30" stroke-width="3">
<rect width="81" height="65" rx="6"/><path d="M0 13H81M0 52H81"/>
<path d="M6 6H76M6 59H76" stroke-dasharray="8 8" stroke-width="6"/>
<path d="M34 23L51 33L34 43Z" fill="#f5ad30"/></g>'''
    body += f'<g transform="translate(405 108)">{film}</g>'
    body += icon(490, 80, 'M5 19L19 5M6 5H19V18', MUTED)
    body += text(44, 113, 'reactccbm', 35, CYAN, 700) + text(44, 151, 'Cinema club website · FSBM', 21)
    body += '<circle cx="51" cy="188" r="6" fill="#f7df1e"/>' + text(66, 194, 'JavaScript   /   CSS   /   HTML', 18, MUTED)
    body += text(26, 275, 'NEXT', 16, MUTED, 700, tracking=2)
    for x, width, label in ((104, 162, 'Data pipelines'), (277, 138, 'AI models'), (426, 110, 'Linux')):
        body += f'<rect x="{x}" y="246" width="{width}" height="45" rx="12" fill="#141d29"/>'
        body += text(x + width // 2, 275, label, 18, INK, 500, 'middle')
    alt = 'reactccbm: FSBM cinema club website. Next: data pipelines, AI models and Linux.'
    svg('projects', alt, body)
    small = text(20, 40, 'FEATURED', 24, GOLD, 700, tracking=2) + icon(236, 18, 'M5 19L19 5M6 5H19V18', GOLD)
    small += f'<g transform="translate(85 89) scale(1.3)">{film}</g>'
    small += text(20, 233, 'reactccbm', 36, CYAN, 700)
    small += text(20, 276, 'FSBM cinema club', 26) + text(20, 309, 'website', 26)
    small += text(20, 351, 'JavaScript · CSS · HTML', 21, MUTED)
    small += text(20, 410, 'NEXT', 20, GOLD, 700, tracking=2)
    for i, label in enumerate(('Data pipelines', 'AI models', 'Linux')):
        small += text(20, 450 + i * 36, label, 24)
    svg('projects-small', alt, small, 288, 560)


def links():
    rows = [
        ('LinkedIn', 'zouhair-sakane', 'M4 9V20M4 4V4.4M10 9V20M10 13Q11 8 16 9T20 14V20'),
        ('Portfolio', 'zouhair-sakane.cv', 'M2 12A10 10 0 1 0 22 12A10 10 0 1 0 2 12M2 12H22M12 2Q3 12 12 22Q21 12 12 2'),
    ]
    for index, (label, handle, path) in enumerate(rows):
        y = 114 if not index else 55
        color = CYAN if not index else GOLD
        body = heading('LINKS', 3) if not index else ''
        body += icon(29, y - 16, path, color, 1.26) + text(78, y + 7, label, 22, INK, 700)
        body += text(470, y + 7, handle, 20, MUTED, 500, 'end')
        body += icon(498, y - 12, 'M5 19L19 5M6 5H19V18', color)
        svg(label.lower(), f'{label}: {handle}', body, height=y + 55)
        sy = 129 if not index else 72
        small = '' if index else text(20, 40, 'LINKS', 24, CYAN, 700, tracking=2)
        small += icon(18, sy - 16, path, color, 1.25) + text(62, sy + 8, label, 26, INK, 700)
        small += icon(238, sy - 12, 'M5 19L19 5M6 5H19V18', color)
        svg(label.lower() + '-small', f'{label}: {handle}', small, 288, sy + 72)


def activity(stats):
    body = heading('ACTIVITY', 4, GOLD)
    small = text(18, 40, 'ACTIVITY', 24, GOLD, 700, tracking=2)
    labels = []
    for i, (key, label) in enumerate((('current_streak', 'Current streak'), ('best_streak', 'Best streak'), ('this_year', 'This year'))):
        x = 99 + i * 181
        value = number(stats, key)
        labels.append(f'{label}: {value}')
        body += text(x, 217, value, 32, GOLD if i == 0 else INK, 700, 'middle')
        body += text(x, 247, label, 18, MUTED, 500, 'middle')
        small += text(18, 220 + 46 * i, label, 23, MUTED) + text(268, 220 + 46 * i, value, 26, INK, 700, 'end')
    if 'calendar' in stats:
        snapshot = stats['calendar']
        end = date.fromisoformat(snapshot['through'])
        start = end - 364 * DAY
        first_sunday = start - (start.weekday() + 1) % 7 * DAY
        colors = ['#202e40', '#10505e', '#0d7686', '#14a5b8', CYAN]
        grid = []
        for i in range(365):
            day = start + i * DAY
            col, row = divmod((day - first_sunday).days, 7)
            count = snapshot['active'].get(day.isoformat(), 0)
            level = sum(count >= t for t in (1, 3, 6, 10))
            grid.append(f'<rect x="{29 + col * 9.5}" y="{68 + row * 10}" width="7.5" height="8" rx="1.5" fill="{colors[level]}"/>')
        cells = ''.join(grid)
        body += cells
        small += f'<g transform="translate(4 27) scale(.5 .94)">{cells}</g>'
        small += text(18, 76, f'To {end:%d %b %Y}', 21, MUTED)
        body += text(29, 165, f'365 days to {end:%d %b %Y}', 16, MUTED)
        for i, color in enumerate(colors):
            body += f'<rect x="{397 + i * 15}" y="153" width="11" height="11" rx="2" fill="{color}"/>'
        body += text(529, 165, 'More', 16, MUTED, 500, 'end')
    else:
        body += text(280, 124, 'Calendar unavailable', 21, MUTED, 500, 'middle')
        small += text(18, 124, 'Calendar unavailable', 22, MUTED)
    alt = 'GitHub contributions over 365 days. ' + '; '.join(labels) + '.'
    svg('activity-fallback', alt, body, height=278)
    svg('activity-small', alt, small, 288, 346)
    return alt


def update_readme(captions):
    path = ROOT / 'README.md'
    original = updated = path.read_text(encoding='utf-8')
    for name, caption in captions.items():
        pattern = rf'(<!-- START:{name} -->.*?alt=")[^"]*(".*?<!-- END:{name} -->)'
        updated, count = re.subn(pattern, lambda m: m[1] + escape(caption) + m[2], updated, flags=re.S)
        if count != 1:
            raise ValueError(f'Expected one marked {name} image in README.md')
    if updated != original:
        path.write_text(updated, encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--portrait', type=Path, default=ROOT / 'source/portrait.png')
    parser.add_argument('--frames', type=int, default=12, choices=range(2, 25))
    parser.add_argument('--stats-only', action='store_true', help='Only refresh the data cards and README captions')
    args = parser.parse_args()
    ASSETS.mkdir(exist_ok=True)
    if not args.stats_only:
        write_hero(ASSETS, args.portrait, args.frames)
        toolkit()
        projects()
        links()
    cache = ASSETS / 'stats.json'
    stats = json.loads(cache.read_text()) if cache.exists() else {}
    stats.update(metrics(stats))
    update_readme({'stats': stat_bar(stats), 'activity': activity(stats)})
    print(f'Generated {"data cards" if args.stats_only else "dashboard"} in {ASSETS}')


if __name__ == '__main__':
    main()
