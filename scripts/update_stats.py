#!/usr/bin/env python3
"""Refresh public profile data, keeping the last successful snapshot per source."""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path

USER = 'zhustler'
API = 'https://api.github.com'
CACHE = Path(__file__).resolve().parents[1] / 'assets' / 'stats.json'
DAY = timedelta(days=1)
QUERY = '''
query Profile($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar { weeks { contributionDays { date contributionCount } } }
    }
  }
}'''


def fetch(url, body=None):
    headers = {'User-Agent': 'zhustler-profile-readme'}
    if url.startswith(API + '/'):
        headers['Accept'] = 'application/vnd.github+json'
        if token := os.getenv('GITHUB_TOKEN'):
            headers['Authorization'] = f'Bearer {token}'
    data = None
    if body is not None:
        headers['Content-Type'] = 'application/json'
        data = json.dumps(body).encode()
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers), timeout=15) as response:
        return json.load(response) if url.startswith(API + '/') else response.read().decode()


def profile():
    user = fetch(f'{API}/users/{USER}')
    return {'repositories': user['public_repos'], 'followers': user['followers']}


def stars():
    total = 0
    page = 1
    while True:
        repos = fetch(f'{API}/users/{USER}/repos?type=owner&per_page=100&page={page}')
        total += sum(repo['stargazers_count'] for repo in repos)
        if len(repos) < 100:
            return {'stars': total}
        page += 1


class PublicCalendar(HTMLParser):
    """Pair GitHub's public calendar cells with their accessible contribution counts."""
    def __init__(self):
        super().__init__()
        self.cells = {}
        self.days = {}
        self.active = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'td' and 'data-date' in attrs:
            self.cells[attrs['id']] = attrs['data-date']
        elif tag == 'tool-tip':
            self.active = self.cells.get(attrs.get('for'))

    def handle_data(self, text):
        if self.active and (match := re.match(r'(No|[\d,]+) contributions? on ', text.strip())):
            value = match[1].replace(',', '')
            self.days[self.active] = 0 if value == 'No' else int(value)

    def handle_endtag(self, tag):
        if tag == 'tool-tip':
            self.active = None


def calendar(today, graphql):
    # A leap year's final day needs Jan 1 for the YTD counter as well.
    start = min(today - 364 * DAY, today.replace(month=1, day=1))
    if graphql:
        variables = {'login': USER, 'from': f'{start}T00:00:00Z', 'to': f'{today}T23:59:59Z'}
        result = fetch(f'{API}/graphql', {'query': QUERY, 'variables': variables})
        if result.get('errors'):
            raise ValueError('GitHub rejected the calendar query')
        collection = result['data']['user']['contributionsCollection']
        days = {day['date']: day['contributionCount']
                for week in collection['contributionCalendar']['weeks'] for day in week['contributionDays']}
    else:
        parser = PublicCalendar()
        parser.feed(fetch(f'https://github.com/users/{USER}/contributions'))
        days = parser.days
    # Reject incomplete responses rather than turning missing dates into inactive days.
    dates = ((start + i * DAY).isoformat() for i in range((today - start).days + 1))
    active = {key: days[key] for key in dates if days[key] > 0}
    return {'calendar': {'through': today.isoformat(), 'active': active}}


def collect(previous, today):
    stats = previous.copy()
    def refresh(name, source):
        try:
            stats.update(source())
        except (urllib.error.URLError, TimeoutError, ConnectionError, ValueError, KeyError, TypeError) as exc:
            print(f'{name} unavailable ({type(exc).__name__}); retaining saved data if available')
            return False
        return True

    refresh('Profile', profile)
    refresh('Stars', stars)
    if not os.getenv('GITHUB_TOKEN') or not refresh('GraphQL', lambda: calendar(today, True)):
        refresh('Public calendar', lambda: calendar(today, False))
    return stats


def metrics(stats):
    """Rolling-year totals; today's unfinished day doesn't break yesterday's streak."""
    if 'calendar' not in stats:
        return {}
    snapshot = stats['calendar']
    end = date.fromisoformat(snapshot['through'])
    active = snapshot['active']
    best = run = total = 0
    year = sum(count for key, count in active.items() if key.startswith(str(end.year)))
    for i in range(364, -1, -1):
        day = end - i * DAY
        count = active.get(day.isoformat(), 0)
        total += count
        if count:
            run += 1
            best = max(best, run)
        elif i:
            run = 0
    return {'contributions': total, 'current_streak': run, 'best_streak': best, 'this_year': year}


if __name__ == '__main__':
    previous = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    stats = collect(previous, datetime.now(timezone.utc).date())
    CACHE.parent.mkdir(exist_ok=True)
    CACHE.write_text(json.dumps(stats, indent=2, sort_keys=True) + '\n')
    print({**{k: v for k, v in stats.items() if k != 'calendar'}, **metrics(stats)})
