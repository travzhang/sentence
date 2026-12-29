"""英语：spaCy。"""

from threading import Lock
from typing import get_args

import spacy
from spacy.tokens import Doc

from sentence.pos import to_pos
from sentence.schemas import Token, TokenizeOptions, UPos
from sentence.text import utf16_offsets

_UPOS = frozenset(get_args(UPos))


def to_upos(pos: str) -> UPos:
    """spaCy 的 pos_ 已经是 UD 词性；接口之外的值（例如空字符串）返回 X。"""
    return pos if pos in _UPOS else "X"


class Engine:
    name = "spacy"
    version = spacy.__version__

    def __init__(self) -> None:
        # 接口用不到实体识别，去掉后更快。
        # parser 不能去掉：have / do 等词标成 VERB 还是 AUX 取决于句法分析的结果
        self._nlp = spacy.load("en_core_web_sm", exclude=["ner"])
        # memory_zone 不能嵌套或并发进入，所以一次只处理一个请求
        self._lock = Lock()

    def tokenize(self, texts: list[str], options: TokenizeOptions) -> list[list[Token]]:
        # memory_zone 结束时释放本次请求产生的词汇，否则常驻进程的内存会随新词不断增长。
        # Doc 离开 memory_zone 后失效，所以必须在里面转换成 Token
        with self._lock, self._nlp.memory_zone():
            return [_to_tokens(doc) for doc in self._nlp.pipe(texts)]


def _to_tokens(doc: Doc) -> list[Token]:
    offsets = utf16_offsets(doc.text)
    return [
        Token(
            text=token.text,
            start=offsets[token.idx],
            end=offsets[token.idx + len(token.text)],
            lemma=token.lemma_,
            pos=to_pos(to_upos(token.pos_)),
            raw_pos=[token.tag_],
        )
        for token in doc
        if not token.is_space
    ]
