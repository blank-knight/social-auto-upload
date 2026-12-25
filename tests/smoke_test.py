#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""声浪定制分支冒烟测试(CI 与本地通用, 无浏览器依赖).

跑法: cp conf.example.py conf.py && python tests/smoke_test.py
覆盖:
  1. sau_cli 平台注册面(缺依赖平台应跳过, 5 主力平台必须在册)
  2. 免 opencv 导入链(屏蔽 cv2/numpy 等可选项后全平台 import 不炸)
  3. 浏览器通道纪律(仓内不得残留 channel 硬编码)
  4. stealth 注入必须默认关(上游 issue#307/#325 的病根)
  5. pyproject patchright >= 1.61
  6. 全仓 .py 可编译
"""
import compileall
import importlib

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

FAILED = []


def check(name, fn):
    try:
        fn()
        print(f"PASS  {name}")
    except Exception as e:
        FAILED.append(name)
        print(f"FAIL  {name}: {e}")


def _block_optional_deps():
    """把可选项伪造成'已安装但为空壳'→ import 必须不依赖它们。"""
    import types
    for mod in ("cv2", "numpy", "PIL", "yaml", "matplotlib", "flask"):
        m = types.ModuleType(mod)
        m.__dict__["__getattr__"] = lambda *a, **k: (_ for _ in ()).throw(
            ImportError(f"optional dep blocked: {mod}"))
        sys.modules[mod] = m


def t_conf():
    import conf  # noqa
    assert conf.BROWSER_CHANNEL in ("chromium", "msedge", "chrome", ""), "BROWSER_CHANNEL 取值异常"


def t_platform_registry():
    import sau_cli
    p = sau_cli.build_parser()
    actions = {a.dest for a in p._actions if hasattr(a, "choices")}
    sub = set()
    for a in p._actions:
        ch = getattr(a, "choices", None)
        if ch and "douyin" in ch:
            sub = set(ch)
    for must in ("douyin", "bilibili", "xiaohongshu", "kuaishou", "tencent"):
        assert must in sub, f"主力平台 {must} 未注册: {sorted(sub)}"


def t_import_chain_no_opencv():
    _block_optional_deps()
    for mod in ("sau_cli",):
        importlib.import_module(mod)
    import sau_commands  # noqa
    # 5 主力平台命令模块 import 不依赖 cv2
    for m in ("douyin", "bilibili", "xiaohongshu", "kuaishou", "tencent"):
        importlib.import_module(f"sau_commands.{m}")


def t_channel_discipline():
    hits = []
    for dirpath, _dirs, files in os.walk(os.path.join(ROOT, "uploader")):
        for f in files:
            if not f.endswith(".py"):
                continue
            p = os.path.join(dirpath, f)
            for i, line in enumerate(open(p, encoding="utf-8", errors="replace"), 1):
                if 'channel="chromium"' in line or '"channel": "chromium"' in line:
                    hits.append(f"{p}:{i}")
    assert not hits, f"浏览器通道硬编码残留(必须走 BROWSER_CHANNEL): {hits}"


def t_stealth_default_off():
    src = open(os.path.join(ROOT, "utils", "base_social_media.py"), encoding="utf-8").read()
    assert "SAU_FORCE_STEALTH" in src, "stealth 注入缺 SAU_FORCE_STEALTH 守卫(会复现 issue#307 上传死循环)"


def t_patchright_floor():
    src = open(os.path.join(ROOT, "pyproject.toml"), encoding="utf-8").read()
    import re
    m = re.search(r'patchright([><=!~]+)\s*([0-9.]+)', src)
    assert m, "pyproject 未声明 patchright 版本下限"
    major = int(m.group(2).split(".")[0])
    minor = int(m.group(2).split(".")[1])
    assert (major, minor) >= (1, 61), f"patchright 下限 {m.group(2)} < 1.61(CSP 改写 bug, issue#307)"


def t_compile_all():
    ok = compileall.compile_dir(ROOT, quiet=2, force=True, maxlevels=3)
    for dirpath, _d, files in os.walk(ROOT):
        if "__pycache__" in dirpath:
            for f in files:
                os.remove(os.path.join(dirpath, f))
    assert ok, "存在编译失败的 .py"


if __name__ == "__main__":
    check("conf 加载", t_conf)
    check("平台注册面(5 主力)", t_platform_registry)
    check("免 opencv 导入链", t_import_chain_no_opencv)
    check("浏览器通道纪律(零硬编码)", t_channel_discipline)
    check("stealth 默认关守卫", t_stealth_default_off)
    check("patchright >= 1.61 下限", t_patchright_floor)
    check("全仓可编译", t_compile_all)
    print("-" * 40)
    if FAILED:
        print(f"FAILED {len(FAILED)}: {FAILED}")
        sys.exit(1)
    print("ALL SMOKE TESTS PASSED")
