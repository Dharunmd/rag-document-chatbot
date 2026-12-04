import pytest

from scripts.evaluate_retrieval import evaluate


def test_metrics_distinguish_first_hit_and_complete_evidence():
    one, all_at_three, mrr = evaluate([
        ({"a", "b"}, ["a", "x", "b"]),
        ({"c"}, ["x", "c"]),
        ({"d", "e"}, ["d", "x", "y", "e"]),
        ({"z"}, []),
    ])
    assert one == 0.5
    assert all_at_three == 0.5
    assert mrr == pytest.approx(0.625)
