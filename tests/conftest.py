import importlib.util
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def load_lesson(number):
    """Import module-*/NN-*/example.py by path (folder names have dashes)."""
    paths = sorted(ROOT.glob("module-*/" + number + "-*/example.py"))
    assert len(paths) == 1, paths
    path = paths[0]
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location("lesson" + number, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # pydantic generics (Case[str, str]) look the module up here
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def lesson():
    return load_lesson
