"""One fixed, read-only GitHub App capability. Activated on a private Unix socket."""
import json
import os
import re
import sys
import time
from pathlib import Path

import jwt
import requests

API = 'https://api.github.com'


def issue(session, policy):
    rid = policy['repository_id']
    repo = policy['repository']
    if type(rid) is not int or rid <= 0 or not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', repo):
        raise ValueError('invalid policy')
    app = int(os.environ['CF_APP_ID'])
    installation = int(os.environ['CF_INSTALLATION_ID'])
    key = (Path(os.environ['CREDENTIALS_DIRECTORY']) / 'app.pem').read_bytes()
    now = int(time.time())
    signed = jwt.encode({'iss': str(app), 'iat': now-60, 'exp': now+240}, key, algorithm='RS256')
    headers = {'Authorization': 'Bearer '+signed, 'Accept': 'application/vnd.github+json'}
    common = {'timeout': (3, 5), 'allow_redirects': False}
    target = session.get(f'{API}/repos/{repo}/installation', headers=headers, **common)
    target.raise_for_status()
    data = target.json()
    if data['id'] != installation or data['app_id'] != app or data.get('suspended_at'):
        raise ValueError('installation mismatch')
    permissions = {'contents': 'read', 'metadata': 'read', 'issues': 'read', 'pull_requests': 'read'}
    rsp = session.post(f'{API}/app/installations/{installation}/access_tokens', headers=headers,
                       json={'repository_ids': [rid], 'permissions': permissions}, **common)
    if rsp.status_code != 201:
        raise RuntimeError('issuance refused')
    grant = rsp.json()
    token = grant['token']
    try:
        access = {'Authorization': 'Bearer '+token}
        allowed = session.get(API+'/installation/repositories', headers=access, **common)
        allowed.raise_for_status()
        listing = allowed.json()
        repos = listing['repositories']
        if (grant.get('permissions') != permissions or listing['total_count'] != 1 or len(repos) != 1
                or repos[0]['id'] != rid or repos[0]['full_name'] != repo or not repos[0]['private']):
            raise ValueError('scope mismatch')
        return token
    except Exception:
        session.delete(API+'/installation/token', headers={'Authorization': 'Bearer '+token}, **common)
        raise


def reply(status, body):
    out = sys.stdout.buffer
    out.write(f'HTTP/1.0 {status}\r\nCache-Control: no-store\r\nContent-Type: text/plain\r\nContent-Length: {len(body)}\r\n\r\n'.encode() + body)
    out.flush()


def main():
    src = sys.stdin.buffer
    if src.readline(256) not in (b'GET /token HTTP/1.1\r\n', b'GET /token HTTP/1.0\r\n'):
        reply('400 Bad Request', b''); return
    for _ in range(32):
        line = src.readline(1024)
        if line == b'\r\n': break
        if not line.endswith(b'\r\n'): reply('400 Bad Request', b''); return
    else:
        reply('400 Bad Request', b''); return
    with requests.Session() as session:
        session.trust_env = False
        try:
            policy = json.loads(Path('/etc/cf-github-access/architect.json').read_text())
            token = issue(session, policy)
        except Exception:
            reply('503 Service Unavailable', b''); return
        try:
            reply('200 OK', token.encode('ascii'))
        except (BrokenPipeError, OSError):
            session.delete(API+'/installation/token', headers={'Authorization':'Bearer '+token}, timeout=5, allow_redirects=False)


if __name__ == '__main__':
    main()
