"""HTTP 接口的请求和响应模型，所有语言共用。"""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

Lang = Literal["ja", "en", "zh", "ko"]

# Universal Dependencies 通用词性，引擎内部使用
UPos = Literal[
    "ADJ", "ADP", "ADV", "AUX", "CCONJ", "DET", "INTJ", "NOUN", "NUM",
    "PART", "PRON", "PROPN", "PUNCT", "SCONJ", "SYM", "VERB", "X",
]  # fmt: skip

# 对外词性，由 UD 词性归并而来
Pos = Literal["noun", "verb", "adjective", "adverb", "particle", "auxiliary", "other"]


class CamelModel(BaseModel):
    """Python 侧用 snake_case，JSON 用 camelCase。"""

    model_config = ConfigDict(alias_generator=to_camel, validate_by_name=True)


class TokenizeOptions(BaseModel):
    """引擎专用参数，其他语言会忽略。"""

    mode: Literal["A", "B", "C"] = Field(
        default="C",
        description="仅日语：切分粒度，A 最短，B 居中，C 最长（保留固有名词）",
    )


class TokenizeRequest(BaseModel):
    lang: Lang
    texts: list[str]
    options: TokenizeOptions = Field(default_factory=TokenizeOptions)


class Token(CamelModel):
    text: str
    start: int = Field(description="UTF-16 偏移量，包含")
    end: int = Field(description="UTF-16 偏移量，不包含")
    lemma: str
    pos: Pos = Field(
        description="noun / verb / adjective / adverb / particle / auxiliary / other"
    )
    raw_pos: list[str] = Field(description="引擎的原始词性标签")
    extra: dict[str, Any] | None = Field(default=None, description="语言特有的字段")


class TokenizeResult(CamelModel):
    tokens: list[Token]


class TokenizeResponse(CamelModel):
    engine: str
    engine_version: str
    results: list[TokenizeResult] = Field(description="与请求里的 texts 一一对应")


class ErrorResponse(BaseModel):
    error: str
