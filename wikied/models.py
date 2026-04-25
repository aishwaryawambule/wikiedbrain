from __future__ import annotations

from .ollama import OllamaError, list_models


def models_command(*, ollama_url: str) -> int:
    try:
        models = list_models(base_url=ollama_url)
    except OllamaError as e:
        print(str(e))
        return 3

    if not models:
        print("No models found in Ollama.")
        return 0

    for m in models:
        print(m)
    return 0

