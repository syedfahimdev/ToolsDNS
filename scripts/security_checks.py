#!/usr/bin/env python3
"""Security checks run by .github/workflows/security.yml.

Usage: python3 scripts/security_checks.py {apikey|sql} [root]
"""
import re
import sys
from pathlib import Path

KEY_EXPOSURE_RE = re.compile(r"""['"]\s*key\s*['"].*credentials\.credentials""")
SQL_FSTRING_RE = re.compile(
    r"""f["'](.*?SELECT.*?WHERE.*?)["']\s*[,)]""", re.IGNORECASE
)


def _python_files(root):
    return sorted(Path(root, "tooldns").glob("**/*.py"))


def _read(path):
    return path.read_text(encoding="utf-8", errors="replace")


def check_api_key_masking(root="."):
    """Return issues for lines exposing a raw key via credentials.credentials."""
    issues = []
    for path in _python_files(root):
        for lineno, line in enumerate(_read(path).splitlines(), 1):
            if KEY_EXPOSURE_RE.search(line):
                issues.append(f"{path}:{lineno}: possible raw key exposure in response")
    return issues


def check_sql_injection(root="."):
    """Return warnings for f-string SQL queries with interpolation (warn-only)."""
    issues = []
    for path in _python_files(root):
        for m in SQL_FSTRING_RE.findall(_read(path)):
            if "{" in m:
                issues.append(f"{path}: possible SQL injection: {m[:80]}")
    return issues


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] not in ("apikey", "sql") or len(argv) > 2:
        print(__doc__.strip())
        return 2
    root = argv[1] if len(argv) > 1 else "."
    if argv[0] == "apikey":
        issues = check_api_key_masking(root)
        if issues:
            print("API KEY EXPOSURE ISSUES:")
            for i in issues:
                print(" ", i)
            return 1
        print("API key masking check passed")
        return 0
    issues = check_sql_injection(root)
    if issues:
        print("SQL INJECTION RISKS:")
        for i in issues:
            print(" ", i)
        # Warn only, don't fail (could be false positives)
    else:
        print("SQL injection check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
