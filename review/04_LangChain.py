import os
import asyncio

from langchain.chat_models import init_chat_model
from langchain_core.messages import SystemMessage,HumanMessage

# 建立与大模型的连接
llm = init_chat_model(
    model="deepseek-chat",
    model_provider="openai",
    api_key=os.getenv("DEEPSEEK_API_KEY", ""),   # 密钥从环境变量读取，不要写死在代码里
    base_url="https://api.deepseek.com/v1",
    temperature=0,
)

# 准备提示词
messages = [
    SystemMessage(content="你是一位经验丰富的 Python 工程师，用一句话回答。"),
    HumanMessage(content="什么是装饰器？")
]

async def main():
    response = await llm.ainvoke(messages)
    print(f"大模型返回结果:{response.text}")




if __name__ == '__main__':
    asyncio.run(main())

