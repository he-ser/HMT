import os
from pathlib import Path

from dotenv import load_dotenv


CURRENT_DIR = Path(__file__).resolve().parent

# Load the .env file from the project root directory.
load_dotenv(dotenv_path=CURRENT_DIR.parent / ".env", override=True)


ALIYUN_API_KEY = os.getenv("ALIYUN_API_KEY") 
ALIYUN_API_URL = os.getenv("ALIYUN_API_URL") 

# Keep OpenAI-compatible clients working even when only Aliyun-style names are set.
if ALIYUN_API_KEY and not os.getenv("OPENAI_API_KEY"):
    os.environ["OPENAI_API_KEY"] = ALIYUN_API_KEY
