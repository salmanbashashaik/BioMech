"""Maps a trained sklearn pipeline's predictions onto the full 10-slot
GraspClass score vector (index 0 = UNSPECIFIED, always 0) that
proto/intent.proto's Intent.class_scores documents."""

from __future__ import annotations

import numpy as np

NUM_GRASP_CLASSES = 10  # len(GraspClass) including UNSPECIFIED


def predict_with_scores(pipeline, feats_flat: np.ndarray) -> tuple[int, np.ndarray]:
    """`feats_flat` is a single flattened feature vector, shape (num_channels*feats_per_channel,).

    Returns (predicted_class, class_scores) where class_scores has shape
    (NUM_GRASP_CLASSES,), indexed by GraspClass enum value.
    """
    x = feats_flat.reshape(1, -1)
    proba = pipeline.predict_proba(x)[0]
    classes = pipeline.classes_

    scores = np.zeros(NUM_GRASP_CLASSES, dtype=np.float32)
    for cls, p in zip(classes, proba, strict=True):
        scores[int(cls)] = p

    predicted_class = int(classes[int(np.argmax(proba))])
    return predicted_class, scores
