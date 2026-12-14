from __future__ import annotations

from langchain_core.language_models import BaseChatModel
from langchain_core.runnables import Runnable

from app.rag.generation.llm import get_chat_model
from app.rag.generation.output_parser import get_output_parser
from app.rag.generation.prompt import create_prompt_template


def build_rag_chain(
    *,
    llm: BaseChatModel | None = None,
) -> Runnable:
    model = llm if llm is not None else get_chat_model()
    output_parser = get_output_parser()
    prompt = create_prompt_template()

    return prompt | model | output_parser
