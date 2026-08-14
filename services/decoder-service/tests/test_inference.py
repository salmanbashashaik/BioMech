import numpy as np
import pytest
from decoder_service.inference import NUM_GRASP_CLASSES, predict_with_scores


class _FakePipeline:
    """Stands in for a fitted sklearn Pipeline with just enough surface for predict_with_scores."""

    classes_ = np.array([1, 2, 6])  # REST, POWER_GRIP, OPEN

    def predict_proba(self, x):
        return np.array([[0.1, 0.7, 0.2]])


def test_predict_with_scores_maps_onto_full_grasp_class_vector():
    pred, scores = predict_with_scores(_FakePipeline(), np.zeros(40))

    assert pred == 2  # highest proba (0.7) -> POWER_GRIP
    assert scores.shape == (NUM_GRASP_CLASSES,)
    assert scores[0] == 0.0  # UNSPECIFIED always zero
    # scores is float32 (matches intent.proto's `repeated float`), so a
    # python float64 literal like 0.1 loses precision on assignment --
    # compare with tolerance rather than exact equality.
    assert scores[1] == pytest.approx(0.1)
    assert scores[2] == pytest.approx(0.7)
    assert scores[6] == pytest.approx(0.2)
    # untouched classes (3,4,5) stay zero
    assert scores[3] == scores[4] == scores[5] == 0.0
