# -*- coding: utf-8 -*-
"""全量推送 d:\\策略 下所有 .py 到 GitHub (sunran1996/my_candle, main 分支)
按「目录名/文件名」路径放置; 已有文件自动更新(带 sha), 新文件自动创建.
用法: python push_all.py   (token 读自 d:/策略/github_token.txt 或环境变量 GH_TOKEN)
"""
import os, json, ssl, base64, time
import urllib.request as ur
import urllib.parse

REPO = 'sunran1996/my_candle'
ROOT = r'd:\策略'
TOKEN_FILE = os.path.join(ROOT, 'github_token.txt')


def github_put(token, path, content_b64, msg):
    ctx = ssl._create_unverified_context()
    h = {'Authorization': 'Bearer ' + token, 'User-Agent': 'YH08-push-all'}
    quoted = urllib.parse.quote(path, safe='/')
    api = f'https://api.github.com/repos/{REPO}/contents/{quoted}'
    last_err = None
    for attempt in range(3):
        try:
            try:
                r = json.loads(ur.urlopen(ur.Request(api, headers=h), timeout=12, context=ctx).read())
                sha = r.get('sha')
            except Exception:
                sha = None
            body = json.dumps({'message': msg, 'content': content_b64, 'branch': 'main',
                               **({'sha': sha} if sha else {})}).encode()
            ur.urlopen(ur.Request(api, data=body,
                                  headers={**h, 'Content-Type': 'application/json'},
                                  method='PUT'), timeout=20, context=ctx)
            return sha is not None  # True=更新, False=新建
        except Exception as e:
            last_err = e
            if attempt < 2:
                print(f'  推送重试 {attempt+1}/2 ({e.__class__.__name__})...')
                time.sleep(5 * (attempt + 1))
    raise last_err


def main():
    token = os.environ.get('GH_TOKEN', '')
    if not token and os.path.exists(TOKEN_FILE):
        token = open(TOKEN_FILE).read().strip()
    if not token:
        print('未找到 token (GH_TOKEN 或 github_token.txt)'); return

    files = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d != '__pycache__']
        for fn in filenames:
            if fn.endswith('.py'):
                rel = os.path.relpath(os.path.join(dirpath, fn), ROOT).replace('\\', '/')
                files.append(rel)
    files = sorted(f for f in files if f != 'push_all.py')

    print(f'共 {len(files)} 个 .py 文件 → {REPO} (main)')
    ok = fail = created = updated = 0
    for i, rel in enumerate(files, 1):
        full = os.path.join(ROOT, rel.replace('/', os.sep))
        with open(full, 'rb') as f:
            b64 = base64.b64encode(f.read()).decode('ascii')
        try:
            existed = github_put(token, rel, b64, f'push {rel}')
            if existed:
                updated += 1
            else:
                created += 1
            ok += 1
            print(f'  [{i:2d}/{len(files)}] {"更新" if existed else "新建"} {rel}')
        except Exception as e:
            fail += 1
            print(f'  [{i:2d}/{len(files)}] 失败 {rel}: {e}')
        time.sleep(0.2)
    print(f'\n完成: {ok} 成功 (新建 {created}, 更新 {updated}), {fail} 失败')


if __name__ == '__main__':
    main()
