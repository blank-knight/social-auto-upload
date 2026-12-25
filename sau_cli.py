"""SAU 命令入口；平台参数与执行逻辑位于 sau_commands。

[声浪 Windows 打包补丁] 平台模块改为按需懒加载:
- 打包环境只带 5 个目标平台(抖音/B站/小红书/快手/视频号)的依赖,
  大鱼/知乎等平台依赖 opencv 等可选包, 不再在入口急切 import;
- 只 dispatch 到对应平台时才 import, 未装依赖的平台报清晰错误而非入口崩溃。
"""
from __future__ import annotations

import argparse
import asyncio
import importlib
import sys
from typing import Sequence

# name → sau_commands 下的模块名(懒加载)
PLATFORMS = {
    "article": "article",
    "douyin": "douyin",
    "kuaishou": "kuaishou",
    "xiaohongshu": "xiaohongshu",
    "bilibili": "bilibili",
    "tencent": "tencent",
    "alipay": "alipay",
    "weibo": "weibo",
    "hupu": "hupu",
    "facebook": "facebook",
    "facebook-page": "facebook_page",
    "instagram": "instagram",
    "youtube": "youtube",
    "baijiahao": "baijiahao",
    "dayu": "dayu",
    "xueqiu": "xueqiu",
    "zhihu": "zhihu",
    "wechat": "wechat",
}


def _load_platform(name: str):
    module_name = PLATFORMS.get(name)
    if module_name is None:
        raise RuntimeError(f"Unsupported platform: {name}")
    try:
        return importlib.import_module(f"sau_commands.{module_name}")
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            f"平台 {name} 的依赖未安装({exc.name}); "
            f"声浪打包环境仅内置 抖音/B站/小红书/快手/视频号"
        ) from exc


def build_parser() -> argparse.ArgumentParser:
    """组装平台命令；每个平台维护自己的参数和执行函数。"""
    parser = argparse.ArgumentParser(prog="sau", description="CLI for social-auto-upload.")
    platform_parsers = parser.add_subparsers(dest="platform", required=True)
    for name, module_name in PLATFORMS.items():
        try:
            mod = importlib.import_module(f"sau_commands.{module_name}")
        except ModuleNotFoundError:
            continue  # 依赖未装的平台不注册子命令(声浪打包环境仅内置 5 平台)
        mod.register(platform_parsers)
    return parser


async def dispatch(args: argparse.Namespace) -> int:
    """只按平台分发，不在入口重复平台的业务判断。"""
    if args.platform not in PLATFORMS:
        raise RuntimeError(f"Unsupported platform: {args.platform}")
    mod = _load_platform(args.platform)
    return await mod.run(args)


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    try:
        return asyncio.run(dispatch(args))
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
