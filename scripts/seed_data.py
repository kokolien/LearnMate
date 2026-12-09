# scripts/seed_data.py
# 执行：python scripts/seed_data.py
# 用途：灌入本地开发测试账号
#
# 安全说明：脚本不再内置固定密码。
#   1) 优先读取环境变量 SEED_DEFAULT_PASSWORD；
#   2) 未设置时，为每个账号随机生成一次性密码并打印到控制台。
# 这样仓库里不出现任何可用凭据，误提交也不会泄露可直接登录的账号。

import asyncio
import uuid
import os
import secrets
from dotenv import load_dotenv      # python-dotenv：从 .env 文件加载环境变量
import asyncpg                       # PostgreSQL 异步驱动（脚本直接用它，简单直接）
from passlib.context import CryptContext
from pathlib import Path

path = Path(__file__).parent.parent
print(path)

# 兼容性补丁：同 auth.py，让 passlib 能读到 bcrypt 版本
import bcrypt as _b, types as _t
if not hasattr(_b, "__about__"):
    _b.__about__ = _t.SimpleNamespace(__version__=getattr(_b, "__version__", "4.x"))

load_dotenv(path / ".env.local")            # 从项目根目录的 .env.local 读配置（在根目录运行本脚本）

# 用环境变量拼出 asyncpg 的连接串（注意 asyncpg 用的是 postgresql:// 而非 +asyncpg）
DB_DSN = (
    f"postgresql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
    f"@{os.getenv('DB_HOST', 'localhost')}:{os.getenv('DB_PORT', 5433)}"
    f"/{os.getenv('DB_NAME', 'eduagent')}"
)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
TENANT_ID = "tenant_default"

# 演示用域名：使用通用示例域名，避免暴露内部命名
MAIL_DOMAIN = os.getenv("SEED_MAIL_DOMAIN", "example.local")


def _issue_password(prefix: str) -> str:
    """生成账号密码：优先用环境变量统一密码，否则生成一次性随机密码。"""
    fixed = os.getenv("SEED_DEFAULT_PASSWORD")
    if fixed:
        return fixed
    return f"{prefix}@{secrets.token_hex(4)}"


async def seed_users():
    """灌入 4 个测试账号（已存在则跳过）。"""
    conn = await asyncpg.connect(DB_DSN)             # 连接数据库
    print("✅ 数据库连接成功，开始灌入测试账号...")

    accounts = [
        {"username": "admin",     "role": "admin",   "prefix": "Admin"},
        {"username": "teacher01", "role": "teacher", "prefix": "Teacher"},
        {"username": "student01", "role": "student", "prefix": "Student"},
        {"username": "student02", "role": "student", "prefix": "Student"},
    ]

    created: list[tuple[str, str, str]] = []         # (邮箱, 角色, 密码明文，仅本次运行可见)
    try:
        for acc in accounts:
            pwd = _issue_password(acc["prefix"])
            email = f'{acc["username"]}@{MAIL_DOMAIN}'
            await conn.execute(
                """
                INSERT INTO users (id, tenant_id, username, email, password_hash, role)
                VALUES ($1, $2, $3, $4, $5, $6)
                ON CONFLICT (tenant_id, email) DO NOTHING
                """,
                str(uuid.uuid4()), TENANT_ID, acc["username"], email,
                pwd_context.hash(pwd),               # 存哈希，绝不存明文
                acc["role"],
            )
            created.append((email, acc["role"], pwd))

        print(f"✅ 测试账号处理完成（{len(accounts)} 个，已存在则跳过）：")
        print("   ⚠️ 以下密码只在本次运行有效，请立即记录，不会写入任何文件")
        for email, role, pwd in created:
            print(f"   {email:<28} [{role:<7}] {pwd}")
        if os.getenv("SEED_DEFAULT_PASSWORD"):
            print("   （本次使用环境变量 SEED_DEFAULT_PASSWORD 指定的统一密码）")
    finally:
        await conn.close()                           # 无论成败都关闭连接


if __name__ == "__main__":
    asyncio.run(seed_users())
