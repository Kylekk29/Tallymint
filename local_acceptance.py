#!/usr/bin/env python3
"""Run Tallymint's committed code in an isolated local snapshot (no Actions)."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import socket

ROOT = Path(__file__).resolve().parent
ASSETS = ('Tallymint.html', 'License-Desk.html', 'web/index.html',
          'web/app.webmanifest', 'web/icon-192.png', 'web/icon-512.png')


def fingerprints(root):
    return {name: hashlib.sha256((root / name).read_bytes()).hexdigest()
            if (root / name).is_file() else None for name in ASSETS}


def clean_environment(root):
    # Do not inherit deployment configuration or service credentials.
    prefixes = ('TALLY_', 'AWS_', 'PG', 'POSTGRES_', 'SMTP_', 'STRIPE_',
                'DATABASE_', 'GITHUB_', 'GH_', 'AZURE_', 'GOOGLE_', 'PYTHON')
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith(prefixes) and not k.upper().endswith(
               ('_TOKEN', '_SECRET', '_PASSWORD', '_API_KEY'))}
    env['PATH'] = str(Path(sys.executable).parent) + os.pathsep + env.get('PATH', '')
    if not shutil.which('openssl', path=env['PATH']):
        for candidate in (
            r'C:\Program Files\Git\usr\bin',
            r'C:\Program Files\Git\mingw64\bin',
            r'C:\Program Files\OpenSSL-Win64\bin',
        ):
            if (Path(candidate) / 'openssl.exe').is_file():
                env['PATH'] = candidate + os.pathsep + env['PATH']
                break
    # Child Node/Chromium processes on Windows can be denied by the system
    # temp directory in managed runners; keep their artifacts inside the
    # disposable snapshot, which is cleaned up with the run.
    node_temp = root / '.node-temp'
    node_temp.mkdir(exist_ok=True)
    env['TEMP'] = env['TMP'] = str(node_temp)
    env['PYTHONUTF8'] = '1'
    env['NODE_PATH'] = str(ROOT / 'node_modules')
    qr = ROOT / 'node_modules/jsqr/dist/jsQR.js'
    if qr.is_file():
        env['TALLY_TEST_QR_DECODER'] = str(qr)
    return env


def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


def run(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--core-only', action='store_true', help='Explicitly omit browser tests; not a full acceptance run')
    parser.add_argument('--timeout', type=int, default=900, help='Timeout per command in seconds')
    args = parser.parse_args(argv)
    if args.timeout < 1:
        parser.error('--timeout must be positive')
    sha = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    logdir = Path(tempfile.mkdtemp(prefix='tally-acceptance-report-'))
    report = {'commit': sha, 'mode': 'core-only' if args.core_only else 'core-and-browser',
              'steps': [], 'not_run': ['GitHub Actions', 'PostgreSQL integration', 'Docker/Compose/Caddy/Windows launcher',
                                       'physical devices', 'real SMTP', 'offsite restore and production deployment']}
    if args.core_only:
        report['not_run'].append('browser regression')
    print(f'Committed snapshot: {sha}\nReports: {logdir}', flush=True)
    try:
        with tempfile.TemporaryDirectory(prefix='tally-acceptance-snapshot-') as tmp:
            root = Path(tmp)
            archive = root / 'source.tar'
            with archive.open('wb') as output:
                subprocess.run(['git', 'archive', '--format=tar', sha], cwd=ROOT, stdout=output, check=True)
            with tarfile.open(archive) as bundle:
                bundle.extractall(root, filter='data')
            archive.unlink()
            env = clean_environment(root)
            original = fingerprints(root)

            def step(name, command, cwd=root, check_assets=False):
                start = time.monotonic()
                status, code = 'FAIL', None
                with (logdir / (name + '.log')).open('w', encoding='utf-8') as log:
                    try:
                        proc = subprocess.run(command, cwd=cwd, env=env, stdout=log,
                                              stderr=subprocess.STDOUT, timeout=args.timeout)
                        code = proc.returncode
                        if code == 0:
                            status = 'PASS'
                            if check_assets and (None in original.values() or fingerprints(root) != original):
                                status = 'FAIL'
                                log.write('\nGenerated assets missing or differ from committed assets.\n')
                    except (OSError, subprocess.TimeoutExpired) as error:
                        log.write('\n' + str(error) + '\n')
                report['steps'].append({'name': name, 'status': status, 'exit_code': code,
                                        'seconds': round(time.monotonic() - start, 2)})
                print(f'{status} {name}', flush=True)

            py = sys.executable
            step('build', [py, 'build_frontend.py'], check_assets=True)
            step('compat-build', [py, 'build.py'], check_assets=True)
            for name in ('core.js', 'ui.js', 'test.cjs', 'web/sw.js'):
                step('syntax-' + name.replace('/', '-'), ['node', '--check', name])
            step('tracker', [py, 'validate_tracker.py'])
            step('tracker-tests', [py, '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_tracker.py'])
            step('python-syntax', [py, '-m', 'compileall', '-q', 'server'])
            step('server-tests', [py, '-m', 'unittest', 'discover', '-v'], root / 'server')
            for name in ('test.cjs', 'tests/merchant_ui.cjs', 'tests/specs.cjs', 'tests/workbook.cjs', 'tests/v2_smoke.cjs', 'tests/v2_ui_smoke.cjs'):
                step(name.replace('/', '-'), ['node', name])
            if not args.core_only:
                for name in ('landing', 'track', 'catalogue', 'auth_pages', 'register_layout', 'admin_directory'):
                    step('browser-' + name, ['node', f'tests/{name}.cjs'])
                for name in ('browser', 'p2_browser'):
                    env['TALLY_TEST_PORT'] = str(free_port())
                    step('browser-' + name, ['node', f'tests/{name}.cjs'])
    except (OSError, subprocess.SubprocessError, tarfile.TarError) as error:
        report['setup_error'] = str(error)
    report['passed'] = bool(report['steps']) and 'setup_error' not in report and all(
        item['status'] == 'PASS' for item in report['steps'])
    (logdir / 'summary.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print('Local scope:', 'PASS' if report['passed'] else 'FAIL', '| NOT RUN:', ', '.join(report['not_run']))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    sys.exit(run())
