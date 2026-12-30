"""英语 IPA、汉语拼音、韩语标准发音。"""

from __future__ import annotations

import shutil
import subprocess
from functools import cache
from importlib.resources import files
from threading import Lock

from pypinyin import Style, pinyin
from pypinyin_dict.phrase_pinyin_data import large_pinyin

_ESPEAK = "espeak-ng"
_VOICES = {"us": "en-us", "gb": "en", "rp": "en-gb-x-rp"}
_espeak_lock = Lock()


def require_espeak() -> None:
    if shutil.which(_ESPEAK) is None:
        raise RuntimeError("英语引擎需要 espeak-ng，请先安装后再启动")
    # 启动时确认三种英语声音都可用
    for voice in _VOICES.values():
        if not _espeak_ipa("hello", voice):
            raise RuntimeError(f"espeak-ng 无法使用英语声音 {voice}")


def load_ipa_dicts() -> tuple[dict[str, str], dict[str, str]]:
    return _load_ipa("en_US.txt"), _load_ipa("en_UK.txt")


def load_pinyin() -> None:
    large_pinyin.load()


def english_ipa(
    text: str,
    lemma: str,
    us_dict: dict[str, str],
    rp_dict: dict[str, str],
) -> dict[str, str] | None:
    if not any(char.isalpha() for char in text):
        return None
    spoken = _spoken_form(text, lemma)
    ipa = {
        "us": _lookup(us_dict, text, lemma) or _espeak_ipa(spoken, _VOICES["us"]),
        "gb": _espeak_ipa(spoken, _VOICES["gb"]),
        "rp": _lookup(rp_dict, text, lemma) or _espeak_ipa(spoken, _VOICES["rp"]),
    }
    return {key: value for key, value in ipa.items() if value} or None


def chinese_pinyin(word: str) -> str | None:
    if not any("\u4e00" <= char <= "\u9fff" for char in word):
        return None
    syllables = pinyin(word, style=Style.TONE, heteronym=False, errors="default")
    reading = " ".join(item[0] for item in syllables if item)
    return reading or None


def korean_pronunciation(text: str) -> str:
    return _korean_text(text)


def korean_romanization(text: str) -> str:
    # 로마자 표기按标准发音，但不写出自动紧音化：학교 → hakgyo
    return _romanize(_korean_text(text, apply_tensing=False))


def _load_ipa(name: str) -> dict[str, str]:
    table: dict[str, str] = {}
    data = files("sentence").joinpath("data/ipa", name).read_text(encoding="utf-8")
    for line in data.splitlines():
        if "\t" not in line:
            continue
        word, raw = line.split("\t", 1)
        ipa = _first_ipa(raw)
        if ipa:
            table[word.lower()] = ipa
    return table


def _first_ipa(raw: str) -> str:
    first = raw.split(",")[0].strip().strip("/")
    return first.strip()


def _lookup(table: dict[str, str], text: str, lemma: str) -> str | None:
    return table.get(text.lower()) or table.get(lemma.lower())


def _spoken_form(text: str, lemma: str) -> str:
    # n't、'll 这类缩写碎片按原形朗读
    if text[:1] in {"'", "’"} or text.lower() == "n't":
        return lemma
    return text


def _espeak_ipa(text: str, voice: str) -> str:
    with _espeak_lock:
        result = subprocess.run(
            [_ESPEAK, "-q", "--ipa", "-v", voice, "--", text],
            check=False,
            capture_output=True,
            text=True,
        )
    if result.returncode != 0:
        return ""
    return " ".join(result.stdout.split())


