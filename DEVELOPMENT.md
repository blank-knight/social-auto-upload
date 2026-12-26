# DEVELOPMENT.md — 声浪定制分支协作指南

本仓是 [dreammis/social-auto-upload](https://github.com/dreammis/social-auto-upload) 的 fork。
定制开发全部发生在 **`sl-windows-engine`** 分支（仓库默认分支已指向它）；
`main` 保持与上游同构，只用于同步上游更新，**不要在 main 上直接开发**。

相对上游的改动清单与原因见 [README.md](./README.md) 顶部「声浪定制改动」。

## 它在哪里被使用

声浪（AI 视频工作台桌面版，Electron + Python 后端）把这个引擎打进 Windows 安装包：
引擎代码 ≈2MB 落在安装目录 `resources/backend/sau-engine/`，
同一目录下还有独立 embeddable Python 运行时与 `python/Scripts/sau.cmd` 启动器。
引擎跑什么浏览器由环境变量决定（打包版指系统 Edge），**不捆绑浏览器二进制**。

## 环境搭建（开发）

```bash
git clone https://github.com/blank-knight/social-auto-upload.git
cd social-auto-upload
git checkout sl-windows-engine

cp conf.example.py conf.py        # 必做：没有 conf.py 直接跑会 ModuleNotFoundError

# Python 3.11 + uv（也可用 pip）
uv venv ~/.venvs/sau --python 3.11
uv pip install --python ~/.venvs/sau/bin/python -e .
~/.venvs/sau/bin/patchright install chromium   # 开发环境浏览器(打包版不需要)
```

WSL 注意：跑浏览器相关命令带 `DISPLAY=:0`（WSLg）；
手工执行 venv python 前先 `env -u PYTHONPATH`（宿主 PYTHONPATH 会把 numpy 搅坏）。

## 常用命令

```bash
sau --help                          # 平台子命令清单(缺依赖的平台会被跳过)
sau douyin login --account 主号 --headed    # 弹浏览器扫码登录, cookie 落 cookies/douyin_主号.json
sau douyin check --account 主号            # cookie 有效性
sau douyin upload-video --account 主号 --file x.mp4 --title ... --desc ... --tags a,b
sau bilibili upload-video ... --tid 36      # B 站走 biliup CLI(SAU_TOOLS_ROOT 可指本地捆绑)
```

关键环境变量：`SAU_BROWSER_CHANNEL`（如 `msedge`）、`SAU_CHROME_PATH`（直指浏览器可执行文件）、
`SAU_TOOLS_ROOT`（biliup 捆绑位根目录）、`SAU_FORCE_STEALTH=1`（恢复旧 stealth 注入，默认关——见下方坑）。

## 提交纪律

- 补丁保持**薄**：每条改动一个独立 commit，message 里写清"为什么"。
  将来 rebase 上游时按 commit 逐个过，厚补丁=冲突地狱。
- 涉及浏览器行为的改动，message 里附上判别指纹（日志特征/页面 console 报错原文），
  下一个人排障能直接对上号。
- `cookies/`、`logs/`、`conf.py` 永不进 git（已 gitignore，勿动）。

## 已知坑（动手前先读）

- **patchright <1.61 有 CSP 改写 bug**：注入 init script 时会补一条不含 `blob:` 的
  `script-src` → 抖音上传组件的 blob Web Worker 被拦 → 上传卡「文件解析中 0%」约 60s 后失败、
  无限重试。指纹：console 报 `Creating a worker from 'blob:...' violates CSP` + 零上传网络请求。
  修复=升级 patchright + 不注入 stealth.min.js（上游 issue #307/#325）。
- **平台首登/换环境首发会弹短信验证码**：无头模式填不了码，需要 `--headed` 让用户亲手输一次。
- embeddable Python（打包侧）带 `._pth` 隔离：sys.path 不自动含脚本目录，
  直接 `python sau_cli.py` 会平台注册为空——走 `sau.cmd → sau_entry.py`（先插引擎路径）。

## 分支模型

```
upstream/main ──merge/rebase──▶ main ──▶ sl-windows-engine（日常开发线）
```

上游有值得合入的修复时：`git fetch origin && git rebase origin/main`（在 sl-windows-engine 上），
冲突集中在 `uploader/douyin_uploader/main.py` 与 `pyproject.toml`。

## 自测检具(协作者必读)

你不需要声浪客户端代码即可完整自测——引擎与声浪之间只有 CLI 契约。
`scripts/shenglang_harness.py` 用与声浪后端**一字不差的调用序列**驱动引擎:

```bash
# ① 秒级无浏览器: 参数链/退出码/cookie 路径契约(每次改完必跑)
python scripts/shenglang_harness.py smoke

# ② 真扫码登录自测(用你自己的小号)
python scripts/shenglang_harness.py login --platform douyin --account mytest

# ③ 真发布自测(小号发一条, 验证上传链 rc=0)
python scripts/shenglang_harness.py upload --platform douyin --account mytest \
    --file demo.mp4 --title "测试" --desc "desc"
```

契约要点(改坏=声浪端报错):
- 登录成功必须落 `cookies/<platform>_<account>.json` 且为合法 JSON
- 成功 rc=0; 失败 rc!=0 且 stderr 有可读中文原因(声浪直接转述给用户)
- 声浪侧调用入口/参数见检具文件头注释
