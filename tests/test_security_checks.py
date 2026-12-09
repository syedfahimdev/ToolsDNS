import py_compile
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))

import security_checks  # noqa: E402


def _tree(tmp_path, source):
    pkg = tmp_path / "tooldns" / "sub"
    pkg.mkdir(parents=True)
    (pkg / "mod.py").write_text(source)
    return tmp_path


def test_clean_tree_passes(tmp_path):
    root = _tree(tmp_path, "x = {'key': mask(k)}\n")
    assert security_checks.check_api_key_masking(root) == []
    assert security_checks.check_sql_injection(root) == []
    assert security_checks.main(["apikey", str(root)]) == 0


def test_bad_pattern_is_flagged(tmp_path):
    root = _tree(tmp_path, "return {'key': credentials.credentials}\n")
    issues = security_checks.check_api_key_masking(root)
    assert len(issues) == 1 and "mod.py:1" in issues[0]
    assert security_checks.main(["apikey", str(root)]) == 1


def test_sql_is_warn_only(tmp_path):
    root = _tree(tmp_path, 'q = f"SELECT * FROM t WHERE id={x}")\n')
    assert len(security_checks.check_sql_injection(root)) == 1
    assert security_checks.main(["sql", str(root)]) == 0


def test_real_repo_passes():
    assert security_checks.check_api_key_masking(REPO) == []


def test_script_compiles(tmp_path):
    py_compile.compile(
        str(REPO / "scripts" / "security_checks.py"),
        cfile=str(tmp_path / "out.pyc"),
        doraise=True,
    )
