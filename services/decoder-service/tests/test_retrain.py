import numpy as np
from decoder_service.retrain import run_retrain

_X = np.zeros((10, 40))
_Y = np.zeros(10)


def _fake_generate_dataset(trials_per_class):
    assert trials_per_class == 4
    return _X, _Y, {"class_names": ["REST", "POWER_GRIP"]}


def _fake_train_lda(X, y):
    assert X is _X
    assert y is _Y
    return "fitted-pipeline", {"accuracy": 0.91, "report": {"accuracy": 0.91}}


def _fake_save_artifacts(pipeline, meta, metrics, model_family):
    assert pipeline == "fitted-pipeline"
    assert model_family == "lda"
    return "lda-20260101000000"


def test_run_retrain_wires_the_pipeline_together():
    pipeline, metadata, model_version = run_retrain(
        model_family="lda",
        trials_per_class=4,
        generate_dataset=_fake_generate_dataset,
        train_lda=_fake_train_lda,
        save_artifacts=_fake_save_artifacts,
    )

    assert pipeline == "fitted-pipeline"
    assert model_version == "lda-20260101000000"
    assert metadata["model_version"] == "lda-20260101000000"
    assert metadata["model_family"] == "lda"
    assert metadata["metrics"]["accuracy"] == 0.91


def test_run_retrain_propagates_training_failures():
    def _boom(X, y):
        raise RuntimeError("fit failed")

    try:
        run_retrain(
            model_family="lda",
            trials_per_class=4,
            generate_dataset=_fake_generate_dataset,
            train_lda=_boom,
            save_artifacts=_fake_save_artifacts,
        )
    except RuntimeError as exc:
        assert str(exc) == "fit failed"
    else:
        raise AssertionError("expected RuntimeError to propagate")
