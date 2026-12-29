import os
from dotenv import load_dotenv

load_dotenv()

# Application settings
APP_NAME = "Semantic Document Search API"
APP_VERSION = "1.0.0"

# Qdrant settings
QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY", "")

COLLECTION_NAME = os.getenv(
    "COLLECTION_NAME",
    "semantic_documents"
)

# Embedding model
MODEL_NAME = os.getenv(
    "MODEL_NAME",
    "sentence-transformers/all-MiniLM-L6-v2"
)

# API security
API_KEY = os.getenv("API_KEY", "week6-secret-key")