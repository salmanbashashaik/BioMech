import numpy as np
from feature_service.window_buffer import SlidingWindowBuffer


def test_emits_at_correct_hop_boundaries_regardless_of_push_chunking():
    """Channel value == sample index, so each emitted window's MAV must equal
    the mean of the known consecutive integer range it covers -- this checks
    both *when* windows fire and *which* samples they contain, independent
    of how the caller chunks pushes (mirrors signal-twin's 20ms batches vs.
    a 50ms hop not dividing evenly)."""
    window_samples, hop_samples = 5, 2
    buf = SlidingWindowBuffer(
        num_channels=1, window_samples=window_samples, hop_samples=hop_samples
    )

    total = 20
    full_sequence = np.arange(total, dtype=float)
    chunk_sizes = [3, 4, 2, 5, 6]  # sums to 20, deliberately not multiples of hop_samples
    assert sum(chunk_sizes) == total

    all_emitted = []
    offset = 0
    for size in chunk_sizes:
        chunk = full_sequence[offset : offset + size].reshape(-1, 1)
        all_emitted.extend(buf.push(chunk))
        offset += size

    # Expected emission counts: first at window_samples, then every hop_samples.
    expected_counts = list(range(window_samples, total + 1, hop_samples))
    assert len(all_emitted) == len(expected_counts)

    for feats, count in zip(all_emitted, expected_counts, strict=True):
        window_vals = full_sequence[count - window_samples : count]
        expected_mav = np.mean(np.abs(window_vals))
        assert feats[0, 0] == expected_mav  # column 0 == MAV


def test_window_id_increments_monotonically():
    buf = SlidingWindowBuffer(num_channels=2, window_samples=4, hop_samples=1)
    samples = np.random.default_rng(0).standard_normal((10, 2))
    buf.push(samples)
    assert buf.window_id == 10 - 4 + 1  # first fill + one per subsequent sample


def test_no_emission_before_buffer_fills():
    buf = SlidingWindowBuffer(num_channels=1, window_samples=10, hop_samples=1)
    emitted = buf.push(np.zeros((5, 1)))
    assert emitted == []
