from decoder_service.smoothing import MajorityVoteSmoother


def test_single_update_returns_full_confidence():
    smoother = MajorityVoteSmoother(window=5)
    cls, frac = smoother.update(3)
    assert cls == 3
    assert frac == 1.0


def test_majority_wins_over_recent_flip():
    smoother = MajorityVoteSmoother(window=5)
    for c in [2, 2, 2, 2]:
        smoother.update(c)
    cls, frac = smoother.update(6)  # one spurious flip
    assert cls == 2
    assert frac == 0.8


def test_window_slides_and_old_votes_expire():
    smoother = MajorityVoteSmoother(window=3)
    smoother.update(1)
    smoother.update(1)
    smoother.update(1)
    cls, frac = smoother.update(9)
    smoother.update(9)
    cls, frac = smoother.update(9)
    assert cls == 9
    assert frac == 1.0  # the three 1's have rolled out of the window


def test_tie_breaks_deterministically_by_most_common_order():
    smoother = MajorityVoteSmoother(window=2)
    smoother.update(1)
    cls, frac = smoother.update(2)
    # Counter.most_common on a tie returns insertion order -> first-seen (1).
    assert cls == 1
    assert frac == 0.5