# 韩语标准发音：按音节处理连音、送气、腭化、收音简化、鼻音化和紧音化。
_CHO = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"
_JUNG = "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ"
_JONG = ("", "ㄱ", "ㄲ", "ㄳ", "ㄴ", "ㄵ", "ㄶ", "ㄷ", "ㄹ", "ㄺ", "ㄻ", "ㄼ", "ㄽ", "ㄾ", "ㄿ", "ㅀ", "ㅁ", "ㅂ", "ㅄ", "ㅅ", "ㅆ", "ㅇ", "ㅈ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ")
_COMPLEX = {
    "ㄳ": ("ㄱ", "ㅅ"),
    "ㄵ": ("ㄴ", "ㅈ"),
    "ㄶ": ("ㄴ", "ㅎ"),
    "ㄺ": ("ㄹ", "ㄱ"),
    "ㄻ": ("ㄹ", "ㅁ"),
    "ㄼ": ("ㄹ", "ㅂ"),
    "ㄽ": ("ㄹ", "ㅅ"),
    "ㄾ": ("ㄹ", "ㅌ"),
    "ㄿ": ("ㄹ", "ㅍ"),
    "ㅀ": ("ㄹ", "ㅎ"),
    "ㅄ": ("ㅂ", "ㅅ"),
}
_H_REMAINDER = {"ㅎ": "", "ㄶ": "ㄴ", "ㅀ": "ㄹ"}
_ASPIRATE = {"ㄱ": "ㅋ", "ㄷ": "ㅌ", "ㅂ": "ㅍ", "ㅈ": "ㅊ"}
_PALATAL = {"ㄷ": "ㅈ", "ㅌ": "ㅊ"}
_TENSE = {"ㄱ": "ㄲ", "ㄷ": "ㄸ", "ㅂ": "ㅃ", "ㅅ": "ㅆ", "ㅈ": "ㅉ"}
_SIMPLIFY = {
    "ㄳ": "ㄱ",
    "ㄵ": "ㄴ",
    "ㄶ": "ㄴ",
    "ㄺ": "ㄱ",
    "ㄻ": "ㅁ",
    "ㄼ": "ㄹ",
    "ㄽ": "ㄹ",
    "ㄾ": "ㄹ",
    "ㄿ": "ㅂ",
    "ㅀ": "ㄹ",
    "ㅄ": "ㅂ",
}
_REPRESENT = {
    "ㄲ": "ㄱ",
    "ㅋ": "ㄱ",
    "ㄳ": "ㄱ",
    "ㄺ": "ㄱ",
    "ㅅ": "ㄷ",
    "ㅆ": "ㄷ",
    "ㅈ": "ㄷ",
    "ㅊ": "ㄷ",
    "ㅌ": "ㄷ",
    "ㅎ": "ㄷ",
    "ㄵ": "ㄴ",
    "ㄶ": "ㄴ",
    "ㄼ": "ㄹ",
    "ㄽ": "ㄹ",
    "ㄾ": "ㄹ",
    "ㅀ": "ㄹ",
    "ㅄ": "ㅂ",
    "ㄿ": "ㅂ",
    "ㅍ": "ㅂ",
}


class _Syllable:
    __slots__ = ("cho", "jung", "jong", "tense_next")

    def __init__(self, cho: str, jung: str, jong: str) -> None:
        self.cho = cho
        self.jung = jung
        self.jong = jong
        self.tense_next = False


def _korean_text(text: str, apply_tensing: bool = True) -> str:
    result: list[str] = []
    segment: list[str] = []

    def flush() -> None:
        if segment:
            result.append(_korean_segment("".join(segment), apply_tensing))
            segment.clear()

    for char in text:
        if _is_hangul(char):
            segment.append(char)
        else:
            flush()
            result.append(char)
    flush()
    return "".join(result)


def _korean_segment(segment: str, apply_tensing: bool = True) -> str:
    syllables = [_decompose(char) for char in segment]
    _h_rules(syllables)
    _palatalize(syllables)
    _liaison(syllables)
    _finals(syllables)
    _assimilate(syllables)
    if apply_tensing:
        _tense(syllables)
    return "".join(_compose(item) for item in syllables)


