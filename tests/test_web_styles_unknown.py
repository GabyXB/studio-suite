from studio.web import styles


def test_a_short_of_an_unknown_type_is_left_out() -> None:
    rows = [
        {"id": "a", "direction": "shorts", "type": "not-there-yet"},
        {"id": "b", "direction": "shorts", "type": "looks"},
    ]
    assert list(styles.usable(rows)) == ["b"]
