"""本地模型路径解析。

背景：配置里的模型路径可能写成三种形式——
  1. 绝对路径            D:/weights/bge-m3
  2. 相对项目根          ./models/bge-m3
  3. 相对 backend 目录   models/bge-m3

历史代码统一按 backend 目录拼接，导致 `./models/bge-m3` 被解析成
`<root>/backend/models/bge-m3` 而加载失败。这里做一次统一兜底：
按「绝对路径 → 项目根 → backend → 当前工作目录」的顺序依次探测，
返回第一个真实存在的目录；都不存在时回退为项目根相对路径，
让调用方拿到一个语义明确的路径（错误信息更易读）。
"""

import os

_BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECT_DIR = os.path.dirname(_BACKEND_DIR)


def resolve_model_path(path: str) -> str:
    """把配置里的模型路径解析成本机可用的绝对路径。"""
    if not path:
        return path

    candidate = os.path.expanduser(path.strip())
    if os.path.isabs(candidate):
        return os.path.normpath(candidate)

    for base in (PROJECT_DIR, _BACKEND_DIR, os.getcwd()):
        resolved = os.path.normpath(os.path.join(base, candidate))
        if os.path.isdir(resolved):
            return resolved

    return os.path.normpath(os.path.join(PROJECT_DIR, candidate))


def is_model_dir(path: str) -> bool:
    """判断目录里是否真的有权重文件（避免空目录被当成可用模型）。"""
    if not os.path.isdir(path):
        return False
    return any(
        name.endswith((".bin", ".safetensors", ".json"))
        for name in os.listdir(path)
    )
