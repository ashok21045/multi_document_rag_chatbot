"""
qa_utils.py — answer a question using retrieved chunks as context, via the
Anthropic API. Requires ANTHROPIC_API_KEY to be set as an environment
variable (or in Streamlit secrets — see app.py).
"""

import os
from anthropic import Anthropic

MODEL = "claude-sonnet-4-6"


def build_prompt(question: str, retrieved: list) -> str:
    context_blocks = []
    for i, item in enumerate(retrieved, start=1):
        content = item["row"]["content"]
        context_blocks.append(f"[Chunk {i}]\n{content}")

    context_text = "\n\n".join(context_blocks) if context_blocks else "(no relevant context found)"

    prompt = f"""You are a helpful assistant answering questions using ONLY the
context chunks provided below. If the answer is not contained in the context,
say clearly that you don't have enough information — do not make things up.

Context:
{context_text}

Question: {question}

Answer concisely and cite which chunk number(s) you used, like [Chunk 1]."""
    return prompt


def ask_question(question: str, retrieved: list, api_key: str | None = None) -> str:
    api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return (
            "⚠️ ANTHROPIC_API_KEY set gareko chaina. Terminal ma "
            "`export ANTHROPIC_API_KEY=your_key` garnus, ya .streamlit/secrets.toml "
            "ma [anthropic] api_key = \"...\" rakhnus, ani app restart garnus."
        )

    client = Anthropic(api_key=api_key)
    prompt = build_prompt(question, retrieved)

    response = client.messages.create(
        model=MODEL,
        max_tokens=1000,
        messages=[{"role": "user", "content": prompt}],
    )

    text_parts = [block.text for block in response.content if block.type == "text"]
    return "\n".join(text_parts) if text_parts else "(no response text)"
