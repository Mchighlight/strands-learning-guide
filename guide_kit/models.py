"""Pick the model for `python run.py NN` from env vars (uses lesson 2's build_model)."""
import importlib.util
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
LESSON_2 = ROOT / "module-1-agent-fundamentals" / "02-model-providers" / "example.py"


def model_from_env():
    spec = importlib.util.spec_from_file_location("lesson02_example", LESSON_2)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.model_from_env()
