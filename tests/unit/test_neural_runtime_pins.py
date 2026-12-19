import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class NeuralRuntimePins(unittest.TestCase):
    def test_requirements_match_serving_runtime(self):
        lines = (ROOT / "apps/api/requirements-neural.txt").read_text(encoding="utf-8").splitlines()
        requirements = {line.split("#", 1)[0].strip() for line in lines}
        for expected in ("torch==2.15.0", "neuralforecast==3.4.0", "pytorch-lightning==2.6.6"):
            with self.subTest(requirement=expected):
                self.assertIn(expected, requirements)

    def test_docker_installs_exact_cpu_wheel(self):
        lines = (ROOT / "apps/api/Dockerfile").read_text(encoding="utf-8").splitlines()
        installs = [line for line in lines if "pip install" in line and "--index-url https://download.pytorch.org/whl/cpu" in line]
        self.assertEqual(len(installs), 1)
        self.assertIn("'torch==2.15.0+cpu'", installs[0])


if __name__ == "__main__":
    unittest.main()