_RR_INITIAL = {
    "ㄱ": "g",
    "ㄲ": "kk",
    "ㄴ": "n",
    "ㄷ": "d",
    "ㄸ": "tt",
    "ㄹ": "r",
    "ㅁ": "m",
    "ㅂ": "b",
    "ㅃ": "pp",
    "ㅅ": "s",
    "ㅆ": "ss",
    "ㅇ": "",
    "ㅈ": "j",
    "ㅉ": "jj",
    "ㅊ": "ch",
    "ㅋ": "k",
    "ㅌ": "t",
    "ㅍ": "p",
    "ㅎ": "h",
}
_RR_VOWEL = {
    "ㅏ": "a",
    "ㅐ": "ae",
    "ㅑ": "ya",
    "ㅒ": "yae",
    "ㅓ": "eo",
    "ㅔ": "e",
    "ㅕ": "yeo",
    "ㅖ": "ye",
    "ㅗ": "o",
    "ㅘ": "wa",
    "ㅙ": "wae",
    "ㅚ": "oe",
    "ㅛ": "yo",
    "ㅜ": "u",
    "ㅝ": "wo",
    "ㅞ": "we",
    "ㅟ": "wi",
    "ㅠ": "yu",
    "ㅡ": "eu",
    "ㅢ": "ui",
    "ㅣ": "i",
}
_RR_FINAL = {
    "": "",
    "ㄱ": "k",
    "ㄲ": "k",
    "ㄳ": "k",
    "ㄴ": "n",
    "ㄵ": "n",
    "ㄶ": "n",
    "ㄷ": "t",
    "ㄹ": "l",
    "ㄺ": "k",
    "ㄻ": "m",
    "ㄼ": "l",
    "ㄽ": "l",
    "ㄾ": "l",
    "ㄿ": "p",
    "ㅀ": "l",
    "ㅁ": "m",
    "ㅂ": "p",
    "ㅄ": "p",
    "ㅅ": "t",
    "ㅆ": "t",
    "ㅇ": "ng",
    "ㅈ": "t",
    "ㅊ": "t",
    "ㅋ": "k",
    "ㅌ": "t",
    "ㅍ": "p",
    "ㅎ": "t",
}


def _romanize(text: str) -> str:
    syllables = [_decompose(char) if _is_hangul(char) else char for char in text]
    parts: list[str] = []
    for index, item in enumerate(syllables):
        if isinstance(item, str):
            parts.append(item)
            continue
        following = syllables[index + 1] if index + 1 < len(syllables) else None
        previous = syllables[index - 1] if index else None
        initial = _RR_INITIAL[item.cho]
        vowel = _RR_VOWEL[item.jung]
        final = _RR_FINAL[item.jong]
        if item.jong == "ㄴ" and isinstance(following, _Syllable) and following.cho in {
            "ㄱ",
            "ㅋ",
        }:
            final = "ng"
        if item.jong == "ㄹ" and isinstance(following, _Syllable) and following.cho == "ㄹ":
            final = "l"
        # 한국 Hanguk、친구 chingu：ㄴ 写成 ng 后，后面的ㄱ/ㅋ不再重复写出
        if (
            isinstance(previous, _Syllable)
            and previous.jong == "ㄴ"
            and item.cho in {"ㄱ", "ㅋ"}
        ):
            initial = ""
        # 신라 Silla：ㄹㄹ 写成 ll
        if isinstance(previous, _Syllable) and previous.jong == "ㄹ" and item.cho == "ㄹ":
            initial = "l"
        parts.append(initial + vowel + final)
    return "".join(parts)


def _is_hangul(char: str) -> bool:
    return "가" <= char <= "힣"


