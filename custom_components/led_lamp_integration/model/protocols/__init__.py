import importlib
import re
from typing import TYPE_CHECKING, Final

if TYPE_CHECKING:
    from .base import Protocol

# Реестр классов: имя протокола → путь к классу (строкой, без импорта модуля).
_REGISTRY: dict[str, str] = {
    "leddmx00": ".leddmx00.LedDmx00Protocol",
}

# Шаблоны имён BLE-устройств. Порядок важен: первый матч выигрывает.
_NAME_PATTERNS: Final[list[tuple[re.Pattern[str], str]]] = [
    (re.compile(r"^LEDDMX-00-", re.IGNORECASE), "leddmx00"),
]


def load_protocol(name: str) -> "Protocol":
    try:
        path = _REGISTRY[name]
    except KeyError:
        raise ValueError(f"Unknown protocol: {name!r}") from None
    module_path, _, class_name = path.rpartition(".")
    module = importlib.import_module(module_path, package=__name__)
    return getattr(module, class_name)()


def detect_protocol(name: str | None) -> str | None:
    """Определить имя протокола по имени BLE-устройства."""
    if not name:
        return None
    for pattern, protocol_name in _NAME_PATTERNS:
        if pattern.match(name):
            return protocol_name
    return None


def available_protocols() -> list[str]:
    """Список известных протоколов — для dropdown в ручном шаге."""
    return list(_REGISTRY)