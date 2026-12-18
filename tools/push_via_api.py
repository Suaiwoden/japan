#!/usr/bin/env python3
"""通过 GitHub REST API（Git Data API）推送当前仓库内容。
用于本机代理封锁 github.com git 端口、但放行 api.github.com 的情况。
需要环境变量 GITHUB_TOKEN（classic PAT，repo + workflow 权限）。
用法：GITHUB_TOKEN=ghp_xxx python3 tools/push_via_api.py [owner/repo] [branch] [message]
"""
import base64
import json
import os
import subprocess
import sys
import time
import urllib.request
import urllib.error

API = "https://api.github.com"
TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
if not TOKEN:
    sys.exit("缺少 GITHUB_TOKEN 环境变量")

REPO = sys.argv[1] if len(sys.argv) > 1 else "Suaiwoden/japan"
BRANCH = sys.argv[2] if len(sys.argv) > 2 else "main"
MSG = sys.argv[3] if len(sys.argv) > 3 else "kotoba-no-sekai: Phase 0/1 design + build-chain skeleton + CI"


def req(method, path, body=None, retries=4):
    url = API + path
    data = json.dumps(body).encode() if body is not None else None
    for attempt in range(retries):
        r = urllib.request.Request(url, data=data, method=method)
        r.add_header("Authorization", "Bearer " + TOKEN)
        r.add_header("Accept", "application/vnd.github+json")
        r.add_header("User-Agent", "kotoba-push")
        if data:
            r.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(r, timeout=60) as resp:
                return json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:
            txt = e.read().decode()
            if e.code in (403, 429) and attempt < retries - 1:
                wait = int(e.headers.get("Retry-After", "5"))
                print(f"  rate/403, wait {wait}s", flush=True)
                time.sleep(wait)
                continue
            sys.exit(f"HTTP {e.code} {method} {path}: {txt[:500]}")
        except Exception as e:
            if attempt < retries - 1:
                time.sleep(3)
                continue
            sys.exit(f"ERR {method} {path}: {e}")


def git_files():
    out = subprocess.check_output(["git", "ls-files", "-z"]).decode()
    return [f for f in out.split("\0") if f]


def main():
    # 确认仓库可访问
    info = req("GET", f"/repos/{REPO}")
    print("repo:", info["full_name"], "default:", info["default_branch"], flush=True)

    files = git_files()
    print(f"files: {len(files)}", flush=True)

    entries = []
    for i, path in enumerate(files):
        with open(path, "rb") as fh:
            content = fh.read()
        blob = req("POST", f"/repos/{REPO}/git/blobs", {
            "content": base64.b64encode(content).decode(),
            "encoding": "base64",
        })
        mode = "100755" if os.access(path, os.X_OK) and path.endswith(".sh") else "100644"
        entries.append({"path": path, "mode": mode, "type": "blob", "sha": blob["sha"]})
        if (i + 1) % 10 == 0:
            print(f"  blobs {i+1}/{len(files)}", flush=True)

    tree = req("POST", f"/repos/{REPO}/git/trees", {"tree": entries})
    print("tree:", tree["sha"], flush=True)

    # 现有分支头（空仓库则无父）
    parents = []
    try:
        ref = req("GET", f"/repos/{REPO}/git/ref/heads/{BRANCH}")
        parents = [ref["object"]["sha"]]
    except SystemExit:
        pass

    commit = req("POST", f"/repos/{REPO}/git/commits", {
        "message": MSG, "tree": tree["sha"], "parents": parents,
    })
    print("commit:", commit["sha"], flush=True)

    if parents:
        req("PATCH", f"/repos/{REPO}/git/refs/heads/{BRANCH}", {"sha": commit["sha"], "force": True})
    else:
        req("POST", f"/repos/{REPO}/git/refs", {"ref": f"refs/heads/{BRANCH}", "sha": commit["sha"]})
    print("PUSHED ->", f"https://github.com/{REPO}/tree/{BRANCH}", flush=True)


if __name__ == "__main__":
    main()