def _decompose(char: str) -> _Syllable:
    code = ord(char) - 0xAC00
    return _Syllable(_CHO[code // 588], _JUNG[(code % 588) // 28], _JONG[code % 28])


def _compose(item: _Syllable) -> str:
    return chr(
        0xAC00
        + _CHO.index(item.cho) * 588
        + _JUNG.index(item.jung) * 28
        + _JONG.index(item.jong)
    )


def _represent(jong: str) -> str:
    return _REPRESENT.get(jong, jong)


def _h_rules(syllables: list[_Syllable]) -> None:
    for index in range(len(syllables) - 1):
        current = syllables[index]
        following = syllables[index + 1]
        if following.cho == "ㅇ" and current.jong in _H_REMAINDER:
            remainder = _H_REMAINDER[current.jong]
            current.jong = ""
            if remainder:
                following.cho = remainder
            continue
        if current.jong in _H_REMAINDER and following.cho in _ASPIRATE:
            current.jong = _H_REMAINDER[current.jong]
            following.cho = _ASPIRATE[following.cho]
            continue
        if following.cho != "ㅎ" or not current.jong:
            continue
        if current.jong in _COMPLEX:
            first, second = _COMPLEX[current.jong]
            if second in _ASPIRATE:
                current.jong = first
                following.cho = _ASPIRATE[second]
                if following.jung == "ㅣ" and following.cho == "ㅌ":
                    following.cho = "ㅊ"
                continue
        representative = _represent(current.jong)
        if representative in _ASPIRATE:
            current.jong = ""
            following.cho = _ASPIRATE[representative]
            if following.jung == "ㅣ" and following.cho == "ㅌ":
                following.cho = "ㅊ"


def _palatalize(syllables: list[_Syllable]) -> None:
    for index in range(len(syllables) - 1):
        current = syllables[index]
        following = syllables[index + 1]
        if current.jong in _PALATAL and following.cho == "ㅇ" and following.jung == "ㅣ":
            following.cho = _PALATAL[current.jong]
            current.jong = ""


def _liaison(syllables: list[_Syllable]) -> None:
    for index in range(len(syllables) - 1):
        current = syllables[index]
        following = syllables[index + 1]
        if not current.jong or current.jong == "ㅇ" or following.cho != "ㅇ":
            continue
        if current.jong in _COMPLEX:
            first, second = _COMPLEX[current.jong]
            current.jong = first
            following.cho = second
            if second == "ㅅ":
                current.tense_next = True
        else:
            following.cho = current.jong
            current.jong = ""


def _finals(syllables: list[_Syllable]) -> None:
    for index, current in enumerate(syllables):
        following = syllables[index + 1] if index + 1 < len(syllables) else None
        original = current.jong
        if not original:
            continue
        if following and following.cho in _TENSE:
            if original in _COMPLEX or _represent(original) in {"ㄱ", "ㄷ", "ㅂ"}:
                current.tense_next = True
        if following and original == "ㄺ" and following.cho == "ㄱ":
            current.jong = "ㄹ"
        elif original == "ㄼ" and current.cho == "ㅂ" and current.jung == "ㅏ":
            current.jong = "ㅂ"
        else:
            current.jong = _SIMPLIFY.get(original, original)
        current.jong = _represent(current.jong)


def _assimilate(syllables: list[_Syllable]) -> None:
    for index in range(len(syllables) - 1):
        current = syllables[index]
        following = syllables[index + 1]
        final = _represent(current.jong)
        if following.cho in {"ㄴ", "ㅁ"}:
            if final == "ㄱ":
                current.jong = "ㅇ"
            elif final == "ㄷ":
                current.jong = "ㄴ"
            elif final == "ㅂ":
                current.jong = "ㅁ"
            elif final == "ㄹ" and following.cho == "ㄴ":
                following.cho = "ㄹ"
            continue
        if following.cho == "ㄹ":
            if final == "ㄱ":
                current.jong = "ㅇ"
                following.cho = "ㄴ"
            elif final == "ㄷ":
                current.jong = "ㄴ"
                following.cho = "ㄴ"
            elif final == "ㅂ":
                current.jong = "ㅁ"
                following.cho = "ㄴ"
            elif final in {"ㅁ", "ㅇ"}:
                following.cho = "ㄴ"
            elif final in {"ㄴ", "ㄹ"}:
                current.jong = "ㄹ"
                following.cho = "ㄹ"


def _tense(syllables: list[_Syllable]) -> None:
    for index in range(len(syllables) - 1):
        current = syllables[index]
        following = syllables[index + 1]
        if current.tense_next and following.cho in _TENSE:
            following.cho = _TENSE[following.cho]


_espeak_ipa = cache(_espeak_ipa)
