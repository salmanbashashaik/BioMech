from training.dataset import generate_dataset
from training.train import train_lda


def test_lda_achieves_high_accuracy_on_synthetic_data():
    """A low score here would most likely mean a labeling/windowing bug
    upstream, not a weak model -- the synthetic classes are, by
    construction, well separated in feature space."""
    X, y, _ = generate_dataset(trials_per_class=15, seed=42)
    _, metrics = train_lda(X, y, seed=0)

    assert metrics["accuracy"] > 0.85
    for cls, stats in metrics["report"].items():
        if isinstance(stats, dict) and "f1-score" in stats:
            assert stats["f1-score"] > 0.7, f"class {cls} f1={stats['f1-score']}"
