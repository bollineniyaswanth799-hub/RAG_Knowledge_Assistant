from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from time import sleep

import embeddings.provider as provider


def test_embedding_model_initialization_is_single_flight(monkeypatch):
    created = []
    created_lock = Lock()

    def create_model(**_kwargs):
        sleep(0.03)
        model = object()
        with created_lock:
            created.append(model)
        return model

    provider._create_embedding_model.cache_clear()
    monkeypatch.setattr(provider, "HuggingFaceEmbeddings", create_model)
    try:
        with ThreadPoolExecutor(max_workers=8) as executor:
            models = list(executor.map(
                lambda _: provider.get_embedding_model("test-model"),
                range(8),
            ))
    finally:
        provider._create_embedding_model.cache_clear()

    assert len(created) == 1
    assert all(model is created[0] for model in models)
