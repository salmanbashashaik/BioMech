import numpy as np
import pytest
from feature_service.hudgins import extract_features, mav, rms, ssc, wl, zc


@pytest.fixture
def hand_window():
    # Single channel, values chosen so every feature can be verified by hand.
    return np.array([[1.0], [3.0], [-2.0], [4.0], [-1.0]])


def test_mav_matches_hand_calculation(hand_window):
    assert mav(hand_window)[0] == pytest.approx((1 + 3 + 2 + 4 + 1) / 5)


def test_rms_matches_hand_calculation(hand_window):
    expected = np.sqrt((1 + 9 + 4 + 16 + 1) / 5)
    assert rms(hand_window)[0] == pytest.approx(expected)


def test_wl_matches_hand_calculation(hand_window):
    # |3-1| + |-2-3| + |4-(-2)| + |-1-4| = 2 + 5 + 6 + 5
    assert wl(hand_window)[0] == pytest.approx(18.0)


def test_zc_counts_sign_changes_above_threshold(hand_window):
    # (1,3) no crossing; (3,-2),(-2,4),(4,-1) all cross with |diff|>=1
    assert zc(hand_window)[0] == 3


def test_zc_suppresses_subthreshold_noise():
    noise = np.array([[0.0], [0.05], [-0.05], [0.05]])
    assert zc(noise, threshold=1.0)[0] == 0


def test_ssc_counts_local_extrema_above_threshold(hand_window):
    # x=3: d1=2, d2=5, product=10; x=-2: d1=-5, d2=-6, product=30; x=4: d1=6, d2=5, product=30
    assert ssc(hand_window)[0] == 3


def test_ssc_suppresses_subthreshold_noise():
    noise = np.array([[0.0], [0.05], [-0.05], [0.05], [0.0]])
    assert ssc(noise, threshold=1.0)[0] == 0


def test_extract_features_shape_and_order(hand_window):
    multi = np.tile(hand_window, (1, 3))  # 3 identical channels
    feats = extract_features(multi)
    assert feats.shape == (3, 5)
    for row in feats:
        np.testing.assert_allclose(
            row,
            [
                mav(hand_window)[0],
                wl(hand_window)[0],
                zc(hand_window)[0],
                ssc(hand_window)[0],
                rms(hand_window)[0],
            ],
        )
