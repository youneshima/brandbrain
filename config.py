"""
Brand Brain - Centralized Configuration

All tunable parameters are defined here. Load from environment variables 
where appropriate for sensitive values (API keys).
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# =============================================================================
# API Keys (from environment)
# =============================================================================
SUPERMEMORY_API_KEY: str = os.getenv("SUPERMEMORY_API_KEY", "")
ONEROUTER_API_KEY: str = os.getenv("ONEROUTER_API_KEY", "")

# =============================================================================
# Supermemory Settings
# =============================================================================
SUPERMEMORY_BASE_URL = "https://api.supermemory.ai"
DEFAULT_CONTAINER_TAG_PREFIX = "brand:"

# =============================================================================
# Reasoning Engine Settings
# =============================================================================
SIMILARITY_THRESHOLD = 0.71        # Lower threshold to accept results sooner
MAX_HOPS = 3
SEARCH_LIMIT = 10                  # Results per search call

# =============================================================================
# LLM Settings (via OneRouter)
# =============================================================================
ONEROUTER_BASE_URL = "https://llm.onerouter.pro/v1"
DEFAULT_MODEL = "gpt-5.2"          # Main chatbot model
REFINEMENT_MODEL = "gpt-5-mini"    # Cheaper model for query refinement
DEFAULT_TEMPERATURE = 0.7
REFINEMENT_TEMPERATURE = 0.3      # Lower temp for more focused refinement

# =============================================================================
# Application Settings
# =============================================================================
APP_HOST = "0.0.0.0"
APP_PORT = 8000
DEBUG_MODE = os.getenv("DEBUG", "false").lower() == "true"
