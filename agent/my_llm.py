from langchain_openai import ChatOpenAI
from langchain_deepseek import ChatDeepSeek
from .env_utils import ALIYUN_API_KEY, ALIYUN_API_URL
from langchain_core.rate_limiters import InMemoryRateLimiter

# #调用阿里云百炼里边的deepseek模型
LLM = ChatOpenAI(
    model_name = "deepseek-r1-0528",  # 或deepseek-v3
    temperature = 0.5,
    api_key = ALIYUN_API_KEY,
    base_url = ALIYUN_API_URL
)



