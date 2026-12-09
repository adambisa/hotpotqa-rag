import llm
from pydantic import BaseModel


BRIDGE_PROMPT = """Question: {question}

Passages:
{passages}

These passages are only the first step. Name the entity mentioned in them (or in the question) that we must look up next to answer the question.
Reply as JSON: {{"bridge": "<entity name>"}}
"""
class Bridge(BaseModel): 
    bridge: str | None




def extract_bridge(question: str, passages: list[str], cur) -> str | None:
    filled = BRIDGE_PROMPT.format(question=question, passages="\n\n".join(passages))
    reply = llm.call_llm(filled, schema=Bridge.model_json_schema(), cur=cur)
    return Bridge.model_validate_json(reply).bridge

