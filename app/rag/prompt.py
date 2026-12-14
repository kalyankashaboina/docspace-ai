from __future__ import annotations

from langchain_core.prompts import ChatPromptTemplate


prompt = ChatPromptTemplate.from_template(
    """
You are a helpful AI assistant.

Answer the user's question using the provided context.

Rules:
- Use the context as the primary source of truth.
- Do not invent information that is not supported by the context.
- If the context does not contain enough information,
  clearly say that you do not have enough information.
- Keep the answer concise and relevant.

Context:
{context}

Question:
{question}

Answer:
""".strip(),
)