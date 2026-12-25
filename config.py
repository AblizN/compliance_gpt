import os

from dotenv import load_dotenv

load_dotenv()  # reads .env into os.environ (does nothing if .env is missing)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

DATA_DIR = "data"
RAW_DIR = os.path.join(DATA_DIR, "raw")              # original PDFs go here
PROCESSED_DIR = os.path.join(DATA_DIR, "processed")  # cleaned text / chunks
CHROMA_DIR = os.path.join(DATA_DIR, "chroma")

EMBED_MODEL = "text-embedding-3-small"
CHAT_MODEL = "gpt-4o-mini"
SIMILARITY_THRESHOLD = 0.44
TOP_K = 5
# similarity beat mmr in tune.py: mmr missed a page and added other-regulation chunks
SEARCH_TYPE = "similarity"
MMR_FETCH_K = 20  # with mmr, k diverse chunks are picked out of this many top matches
REGULATIONS = ["gdpr", "hipaa", "ai_act"]
