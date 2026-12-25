from pathlib import Path
from typing import List

from conf import BASE_DIR

SOCIAL_MEDIA_DOUYIN = "douyin"
SOCIAL_MEDIA_TENCENT = "tencent"
SOCIAL_MEDIA_TIKTOK = "tiktok"
SOCIAL_MEDIA_BILIBILI = "bilibili"
SOCIAL_MEDIA_KUAISHOU = "kuaishou"


def get_supported_social_media() -> List[str]:
    return [SOCIAL_MEDIA_DOUYIN, SOCIAL_MEDIA_TENCENT, SOCIAL_MEDIA_TIKTOK, SOCIAL_MEDIA_KUAISHOU]


def get_cli_action() -> List[str]:
    return ["upload", "login", "watch"]


async def set_init_script(context):
    # [声浪] stealth 默认关(上游 issue#307/#325): stealth.min.js 触发 patchright 1.58.2 的
    # CSP 改写 → blob Web Worker 被拦 → 抖音上传卡 0% 失败; 需要时 SAU_FORCE_STEALTH=1。
    import os
    if (os.environ.get("SAU_FORCE_STEALTH") or "") == "1":
        stealth_js_path = Path(BASE_DIR / "utils/stealth.min.js")
        await context.add_init_script(path=stealth_js_path)
    return context
