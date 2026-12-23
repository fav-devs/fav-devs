"""Draws the GitHub numbers and trophies in the README.

    pip install fonttools brotli
    GITHUB_TOKEN=... python3 art/stats.py --fetch    get new numbers, then draw
    python3 art/stats.py                             draw the numbers in stats.json again

.github/workflows/stats.yml runs it every day.
"""
import json, os, sys, urllib.request
from datetime import date

from draw import HERE, r, text

LOGIN = 'fav-devs'
DATA = HERE / 'stats.json'
QUERY = '''query($login: String!) {
  user(login: $login) {
    pullRequests { totalCount }
    issues { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) {
      totalCount
      nodes { stargazerCount languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } } }
    }
    contributionsCollection { contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } } }
  }
}'''


def fetch():
    ask = urllib.request.Request(
        'https://api.github.com/graphql',
        json.dumps({'query': QUERY, 'variables': {'login': LOGIN}}).encode(),
        {'Authorization': f'Bearer {os.environ["GITHUB_TOKEN"]}', 'Content-Type': 'application/json'})
    with urllib.request.urlopen(ask, timeout=60) as reply:
        answer = json.load(reply)
    if answer.get('errors'):
        sys.exit(f'GitHub said: {answer["errors"]}')
    DATA.write_text(json.dumps(shape(answer['data']['user']), indent=1) + '\n')


def shape(user):
    repos, size = user['repositories'], {}
    for repo in repos['nodes']:
        for edge in repo['languages']['edges']:
            size[edge['node']['name']] = size.get(edge['node']['name'], 0) + edge['size']
    whole = sum(size.values()) or 1
    calendar = user['contributionsCollection']['contributionCalendar']
    return {
        'total': calendar['totalContributions'],
        'days': [[d['date'], d['contributionCount']] for w in calendar['weeks'] for d in w['contributionDays']],
        'stars': sum(repo['stargazerCount'] for repo in repos['nodes']),
        'pulls': user['pullRequests']['totalCount'],
        'issues': user['issues']['totalCount'],
        'repos': repos['totalCount'],
        'languages': [[n, round(s / whole * 100, 1)] for n, s in sorted(size.items(), key=lambda x: -x[1])[:6]],
    }


def streaks(days):
    """The streak that is still going, and the longest one. A day that has just begun does not end it."""
    best = run = 0
    for _, n in days:
        run = run + 1 if n else 0
        best = max(best, run)
    now = 0
    for _, n in reversed(days[:-1] if days and not days[-1][1] else days):
        if not n:
            break
        now += 1
    return now, best


THEMES = {
    'light': dict(ink='#17181b', soft='#59636e', bar='#ff5436', track='#e9e9ea'),
    'dark': dict(ink='#f0f3f6', soft='#9198a1', bar='#ff5436', track='#262c36'),
}
LANGS = ['#1f4dff', '#ff5436', '#f5b700', '#10b27c', '#ff86dc', '#06a6f0']


def path(d, fill):
    return f'<path fill="{fill}" d="{d}"/>'


def save(name, w, h, label, body):
    (HERE / name).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label}">{body}</svg>\n')


def stats(d, mode):
    c, w, h = THEMES[mode], 1000, 400
    now, best = streaks(d['days'])
    top = max(d['days'], key=lambda x: x[1])
    day = date.fromisoformat(top[0])
    facts = [(f'{d["total"]:,}', 'contributions in a year'), (str(now), 'days in a row right now'), (str(best), 'days in a row at best'), (str(top[1]), f'on the busiest day, {day.day} {day:%B}')]
    out, label = '', []
    for i, (big, small) in enumerate(facts):
        x = i * 250
        out += path(text(big, x, 58, 64, 800)[0], c['ink']) + path(text(small, x, 88, 18, 500)[0], c['soft'])
        label.append(f'{big} {small}')
    # one bar for each week, from the first full week
    days = d['days']
    weeks = [sum(n for _, n in days[i:i + 7]) for i in range(len(days) % 7, len(days), 7)]
    most, step = max(weeks) or 1, w / len(weeks)
    for i, n in enumerate(weeks):
        tall = max(4, n / most * 150)
        out += f'<rect x="{r(i * step)}" y="{r(285 - tall)}" width="{r(step - 4)}" height="{r(tall)}" rx="4" fill="{c["bar"] if n else c["track"]}"/>'
    x, gap = 0, 3
    known = sum(p for _, p in d['languages']) or 1
    at = 0
    for i, (name, part) in enumerate(d['languages']):
        wide = part / known * (w - gap * (len(d['languages']) - 1))
        out += f'<rect x="{r(x)}" y="318" width="{r(wide)}" height="20" rx="{r(min(6, wide / 2))}" fill="{LANGS[i]}"/>'
        x += wide + gap
        words, long = text(f'{name} {part:.0f}%', at + 18, 372, 18, 600)
        out += f'<circle cx="{r(at + 6)}" cy="366" r="6" fill="{LANGS[i]}"/>' + path(words, c['ink'])
        at += long + 44
        label.append(f'{name} {part:.0f}%')
    save(f'stats-{mode}.svg', w, h, 'My GitHub in numbers: ' + ', '.join(label) + '. A bar shows each week.', out)


STEPS = [1, 10, 25, 50, 100, 250, 500, 1000, 2500, 5000, 10000, 25000, 50000]
METALS = [('#c9783f', '#1f0e03'), ('#b9c0c9', '#14181d'), ('#ffc21a', '#1f1600')]
CUP = ('M34 14H126V26H150C152 60 140 84 116 92C109 104 99 111 88 114V130H106C112 130 115 134 115 140V146H45V140C45 134 48 130 54 130H72V114'
       'C61 111 51 104 44 92C20 84 8 60 10 26H34ZM34 38H22C23 56 28 68 38 75C35 64 34 52 34 38ZM126 38C126 52 125 64 122 75C132 68 137 56 138 38Z')


def trophies(d, mode):
    c, w, h = THEMES[mode], 1000, 216
    won = [('Contributions', d['total']), ('Longest streak', streaks(d['days'])[1]), ('Public projects', d['repos']), ('Pull requests', d['pulls']), ('Stars', d['stars']), ('Issues', d['issues'])]
    won = [x for x in won if x[1] >= STEPS[0]]
    out, label = '', []
    for i, (name, n) in enumerate(won):
        level = sum(n >= s for s in STEPS)
        metal, ink = METALS[min(2, (level - 1) // 3)]
        x = (i + .5) * w / len(won)
        size = 34 if n < 1000 else 28
        after = f'Next at {STEPS[level]:,}' if level < len(STEPS) else 'All steps done'
        out += f'<path transform="translate({r(x - 80)} 0)" fill="{metal}" fill-rule="evenodd" d="{CUP}"/>'
        out += path(text(f'{n:,}', x, 67, size, 800, 'middle')[0], ink)
        out += path(text(name, x, 178, 19, 700, 'middle')[0], c['ink']) + path(text(after, x, 202, 16, 500, 'middle')[0], c['soft'])
        label.append(f'{name} {n:,}')
    save(f'trophies-{mode}.svg', w, h, 'GitHub trophies: ' + ', '.join(label), out)


if __name__ == '__main__':
    if '--fetch' in sys.argv:
        fetch()
    data = json.loads(DATA.read_text())
    for mode in THEMES:
        stats(data, mode)
        trophies(data, mode)
