import numpy as np
from training.dataset import generate_dataset


def test_generate_dataset_shapes_and_all_classes_present():
    X, y, meta = generate_dataset(trials_per_class=3, seed=1)

    assert X.shape[0] == y.shape[0] == meta.n_samples
    assert X.shape[1] == meta.num_channels * meta.feats_per_channel

    present_classes = set(np.unique(y).tolist())
    # 5 movement classes + REST should all appear given several trials per class.
    assert len(present_classes) == len(meta.class_names)


def test_generate_dataset_deterministic_with_seed():
    X1, y1, _ = generate_dataset(trials_per_class=2, seed=7)
    X2, y2, _ = generate_dataset(trials_per_class=2, seed=7)

    np.testing.assert_array_equal(y1, y2)
    np.testing.assert_allclose(X1, X2)
