# SPDX-License-Identifier: MIT
"""Run repository policy in the Python suite, with negative controls."""
import importlib.util
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def test_repository_policy():
    subprocess.run(["python3", str(ROOT / "tools/check_clean.py")], check=True)


def test_policy_rejects_invalid_tree(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    spec = importlib.util.spec_from_file_location("policy", ROOT / "tools/check_clean.py")
    policy = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(policy)
    (tmp_path / "missing.py").write_text("x = 1\n")
    (tmp_path / "data.bsp").write_bytes(b"x")
    (tmp_path / "large.bin").write_bytes(bytes(5_000_001))
    (tmp_path / "bad.py").write_text(
        "# SPDX-License-Identifier: MIT\n" + policy.forbidden_fragments()[0] + " = 1\n"
    )
    findings = policy.violations(tmp_path)
    assert any("missing leading" in s for s in findings)
    assert any("ephemeris data" in s for s in findings)
    assert any("exceeds" in s for s in findings)
    assert any("excluded source" in s for s in findings)
