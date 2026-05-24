"""
LLM Council root agent for Google ADK CLI.

From repo root:
  uv run adk web llm_council_agent
"""

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from backend.adk.agent_factory import build_council_root_agent

root_agent = build_council_root_agent()
