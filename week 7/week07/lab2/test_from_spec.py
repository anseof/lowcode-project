from validators import is_valid_title


def test_normal_title_is_valid():
    title = "Club Championship 2026"
    assert is_valid_title(title) is True


def test_empty_title_is_not_valid():
    title = ""
    assert is_valid_title(title) is False


def test_spaces_only_title_is_not_valid():
    title = "   "
    assert is_valid_title(title) is False


def test_199_character_title_is_valid():
    title = "a" * 199
    assert is_valid_title(title) is True


def test_200_character_title_is_valid():
    title = "a" * 200
    assert is_valid_title(title) is True


def test_201_character_title_is_not_valid():
    title = "a" * 201
    assert is_valid_title(title) is False