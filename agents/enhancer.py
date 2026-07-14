"""Enhancer agent."""

from __future__ import annotations

from constants import AGENT_ENHANCER
from utils.parser import parse_enhanced_prompt

from .base import AgentBase


class EnhancerAgent(AgentBase):
    def __init__(self, *args, **kwargs) -> None:
        super().__init__(AGENT_ENHANCER, *args, **kwargs)

    def run(self, prompt: str) -> str:
        return parse_enhanced_prompt(self.generate(prompt))
