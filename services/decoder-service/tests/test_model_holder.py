from decoder_service.model_holder import ModelHolder


def test_current_reflects_initial_state():
    holder = ModelHolder(pipeline="p1", metadata={"a": 1}, model_version="lda-1")

    pipeline, metadata, model_version = holder.current

    assert pipeline == "p1"
    assert metadata == {"a": 1}
    assert model_version == "lda-1"


def test_swap_replaces_all_three_atomically():
    holder = ModelHolder(pipeline="p1", metadata={"a": 1}, model_version="lda-1")

    holder.swap(pipeline="p2", metadata={"a": 2}, model_version="lda-2")

    pipeline, metadata, model_version = holder.current
    assert pipeline == "p2"
    assert metadata == {"a": 2}
    assert model_version == "lda-2"
