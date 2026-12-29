"""日语：Sudachi。"""

from collections.abc import Sequence
from importlib.metadata import version

from sudachipy import Dictionary, Tokenizer

from sentence.pos import to_pos
from sentence.schemas import Token, TokenizeOptions, UPos
from sentence.text import InvalidTextError, utf16_offsets

# Sudachi 对单条文本的上限（UTF-8 字节）
MAX_TEXT_BYTES = 49149

# Sudachi 词性前缀 → UD 词性，最长前缀优先。
# 只看单个词的词性，不看上下文：「食べている」的「いる」会标为 VERB，而 UD 语料里是 AUX。
_UPOS: dict[tuple[str, ...], UPos] = {
    ("名詞",): "NOUN",
    ("名詞", "固有名詞"): "PROPN",
    ("名詞", "数詞"): "NUM",
    ("名詞", "助動詞語幹"): "AUX",
    ("代名詞",): "PRON",
    ("動詞",): "VERB",
    ("形容詞",): "ADJ",
    ("形状詞",): "ADJ",
    ("形状詞", "助動詞語幹"): "AUX",
    ("連体詞",): "DET",
    ("副詞",): "ADV",
    ("接続詞",): "CCONJ",
    ("感動詞",): "INTJ",
    ("助動詞",): "AUX",
    ("助詞",): "ADP",
    ("助詞", "接続助詞"): "SCONJ",
    ("助詞", "準体助詞"): "SCONJ",
    ("助詞", "終助詞"): "PART",
    ("接頭辞",): "NOUN",
    ("接尾辞",): "NOUN",
    ("接尾辞", "動詞的"): "PART",
    ("接尾辞", "形容詞的"): "PART",
    ("記号",): "SYM",
    ("補助記号",): "PUNCT",
    ("補助記号", "一般"): "SYM",
    ("補助記号", "ＡＡ"): "SYM",
}


def to_upos(raw_pos: Sequence[str], surface: str = "") -> UPos:
    # 纯数字读者一眼能认，不必再标成数词；ひと、三 这类汉字数词仍标 NUM
    if surface.isdecimal():
        return "X"
    for length in range(len(raw_pos), 0, -1):
        if upos := _UPOS.get(tuple(raw_pos[:length])):
            return upos
    return "X"


class Engine:
    name = "sudachi"
    version = version("sudachipy")

    def __init__(self) -> None:
        # 词典可以跨线程共享
        self._dictionary = Dictionary(dict="core")

    def tokenize(self, texts: list[str], options: TokenizeOptions) -> list[list[Token]]:
        for index, text in enumerate(texts):
            if len(text.encode("utf-8")) > MAX_TEXT_BYTES:
                raise InvalidTextError(
                    f"texts[{index}] 过长，日语文本的 UTF-8 编码不能超过 {MAX_TEXT_BYTES} 字节"
                )
        # Tokenizer 不能跨线程并发使用；创建开销很小，所以每个请求新建一个
        tokenizer = self._dictionary.tokenizer(options.mode)
        return [_tokenize_text(tokenizer, text) for text in texts]


def _tokenize_text(tokenizer: Tokenizer, text: str) -> list[Token]:
    offsets = utf16_offsets(text)
    tokens = []
    for morpheme in tokenizer.tokenize(text):
        raw_pos = morpheme.part_of_speech()
        # 合字（㍿）展开后可能被切成多个词，后面几个在原文里没有对应的字，长度为 0
        if raw_pos[0] == "空白" or morpheme.begin() == morpheme.end():
            continue
        tokens.append(
            Token(
                text=morpheme.surface(),
                start=offsets[morpheme.begin()],
                end=offsets[morpheme.end()],
                lemma=morpheme.dictionary_form(),
                pos=to_pos(to_upos(raw_pos, morpheme.surface())),
                raw_pos=list(raw_pos),
                extra={
                    "reading": morpheme.reading_form(),
                    "normalizedForm": morpheme.normalized_form(),
                    "oov": morpheme.is_oov(),
                },
            )
        )
    return tokens
