import json

import pytest
from langchain_core.messages import AIMessage
from pydantic import BaseModel

from app.llm import _extract_json, structured


def test_extract_json_plain_object():
    raw = '{"kind": "incident", "focus": "payments"}'
    assert json.loads(_extract_json(raw)) == {"kind": "incident", "focus": "payments"}


def test_extract_json_in_markdown_fence():
    raw = '```json\n{"kind": "incident", "focus": "payments"}\n```'
    assert json.loads(_extract_json(raw)) == {"kind": "incident", "focus": "payments"}


def test_extract_json_with_leading_prose():
    raw = 'Sure, here is the structured output:\n{"kind": "incident", "nested": {"count": 2}}'
    assert json.loads(_extract_json(raw)) == {
        "kind": "incident",
        "nested": {"count": 2},
    }


def test_extract_json_with_trailing_prose_containing_brace():
    raw = '{"kind": "incident", "focus": "payments"}\nNote: see {section 2} for details.'
    assert json.loads(_extract_json(raw)) == {"kind": "incident", "focus": "payments"}


def test_extract_json_with_no_json_raises_clear_error():
    with pytest.raises(ValueError, match="no valid JSON object"):
        _extract_json("There is no structured output here at all.")


async def test_structured_retries_when_first_reply_has_no_json():
    class Sample(BaseModel):
        kind: str

    class FakeLLM:
        def __init__(self):
            self.replies = [
                AIMessage(content="sorry, no json here"),
                AIMessage(content='```json\n{"kind": "ok"}\n``` trailing }'),
            ]

        async def ainvoke(self, messages):
            return self.replies.pop(0)

    result = await structured(FakeLLM(), Sample, "sys", "user", retries=1)
    assert result.kind == "ok"
