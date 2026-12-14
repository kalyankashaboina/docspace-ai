from __future__ import annotations

from langchain_core.output_parsers import StrOutputParser


def get_output_parser() -> StrOutputParser:
    """
    Return the parser used to convert LLM output into plain text.
    """
    return StrOutputParser()
