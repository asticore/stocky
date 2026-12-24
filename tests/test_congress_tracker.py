import pytest
from stocky.ingestion.congress_tracker import CongressTracker

def test_congress_tracker_trades():
    tracker = CongressTracker()
    trades = tracker.fetch_trades()
    assert len(trades) > 0
    first = trades[0]
    assert first.politician is not None
    assert first.ticker is not None
    assert first.estimated_amount > 0

def test_congress_tracker_committee_alignment():
    tracker = CongressTracker()
    # Armed services committee should align with defense
    is_aligned = tracker.check_committee_alignment(
        "House Committee on Armed Services", "Aerospace & Defense"
    )
    assert is_aligned is True

    # Energy committee should not align with unrelated apparel
    is_unaligned = tracker.check_committee_alignment(
        "House Committee on Energy and Commerce", "Apparel & Footwear"
    )
    assert is_unaligned is False
