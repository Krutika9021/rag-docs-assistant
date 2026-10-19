"""Answer generation.

* ``AnthropicLLM``  - uses Claude when ANTHROPIC_API_KEY is set.
* ``ExtractiveLLM`` - offline fallback: returns the sentences from the
  retrieved chunks that best overlap with the question (no API key needed).
"""
from __future__ import annotations

import os
import re

SYSTEM_PROMPT = (
    "You answer questions using ONLY the provided context. "
    "If the context does not contain the answer, say you don't know. "
    "Be concise and mention which source you used."
)


def build_prompt(question: str, contexts: list[dict]) -> str:
    blocks = [
        f"[Source: {c['source']}]\n{c['text']}" for c in contexts
    ]
    joined = "\n\n".join(blocks)
    return f"Context:\n{joined}\n\nQuestion: {question}\nAnswer:"


_WORD = re.compile(r"[a-z0-9]+")


def _tokens(text: str) -> set[str]:
    return set(_WORD.findall(text.lower()))


class ExtractiveLLM:
    name = "extractive"

    def generate(self, question: str, contexts: list[dict]) -> str:
        q_tokens = _tokens(question)
        scored = []
        for ctx in contexts:
            for sentence in re.split(r"(?<=[.!?])\s+(?=[A-Z`])", ctx["text"]):
                overlap = len(q_tokens & _tokens(sentence))
                if overlap:
                    scored.append((overlap, sentence.strip()))
        if not scored:
            return "I don't know based on the provided documents."
        scored.sort(key=lambda x: x[0], reverse=True)
        best, seen = [], set()
        for _, sentence in scored:
            if sentence not in seen:
                best.append(sentence)
                seen.add(sentence)
            if len(best) == 3:
                break
        return " ".join(best)


class AnthropicLLM:
    name = "anthropic"

    def __init__(self) -> None:
        import anthropic  # lazy import

        self.client = anthropic.Anthropic()
        self.model = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5")

    def generate(self, question: str, contexts: list[dict]) -> str:
        response = self.client.messages.create(
            model=self.model,
            max_tokens=500,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": build_prompt(question, contexts)}],
        )
        return "".join(
            block.text for block in response.content if getattr(block, "text", None)
        )


def get_llm():
    if os.getenv("ANTHROPIC_API_KEY"):
        try:
            return AnthropicLLM()
        except ImportError:
            pass
    return ExtractiveLLM()
