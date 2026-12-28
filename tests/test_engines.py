"""各语言特有的行为。"""

import pytest

from sentence.engines import en, ja


def summary(tokens):
    return [(token["text"], token["lemma"], token["pos"]) for token in tokens]


# 日语


def test_ja_token_shape(tokenize):
    [tokens] = tokenize("ja", "東京都に行きます。")
    assert tokens[0] == {
        "text": "東京都",
        "start": 0,
        "end": 3,
        "lemma": "東京都",
        "pos": "PROPN",
        "rawPos": ["名詞", "固有名詞", "地名", "一般", "*", "*"],
        "extra": {"reading": "トウキョウト", "normalizedForm": "東京都", "oov": False},
    }
    assert summary(tokens)[1:] == [
        ("に", "に", "ADP"),
        ("行き", "行く", "VERB"),
        ("ます", "ます", "AUX"),
        ("。", "。", "PUNCT"),
    ]


def test_ja_split_mode(tokenize):
    [short] = tokenize("ja", "選挙管理委員会", mode="A")
    [long] = tokenize("ja", "選挙管理委員会")
    assert [token["text"] for token in short] == ["選挙", "管理", "委員", "会"]
    assert [token["text"] for token in long] == ["選挙管理委員会"]


def test_ja_unknown_pos_falls_back_to_x():
    assert ja.to_upos(["未知", "*"]) == "X"


# 英语


def test_en_token_shape(tokenize):
    [tokens] = tokenize("en", "I went to New York.")
    assert tokens[1] == {
        "text": "went",
        "start": 2,
        "end": 6,
        "lemma": "go",
        "pos": "VERB",
        "rawPos": ["VBD"],
    }


def test_en_contractions_are_split(tokenize):
    [tokens] = tokenize("en", "She doesn't know.")
    assert summary(tokens)[1:3] == [("does", "do", "AUX"), ("n't", "not", "PART")]


def test_en_main_verbs_are_not_tagged_as_auxiliaries(tokenize):
    """依赖 parser：去掉它，这里的 have 和 do 会被标成 AUX。"""
    have, do, seen = tokenize("en", "I have a dog.", "I do my homework.", "I have seen it.")
    assert [have[1]["pos"], do[1]["pos"], seen[1]["pos"]] == ["VERB", "VERB", "AUX"]


def test_en_vocabulary_does_not_grow(client, tokenize):
    tokenize("en", "warm up")
    strings = client.app.state.engines["en"]._nlp.vocab.strings
    before = len(strings)
    tokenize("en", *(f"zzq{i}x" for i in range(200)))
    assert len(strings) == before


def test_en_unknown_pos_falls_back_to_x():
    assert en.to_upos("") == "X"


# 中文


def test_zh_words_and_pos(tokenize):
    [tokens] = tokenize("zh", "我来到北京清华大学。")
    assert summary(tokens) == [
        ("我", "我", "PRON"),
        ("来到", "来到", "VERB"),
        ("北京", "北京", "PROPN"),
        ("清华大学", "清华大学", "PROPN"),
        ("。", "。", "PUNCT"),
    ]
    assert tokens[2]["rawPos"] == ["ns"]


def test_zh_punctuation_and_symbols_are_distinguished(tokenize):
    [tokens] = tokenize("zh", "，😀+")
    assert [token["pos"] for token in tokens] == ["PUNCT", "SYM", "SYM"]


# 韩语


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # 助词分开，动词和词尾合并
        (
            "저는 학교에 갑니다.",
            [
                ("저", "저", "PRON"),
                ("는", "는", "ADP"),
                ("학교", "학교", "NOUN"),
                ("에", "에", "ADP"),
                ("갑니다", "가다", "VERB"),
                (".", ".", "PUNCT"),
            ],
        ),
        # 名词 + 하다
        ("이해하지", [("이해하지", "이해하다", "VERB")]),
        ("깨끗한 물", [("깨끗한", "깨끗하다", "ADJ"), ("물", "물", "NOUN")]),
        # 不规则活用
        ("아름다운 집", [("아름다운", "아름답다", "ADJ"), ("집", "집", "NOUN")]),
        # 이다，包括元音后省略的情况
        ("학생입니다", [("학생", "학생", "NOUN"), ("입니다", "이다", "AUX")]),
        ("친구예요", [("친구", "친구", "NOUN"), ("예요", "이다", "AUX")]),
        # 助词与代词融合成一个字，无法分开
        ("난 가", [("난", "나", "PRON"), ("가", "가다", "VERB")]),
        # 前缀和后缀
        ("학생들은", [("학생들", "학생", "NOUN"), ("은", "은", "ADP")]),
        ("비공식", [("비공식", "비공식", "NOUN")]),
        # 补助动词单独成词
        ("먹어봤어요", [("먹어", "먹다", "VERB"), ("봤어요", "보다", "AUX")]),
    ],
)
def test_ko_morphemes_are_merged(tokenize, text, expected):
    [tokens] = tokenize("ko", text)
    assert summary(tokens) == expected


def test_ko_keeps_morphemes(tokenize):
    [tokens] = tokenize("ko", "학교에 갑니다")
    assert tokens[-1]["rawPos"] == ["VV", "EF"]
    assert tokens[-1]["extra"] == {
        "morphemes": [{"form": "가", "tag": "VV"}, {"form": "ᆸ니다", "tag": "EF"}]
    }
