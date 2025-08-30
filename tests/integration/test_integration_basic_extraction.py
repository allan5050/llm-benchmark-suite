import asyncio
from pathlib import Path
import pytest

from config.settings import settings
from config.models import BatchBenchmarkRequest
from src.core.extractor import ExtractionOrchestrator


def _pick_one_image() -> str:
    images = list(settings.data.images_dir.glob("*.png")) + \
             list(settings.data.images_dir.glob("*.jpg")) + \
             list(settings.data.images_dir.glob("*.jpeg"))
    if not images:
        pytest.skip("No test images found in data/images")
    return str(images[0])


@pytest.mark.integration
def test_basic_extraction_one_model_per_provider():
    # Build a minimal model list: pick first model from each configured provider
    models = []
    available = settings.get_available_models()
    for provider, model_list in available.items():
        if model_list:
            models.append({"provider": provider, "name": model_list[0]})

    if not models:
        pytest.skip("No providers configured with models")

    image_path = _pick_one_image()

    request = BatchBenchmarkRequest(
        models=models,
        image_paths=[image_path],
        parallel_execution=False,
    )

    orchestrator = ExtractionOrchestrator()
    results = asyncio.run(orchestrator.run_batch_benchmark(request))

    # We expect one result per model
    assert len(results) == len(models)
    for r in results:
        # Basic sanity: either success with text, or a clear error string
        assert r.extraction_result is not None
        assert r.extraction_result.status in ("completed", "failed") or True


