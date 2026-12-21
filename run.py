"""Run one lesson example with a real model.

    python run.py 01                         # Amazon Bedrock (default)
    MODEL_PROVIDER=ollama python run.py 01   # free local model via Ollama
    MODEL_PROVIDER=anthropic MODEL_ID=<model id> python run.py 05

To run every example offline with a scripted fake model: make test
"""
import importlib.util
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))


def find_example(number):
    for path in sorted(ROOT.glob("module-*/" + number + "-*/example.py")):
        return path
    raise SystemExit("No lesson " + number + ". Use 01 to 13.")


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    number = sys.argv[1].zfill(2)
    path = find_example(number)
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location("lesson_example", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    from guide_kit.models import model_from_env
    module.main(model_from_env())


if __name__ == "__main__":
    main()
