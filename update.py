import json
import subprocess
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode

accounts = ['YunKuiLu', 'yun-yun']
repos = defaultdict(set)


def api(path):
    return json.loads(subprocess.check_output(['gh', 'api', '--paginate', '--slurp', path]))


for account in accounts:
    query = urlencode({'q': f'author:{account} is:pr is:merged is:public', 'per_page': 100})
    for page in api('search/issues?' + query):
        if page['incomplete_results'] or page['total_count'] > 1000:
            raise RuntimeError('Incomplete PR search')
        for pr in page['items']:
            repo = pr['repository_url'].split('/repos/')[1]
            if repo.split('/')[0].lower() not in ['yunkuilu', 'yun-yun']:
                repos[repo].add(pr['number'])


def stats(repo):
    authors = {u['login']: u['contributions'] for page in api(f'repos/{repo}/contributors?per_page=100') for u in page}
    mine = sum(authors.pop(a, 0) for a in accounts)
    rank = 1 + sum(n > mine for n in authors.values())
    return mine, f'# {rank}' if mine else '—'


rows = []
total = 0
with ThreadPoolExecutor(4) as pool:
    for repo, (count, rank) in zip(repos, pool.map(stats, repos)):
        total += count
        n = len(repos[repo])
        rows.append((-n, -count, repo, rank))

from PIL import ImageFont
from html import escape

font = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf' if Path('/System/Library/Fonts/Supplemental/Arial.ttf').exists() else 'DejaVuSans.ttf', 22, layout_engine=ImageFont.Layout.BASIC)
folder = Path('badges')
folder.mkdir(exist_ok=True)
lines = ['<h1 align="center">Hi, I’m YunKuiLu</h1>', '',
         '<p align="center">Java　 /　 Spring AI　 /　 AI Agents　 /　 MCP　 /　 Kafka</p>', '',
         '<p align="center">']
for neg, _, repo, rank in sorted(rows):
    n = -neg
    parts = [repo, f"{n} merged PR{'s' if n > 1 else ''}", rank]
    colors = ['#283444', '#167858', '#2365aa' if rank != '—' else '#657384']
    x = 0
    elements = []
    for part, color in zip(parts, colors):
        length = int(font.getlength(part))
        width = length + 26
        elements.append(f'<rect x="{x}" width="{width}" height="44" fill="{color}"/>')
        elements.append(f'<text x="{x+13}" y="30" textLength="{length}" lengthAdjust="spacingAndGlyphs">{escape(part)}</text>')
        x += width
    path = folder / (repo.replace('/', '--') + '.svg')
    path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{x/2}" height="22" viewBox="0 0 {x} 44" font-family="DejaVu Sans,sans-serif" font-size="22" fill="white">' + ''.join(elements) + '</svg>\n')
    label = escape(' · '.join(parts))
    lines.append(f'  <a href="https://github.com/{repo}"><img src="{path}" alt="{label}"></a>')
lines.append('</p>')
Path('README.md').write_text('\n'.join(lines)+'\n')
