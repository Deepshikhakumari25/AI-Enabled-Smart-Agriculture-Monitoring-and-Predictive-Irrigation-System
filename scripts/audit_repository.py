"""Pre-publication repository audit.

Scans ONLY files tracked by Git for:
  * secrets / credentials (high-confidence patterns fail the audit)
  * local or personal paths and e-mail addresses
  * unnecessarily large files
  * database dumps and build artefacts
  * broken relative links in Markdown

Also verifies .env is ignored and .env.example contains placeholders only.

Run from the repository root:
    python scripts/audit_repository.py
Exit code 0 = no blocking findings.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

TEXT_SUFFIXES = {
    ".md", ".py", ".js", ".json", ".yml", ".yaml", ".ini", ".toml", ".txt",
    ".cpp", ".h", ".sh", ".ps1", ".example", ".cfg", ".conf", ".mmd",
    ".env", ".gitignore", ".gitattributes", "",
}

HIGH_CONFIDENCE_SECRETS = {
    "AWS access key": re.compile(r"AKIA[0-9A-Z]{16}"),
    "GitHub token": re.compile(r"\b(?:ghp|gho|ghs|ghr)_[A-Za-z0-9]{30,}\b"),
    "GitHub fine-grained token": re.compile(r"github_pat_[A-Za-z0-9_]{40,}"),
    "Private key block": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "Slack token": re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}"),
    "Google API key": re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"),
    "JWT": re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"),
}

CREDENTIAL_ASSIGNMENT = re.compile(
    r"(?i)\b(password|passwd|secret|api[_-]?key|access[_-]?token|auth[_-]?token)\b"
    r"\s*[:=]\s*[\"']([^\"'\s]{6,})[\"']"
)
PLACEHOLDER_HINTS = (
    "change-me", "changeme", "example", "placeholder", "your-", "<", "xxx",
    "dev-password", "readonly", "admin",
)
PERSONAL_PATTERNS = {
    "local Windows path": re.compile(r"C:\\Users\\[A-Za-z0-9._-]+"),
    "e-mail address": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
}
ALLOWED_EMAILS = {"users.noreply.github.com"}
SUSPICIOUS_SUFFIXES = {".db", ".sqlite3", ".dump", ".sql.gz", ".zip", ".7z", ".pem", ".key", ".p12", ".log"}
MAX_TRACKED_BYTES = 500 * 1024


def tracked_files() -> list[Path]:
    output = subprocess.run(
        ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout
    return [ROOT / line for line in output.splitlines() if line.strip()]


def is_text(path: Path) -> bool:
    if path.suffix.lower() not in TEXT_SUFFIXES and path.name not in {".env.example", ".gitignore"}:
        return False
    try:
        path.read_text(encoding="utf-8")
        return True
    except (UnicodeDecodeError, OSError):
        return False


def scan_secrets(path: Path, problems: list[str], notes: list[str]) -> None:
    relative = path.relative_to(ROOT).as_posix()
    text = path.read_text(encoding="utf-8", errors="replace")
    for line_number, line in enumerate(text.splitlines(), start=1):
        for name, pattern in HIGH_CONFIDENCE_SECRETS.items():
            if pattern.search(line):
                problems.append(f"{relative}:{line_number}: possible {name}")
        match = CREDENTIAL_ASSIGNMENT.search(line)
        if match:
            value = match.group(2).lower()
            if any(hint in value for hint in PLACEHOLDER_HINTS):
                notes.append(
                    f"{relative}:{line_number}: placeholder credential '{match.group(1)}' (ok)"
                )
            elif relative.endswith((".example", ".md")):
                notes.append(
                    f"{relative}:{line_number}: credential-like example '{match.group(1)}' - review"
                )
            else:
                problems.append(
                    f"{relative}:{line_number}: hard-coded credential '{match.group(1)}'"
                )


def scan_personal(path: Path, problems: list[str]) -> None:
    relative = path.relative_to(ROOT).as_posix()
    text = path.read_text(encoding="utf-8", errors="replace")
    for line_number, line in enumerate(text.splitlines(), start=1):
        for name, pattern in PERSONAL_PATTERNS.items():
            for match in pattern.findall(line):
                if name == "e-mail address" and any(
                    match.endswith(allowed) for allowed in ALLOWED_EMAILS
                ):
                    continue
                if name == "e-mail address" and relative.endswith("LICENSE"):
                    continue
                problems.append(f"{relative}:{line_number}: {name}: {match}")


def check_sizes(files: list[Path], problems: list[str], notes: list[str]) -> None:
    for path in files:
        size = path.stat().st_size
        if size > MAX_TRACKED_BYTES:
            problems.append(
                f"{path.relative_to(ROOT).as_posix()}: large tracked file ({size // 1024} KiB)"
            )
        if path.suffix.lower() in SUSPICIOUS_SUFFIXES:
            problems.append(
                f"{path.relative_to(ROOT).as_posix()}: generated/secret-like file type tracked"
            )
    notes.append(f"largest tracked file: {max(files, key=lambda p: p.stat().st_size).relative_to(ROOT).as_posix()} "
                 f"({max(p.stat().st_size for p in files) // 1024} KiB)")


LINK = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")


def check_links(files: list[Path], problems: list[str]) -> int:
    checked = 0
    for path in files:
        if path.suffix.lower() != ".md":
            continue
        relative = path.relative_to(ROOT)
        text = path.read_text(encoding="utf-8", errors="replace")
        for line_number, line in enumerate(text.splitlines(), start=1):
            for target in LINK.findall(line):
                target = target.strip().split(" ")[0].strip("<>")
                if not target or target.startswith(("http://", "https://", "mailto:", "#", "tel:")):
                    continue
                target_path = target.split("#")[0]
                if not target_path:
                    continue
                resolved = (relative.parent / target_path).resolve()
                checked += 1
                if not resolved.exists():
                    problems.append(f"{relative.as_posix()}:{line_number}: broken link -> {target}")
    return checked


def main() -> int:
    print("Repository publication audit")
    print("=" * 60)
    files = tracked_files()
    print(f"tracked files: {len(files)}")

    problems: list[str] = []
    notes: list[str] = []

    ignored = subprocess.run(
        ["git", "check-ignore", ".env"], cwd=ROOT, capture_output=True, text=True
    )
    if ignored.returncode == 0:
        notes.append(".env is ignored by .gitignore (ok)")
    else:
        problems.append(".env is NOT ignored by .gitignore")

    env_example = ROOT / ".env.example"
    if not env_example.exists():
        problems.append(".env.example is missing")
    else:
        text = env_example.read_text(encoding="utf-8")
        if re.search(r"(?i)(password|secret|token)\s*=\s*[^\s#]+", text):
            notes.append(".env.example contains non-empty credential placeholders - review content")

    text_files = [path for path in files if is_text(path)]
    for path in text_files:
        scan_secrets(path, problems, notes)
        scan_personal(path, problems)

    check_sizes(files, problems, notes)
    links_checked = check_links(files, problems)

    print(f"text files scanned: {len(text_files)}")
    print(f"markdown links checked: {links_checked}")
    print()
    print("Notes:")
    for note in notes:
        print(f"  - {note}")
    print()
    if problems:
        print(f"FINDINGS ({len(problems)}):")
        for problem in problems:
            print(f"  - {problem}")
        print("\nAUDIT: REVIEW REQUIRED")
        return 1
    print("No secrets, personal paths, oversized files or broken links found.")
    print("AUDIT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
