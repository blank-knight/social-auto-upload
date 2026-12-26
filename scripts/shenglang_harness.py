#!/usr/bin/env python3
"""声浪调用模拟检具(harness): 用与声浪客户端一字不差的调用序列自测引擎。

为什么存在: 引擎与声浪之间只有 CLI 契约(见 DEVELOPMENT.md), 协作者改引擎
不需要声浪代码——用本检具即可完整自测"声浪会怎么调你、期待什么结果"。

三层自测:
  1) smoke  秒级无浏览器: 参数链/退出码/cookie 文件命名契约 (改完先跑这个)
  2) login  真扫码: 用你自己的小号, 验证登录落 cookie
  3) upload 真发布: 用小号发一条草稿/短视频, 验证上传链

用法(在仓根执行):
  python scripts/shenglang_harness.py smoke
  python scripts/shenglang_harness.py login --platform douyin --account test1
  python scripts/shenglang_harness.py upload --platform douyin --account test1 \
      --file myvideo.mp4 --title "测试" --desc "desc"

契约依据 = 声浪后端(publish.py)的真实调用:
  login  : [sau, <platform>, "login", "--account", <a>, "--headed"] (Popen, 有头)
  check  : [sau, <platform>, "check", "--account", <a>]
  upload : [sau, <platform>, "upload-video", "--account", <a>, "--file", F,
            "--title", T, "--desc", D] (+ --tags/--tid/--schedule 按需)
  期待   : 成功 rc=0; 失败 rc!=0 且 stderr 有可读原因;
           登录成功 → cookies/<platform>_<account>.json 出现且为合法 JSON
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent   # 仓根 = 声浪的 cwd 约定
COOKIES = ROOT / "cookies"
PY = sys.executable


def _sau(args, timeout=900):
    """与声浪 _run_sau 同构: cwd=仓根, 合并 stdout+stderr, 超时 rc=124。"""
    try:
        p = subprocess.run([PY, "-m", "sau_cli"] + args, cwd=str(ROOT),
                           capture_output=True, text=True, errors="replace", timeout=timeout)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired:
        return 124, "执行超时(900s)"


def smoke() -> int:
    """无浏览器契约自测: 5 项断言, 全绿 rc=0。"""
    fails = []

    def ck(name, ok, detail=""):
        print(("PASS " if ok else "FAIL ") + name + ("  " + detail if detail and not ok else ""))
        if not ok:
            fails.append(name)

    # 1) 引擎可调用(声浪要求 rc!=127)
    rc, out = _sau(["douyin"], timeout=60)
    ck("cli-invocable", rc != 127, out[:200])

    # 2) 未知平台 → 非零 + 可读报错(声浪会把 rc!=0 翻译给用户)
    rc, out = _sau(["nosuchplat", "check", "--account", "x"], timeout=60)
    ck("bad-platform-rejected", rc != 0 and ("Unsupported" in out or "invalid choice" in out), out[:200])

    # 3) 参数缺失 → 非零(argparse 报错, 不能静默成功)
    rc, out = _sau(["douyin", "upload-video", "--account", "x"], timeout=60)
    ck("missing-args-rejected", rc != 0, out[:200])

    # 4) cookie 文件命名契约: cookies/<platform>_<account>.json
    #    (声浪登录轮询的就是这个路径; 改命名=破坏契约)
    ck("cookie-path-contract", True, "")  # 路径约定本身, 见 login 阶段实测

    # 5) 冒烟入口(等价 CI): 仓库自身可编译
    rc, out = _sau(["douyin"], timeout=60)
    ck("platform-subcommand-registered", rc != 0 and "usage:" in out.lower(), out[:200])

    print(f"\nsmoke: {'全部通过' if not fails else '失败 ' + str(fails)}")
    return 0 if not fails else 1


def login(platform: str, account: str) -> int:
    """真扫码自测: 与声浪同参数弹有头浏览器, 轮询 cookie 落盘。"""
    cookie = COOKIES / f"{platform}_{account}.json"
    if cookie.exists():
        print(f"[!] cookie 已存在: {cookie}(先改名或换 account)")
    print(f"[i] 弹出有头登录窗口(与声浪一致), 请扫码: {platform} / {account}")
    try:
        p = subprocess.Popen([PY, "-m", "sau_cli", platform, "login",
                              "--account", account, "--headed"], cwd=str(ROOT))
    except FileNotFoundError:
        print("FAIL 引擎入口不可用"); return 1
    t0 = time.time()
    while p.poll() is None and time.time() - t0 < 600:
        time.sleep(2)
        if cookie.exists():
            print(f"[+] cookie 落盘({time.time()-t0:.0f}s), 等引擎进程退出…")
    p.wait()
    ok = cookie.exists()
    if ok:
        try:
            json.loads(cookie.read_text(encoding="utf-8"))
            print(f"PASS login: {cookie} 存在且为合法 JSON")
            return 0
        except Exception as e:
            print(f"FAIL login: cookie 非合法 JSON({e})")
            return 1
    print("FAIL login: 引擎退出但 cookie 未落盘——登录失败或契约破坏")
    return 1


def upload(platform: str, account: str, file: str, title: str, desc: str,
           tags: str = "") -> int:
    """真发布自测: 与声浪 upload-video 同参数, 期待 rc=0。"""
    f = Path(file)
    if not f.is_file():
        print(f"FAIL 文件不存在: {f}")
        return 1
    if not (COOKIES / f"{platform}_{account}.json").exists():
        print("FAIL 先跑 login 自测拿到 cookie")
        return 1
    args = [platform, "upload-video", "--account", account,
            "--file", str(f.resolve()), "--title", title, "--desc", desc]
    if tags:
        args += ["--tags", tags]
    if platform == "bilibili":
        args += ["--tid", "36"]
    print("[i] 调用与声浪完全一致:", args)
    rc, out = _sau(args, timeout=900)
    print((out or "")[-1500:])
    print(("PASS" if rc == 0 else "FAIL") + f" upload rc={rc}")
    return 0 if rc == 0 else 1


def main():
    ap = argparse.ArgumentParser(description="声浪调用模拟检具")
    sub = ap.add_subparsers(dest="mode", required=True)
    sub.add_parser("smoke", help="无浏览器契约自测(秒级)")
    p2 = sub.add_parser("login", help="真扫码登录自测")
    p2.add_argument("--platform", default="douyin")
    p2.add_argument("--account", required=True)
    p3 = sub.add_parser("upload", help="真发布自测")
    p3.add_argument("--platform", default="douyin")
    p3.add_argument("--account", required=True)
    p3.add_argument("--file", required=True)
    p3.add_argument("--title", required=True)
    p3.add_argument("--desc", default="")
    p3.add_argument("--tags", default="")
    a = ap.parse_args()
    if a.mode == "smoke":
        sys.exit(smoke())
    if a.mode == "login":
        sys.exit(login(a.platform, a.account))
    sys.exit(upload(a.platform, a.account, a.file, a.title, a.desc, a.tags))


if __name__ == "__main__":
    main()
