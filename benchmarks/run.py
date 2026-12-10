"""Run five comparable ApacheBench scenarios and write raw results and a report."""
import argparse
import datetime
import platform
import re
import shutil
import statistics
import subprocess
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
SCENARIOS = (
    ('01_nginx_static', 'Статика Nginx', 'http://localhost/sample.html'),
    ('02_gunicorn_static', 'Статика Gunicorn', 'http://localhost:8081/benchmark/static'),
    ('03_gunicorn_dynamic', 'Динамика Gunicorn', 'http://localhost:8081/benchmark/dynamic'),
    ('04_nginx_proxy', 'Nginx без кеша', 'http://localhost/benchmark/dynamic'),
    ('05_nginx_cache', 'Nginx с кешем', 'http://localhost/benchmark/cached'),
)


def fetch(url, headers=None):
    with urlopen(Request(url, headers=headers or {}), timeout=10) as response:
        if response.status != 200:
            raise RuntimeError(f'{url}: HTTP {response.status}')
        return response.read(), response.headers


def metric(output, pattern):
    match = re.search(pattern, output, re.MULTILINE)
    if not match:
        raise RuntimeError(f'ApacheBench metric missing: {pattern}')
    return float(match.group(1))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('-n', type=int, default=10000)
    parser.add_argument('-c', type=int, default=50)
    parser.add_argument('-r', '--repeats', type=int, default=3)
    args = parser.parse_args()
    if not 1 <= args.c <= args.n or args.repeats < 1:
        parser.error('Require 1 <= concurrency <= requests and repeats >= 1')
    ab = shutil.which('ab')
    if not ab:
        parser.error('ApacheBench (ab) not found')
    expected = (ROOT.parent / 'static' / 'sample.html').read_bytes()
    for _, _, url in SCENARIOS:
        body, _ = fetch(url)
        if body != expected:
            raise RuntimeError(f'Unexpected response body: {url}')
    _, headers = fetch(SCENARIOS[0][2], {'Accept-Encoding': 'gzip'})
    if headers.get('Content-Encoding') != 'gzip' or not headers.get('Expires'):
        raise RuntimeError('Nginx gzip or browser cache headers missing')
    # Use a new key to prove a cold MISS followed by a warm HIT.
    check_url = SCENARIOS[-1][2] + '?check=' + str(time.time_ns())
    _, cold = fetch(check_url)
    _, warm = fetch(check_url)
    if (cold.get('X-Cache-Status'), warm.get('X-Cache-Status')) != ('MISS', 'HIT'):
        raise RuntimeError('Expected proxy cache MISS followed by HIT')

    directory = ROOT / 'results' / datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    directory.mkdir(parents=True)
    rows = []
    for key, title, url in SCENARIOS:
        measurements = []
        for i in range(1, args.repeats + 1):
            fetch(url)
            if key == '05_nginx_cache' and fetch(url)[1].get('X-Cache-Status') != 'HIT':
                raise RuntimeError('Cache is not warm')
            command = [ab, '-n', str(args.n), '-c', str(args.c), url]
            result = subprocess.run(command, capture_output=True, text=True)
            output = result.stdout + result.stderr
            (directory / f'{key}_{i}.txt').write_text(output, encoding='utf-8')
            if result.returncode or metric(output, r'^Failed requests:\s+(\d+)') != 0:
                raise RuntimeError(f'Failed benchmark: {key}, attempt {i}')
            if re.search(r'^Non-2xx responses:\s+[1-9]\d*', output, re.MULTILINE):
                raise RuntimeError(f'Non-2xx responses: {key}')
            if metric(output, r'^Document Length:\s+(\d+)') != len(expected):
                raise RuntimeError(f'Unexpected document length: {key}')
            measurements.append((
                metric(output, r'^Requests per second:\s+([\d.]+)'),
                metric(output, r'^Time per request:\s+([\d.]+)'),
                metric(output, r'^\s*95%\s+(\d+)'),
            ))
            print(f'{key} #{i}: {measurements[-1][0]} RPS', flush=True)
        rows.append((title, *(statistics.median(col) for col in zip(*measurements))))
    static_ratio = rows[0][1] / rows[1][1]
    dynamic_ratio = rows[0][1] / rows[2][1]
    cache_ratio = rows[4][1] / rows[3][1]
    report = [
        '# Результаты нагрузочного тестирования',
        '',
        f'Дата: {datetime.datetime.now().isoformat(timespec="seconds")}. Клиент: {platform.platform()}.',
        f'Документ: {len(expected)} байт; запросов: {args.n}; параллельность: {args.c}; повторов: {args.repeats}.',
        'Медианы повторов; HTTP без keep-alive и без gzip в ab. Кеш предварительно прогрет; MISS/HIT проверены.',
        '',
        '| Сценарий | RPS | Среднее время, мс | P95, мс | Ошибки |',
        '|---|---:|---:|---:|---:|',
        *[f'| {title} | {rps:.2f} | {latency:.3f} | {p95:.0f} | 0 |'
          for title, rps, latency, p95 in rows],
        '',
        f'- Nginx Static / Gunicorn Static: **{static_ratio:.2f}×** по RPS.',
        f'- Nginx Static / Gunicorn Dynamic: **{dynamic_ratio:.2f}×** по RPS.',
        f'- Nginx Cache / Nginx Proxy: **{cache_ratio:.2f}×** по RPS.',
        '',
        'Сравнение относится к данной конфигурации и синтетическому документу, а не к производительности всего Django-сайта.',
    ]
    (directory / 'report.md').write_text('\n'.join(report) + '\n', encoding='utf-8')
    print(f'Report: {directory / "report.md"}')


if __name__ == '__main__':
    try:
        main()
    except (URLError, RuntimeError) as exc:
        raise SystemExit(f'Benchmark aborted: {exc}') from exc
