from typing import Dict, Any


def make_cache_key(
    key: str,
    params: Dict[str, Any],
) -> str:
    """Создание ключа для CacheStorage по префиксу
    с добавленными к нему параметрами"""
    params_to_key = []
    for param in params:
        params_to_key.append(f"{param}={params[param]}")

    return key + "?" + "&".join(params_to_key)
