from pathlib import Path
import pytest


def pytest_collection_modifyitems(items):
    for item in items:
        for layer in ("unit", "integration", "reliability"):
            if layer in Path(item.path).parts:
                item.add_marker(getattr(pytest.mark, layer))
