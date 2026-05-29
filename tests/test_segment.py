from app.segment import WordToken, segment_sentences


def words(*pairs):
    return [WordToken(word=w, start=s, end=e) for w, s, e in pairs]


def test_single_sentence():
    w = words(("今日は", 0.0, 0.5), ("いい", 0.5, 0.8), ("天気です。", 0.8, 1.5))
    result = segment_sentences(w)
    assert len(result) == 1
    assert result[0].text == "今日はいい天気です。"
    assert result[0].start == 0.0
    assert result[0].end == 1.5


def test_multiple_sentences():
    w = words(
        ("これは", 0.0, 0.3),
        ("テストです。", 0.3, 1.0),
        ("次の", 1.1, 1.4),
        ("文章です。", 1.4, 2.0),
    )
    result = segment_sentences(w)
    assert len(result) == 2
    assert result[0].text == "これはテストです。"
    assert result[1].text == "次の文章です。"
    assert result[1].start == 1.1


def test_exclamation_and_question():
    w = words(
        ("本当！", 0.0, 0.5),
        ("そうですか？", 0.6, 1.2),
    )
    result = segment_sentences(w)
    assert len(result) == 2


def test_trailing_words_without_boundary():
    w = words(("未完成", 0.0, 0.5), ("文章", 0.5, 1.0))
    result = segment_sentences(w)
    assert len(result) == 1
    assert result[0].text == "未完成文章"


def test_empty():
    assert segment_sentences([]) == []
