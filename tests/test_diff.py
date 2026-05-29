from app.diff import character_diff, is_exact_match


def tags(spans):
    return [s.tag for s in spans]


def test_exact_match():
    spans = character_diff("abc", "abc")
    assert all(s.tag == "equal" for s in spans)
    assert is_exact_match("abc", "abc")


def test_insertion():
    spans = character_diff("ab", "axb")
    assert any(s.tag == "insert" for s in spans)
    assert not is_exact_match("ab", "axb")


def test_deletion():
    spans = character_diff("abc", "ac")
    assert any(s.tag == "delete" for s in spans)


def test_replacement():
    spans = character_diff("abc", "axc")
    assert any(s.tag in ("replace", "delete", "insert") for s in spans)


def test_japanese_exact():
    ref = "今日はいい天気です。"
    assert is_exact_match(ref, ref)


def test_japanese_diff():
    ref = "今日はいい天気です。"
    hyp = "今日はいい気です。"
    spans = character_diff(ref, hyp)
    assert not is_exact_match(ref, hyp)
    # "天" should show as deleted or replaced
    deleted = "".join(s.ref for s in spans if s.tag in ("delete", "replace"))
    assert "天" in deleted


def test_empty_strings():
    spans = character_diff("", "")
    assert spans == [] or all(s.tag == "equal" for s in spans)
