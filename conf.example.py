import os
from pathlib import Path

BASE_DIR = Path(__file__).parent.resolve()
XHS_SERVER = "http://127.0.0.1:11901"  # only used by xhs-related flows
LOCAL_CHROME_HEADLESS = True  # default headless behavior for uploader/examples
DEBUG_MODE = True  # default debug behavior
# Optional proxy for the YouTube uploader. Where youtube.com is blocked, direct
# connections time out and the (patchright) chromium does NOT use the system proxy.
# Point this at your local proxy port, e.g. "http://127.0.0.1:7890". None = no proxy.
YT_PROXY = None
# Optional extra Chromium launch args, e.g. ["--no-proxy-server"] when the host
# has a system proxy that patchright inherits but cannot reach. Default empty.
BROWSER_LAUNCH_ARGS = []

# ── 声浪定制: 浏览器选择(环境变量优先, 免捆绑浏览器) ──────────────
#   SAU_BROWSER_CHANNEL=msedge  → 用系统 Edge(Windows 必带, 打包版默认)
#   SAU_CHROME_PATH=...         → 直接指定浏览器可执行文件路径
BROWSER_CHANNEL = os.environ.get("SAU_BROWSER_CHANNEL", "") or "chromium"
LOCAL_CHROME_PATH = os.environ.get("SAU_CHROME_PATH", "") or ""  # optional, e.g. C:/Program Files/Google/Chrome/Application/chrome.exe
# biliup(B站上传)本地捆绑位, 免运行时下 GitHub; 空=用 PATH/自动下载
SAU_TOOLS_ROOT = os.environ.get("SAU_TOOLS_ROOT", "") or ""
# stealth.min.js 默认关(patchright<1.61 时注入会触发 CSP 改写拦死上传 worker, issue#307)
SAU_FORCE_STEALTH = os.environ.get("SAU_FORCE_STEALTH", "") == "1"
