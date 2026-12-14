#!/usr/bin/env python
"""Refuses an e-mail address on a line that a commit adds or changes, anywhere in the repository.

The repository is public. A contact address in a User-Agent, an author line or a commit identity written into a script
is published with it and stays in its history. The gate looks at the shape of an address, so it holds no address itself.

    python tools/email_gate.py --staged              the staged changes (pre-commit)
    python tools/email_gate.py --range BASE..HEAD    every commit of a range, its message included (CI)
    python tools/email_gate.py --message FILE        a commit message as git will keep it (the commit-msg hook)
    python tools/email_gate.py FILE [FILE ...]       whole files

The added lines and the names of the changed files are read from git's own patch text: the index for --staged, each commit's patch for --range, so an
address that one commit adds and a later one removes is still found. An address that must stand (a published author
contact in a citation, a third party's source header) is allowed by adding its file to EXEMPT_PATHS or its address to
ALLOWED_ADDRESSES in this file, which is a reviewed change; a finding is never waved through on the command line.

Not covered: what git treats as binary (a PDF, UTF-16 text, text with a NUL byte, a path marked `-diff`), an address split
over two lines or written in another encoding than plain text and `%40`, and the author and committer fields of the
commits themselves, which carry the address of git's configured identity. A matrix product written without spaces around
its operator, on an attribute, has the shape of an address: write it with spaces.
"""
import argparse
import re
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ruff_gate import REPO  # the repository root, one definition for the gates

# local part, an at sign (also as %40 in a mailto link), labels, a top-level domain of at least two letters
ADDRESS = re.compile(r"(?<![\w.%+-])[\w.%+-]+(?:@|%40)(?:[\w-]+\.)+[^\W\d_]{2,}")
ALLOWED_ADDRESSES = frozenset({"noreply@anthropic.com"})                   # the co-author trailer of commits made with Claude
SSH_REMOTE = re.compile(r"git@[\w.-]+[:/]")                                 # git@github.com:owner/repo names no person
ALLOWED_DOMAINS = ("example.com", "example.org", "example.net", "example.invalid", "users.noreply.github.com")
NOT_A_MAIL_DOMAIN = (".service", ".socket", ".target", ".timer", ".mount")  # systemd unit names: getty@tty1.service
# Files that hold other people's published contact lines verbatim; paths from the repository root, as regular expressions.
EXEMPT_PATHS = (
    r"plans/05_delta-probed-ir-pipeline/probes/results_m1/krylov_report_2026-10-12/master/.*\.py",   # pyscf sources, as reported upstream
)
HUNK = re.compile(r"^@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
SCISSORS = re.compile(r"# -+ >8 -+")     # below this line of a message file stands the diff of `git commit -v`, which git drops
COMMIT_MARK = "\x01commit "            # git's log output names each commit on a line of this mark and the full hash
COMMIT_LINE = re.compile(re.escape(COMMIT_MARK) + r"([0-9a-f]{40})")
GIT = ["git", "-c", "core.quotepath=off", "-c", "log.showRoot=true"]
# renames and copies with an edit show their changed lines; fixed prefixes whatever diff.mnemonicPrefix says; the stored text, not a filter's
PATCH_OPTIONS = ["-U0", "--no-color", "--no-ext-diff", "--no-textconv", "--diff-filter=AMRCT", "--src-prefix=a/", "--dst-prefix=b/"]


def is_allowed(address: str) -> bool:
    """Whether an address-shaped string may stand: a placeholder, a no-reply address or no mail address at all."""
    lowered = address.lower().replace("%40", "@")
    domain = lowered.rsplit("@", 1)[1]
    return (lowered in ALLOWED_ADDRESSES or lowered.endswith(NOT_A_MAIL_DOMAIN)
            or any(domain == allowed or domain.endswith("." + allowed) for allowed in ALLOWED_DOMAINS))


def addresses_in(line: str) -> list[str]:
    """The e-mail addresses on a line that may not stand."""
    return [found.group() for found in ADDRESS.finditer(line)
            if not is_allowed(found.group()) and not SSH_REMOTE.match(line, found.start())]


def masked(address: str) -> str:
    """An address as a finding prints it: recognisable to its author, not published once more in a log."""
    local, domain = address.replace("%40", "@").rsplit("@", 1)
    return f"{local[:2] if len(local) > 2 else local[:1]}…@{domain}"


def is_exempt(path: str | None) -> bool:
    """Whether a patch's file is not read: no file (a deletion) or one of the files that hold third parties' contact lines verbatim."""
    return path is None or any(re.fullmatch(pattern, path) for pattern in EXEMPT_PATHS)


def git_output(arguments: list[str]) -> str:
    """The output of a git command in the repository; a failing command stops the gate with git's own reason. The bytes are
    decoded as they are: a carriage return inside a line (a progress log) stays inside it, as git counts it."""
    done = subprocess.run([*GIT, *arguments], cwd=REPO, capture_output=True, check=False)
    if done.returncode != 0:
        raise SystemExit(f"email_gate: git {' '.join(arguments)} failed: {done.stderr.decode('utf-8', errors='replace').strip()}")
    return done.stdout.decode("utf-8", errors="replace")


def hunk_line_sign(line: str, removed: int, added: int, path: str | None) -> str:
    """What a line inside a hunk is: "-" removed, "+" added, "" git's own note ("\\ No newline at end of file"). A line the
    hunk's remaining counts do not allow stops the gate: the text is not the patch its headers describe."""
    if line.startswith("\\"):
        return ""
    if (removed and line.startswith("-")) or (added and line.startswith("+")):
        return line[0]
    raise SystemExit(f"email_gate: a hunk of {path} does not hold the lines its header counts")


def added_lines(patch_text: str) -> Iterator[tuple[str, int, str]]:
    """Every line a `-U0` patch text adds, as (where, line number, text), and each changed file's name as its line 0. `where` is
    the file's path, after 'commit <sha> ' when the text holds COMMIT_MARK lines. The counts of each hunk header say which lines
    are content, so a content line that looks like a header is not taken for one."""
    commit, path, removed, added, number = "", None, 0, 0, 0
    for line in patch_text.split("\n"):            # git ends a line at a line feed only
        if removed or added:
            sign = hunk_line_sign(line, removed, added, path)
            if sign == "-":
                removed -= 1
            elif sign == "+":
                added -= 1
                if not is_exempt(path):
                    yield commit + path, number, line[1:]
                number += 1
        elif mark := COMMIT_LINE.fullmatch(line):
            commit, path = f"commit {mark.group(1)[:10]} ", None
        elif line.startswith("+++ "):
            name = line[4:].rstrip("\r\t")       # git ends a name that holds a space with a tab
            path = None if name == "/dev/null" else name.removeprefix("b/")
            if not is_exempt(path):
                yield commit + path, 0, path
        elif match := HUNK.match(line):
            removed, number, added = (1 if count is None else int(count) for count in match.groups())   # an absent count is one line


def message_lines(log_text: str) -> Iterator[tuple[str, int, str]]:
    """Every line of the commit messages in a `git log --format=<COMMIT_MARK>%H%n%B` text, as (where, line number, text)."""
    where, number = "", 0
    for line in log_text.split("\n"):
        if mark := COMMIT_LINE.fullmatch(line):
            where, number = f"commit {mark.group(1)[:10]} message", 0
        else:
            number += 1
            yield where, number, line


def kept_message_lines(message_file: Path) -> Iterator[tuple[str, int, str]]:
    """The lines of a commit message file that git keeps: none from the scissors line on, and no comment line (the template
    names the author of an amended commit there)."""
    for where, number, line in file_lines([message_file]):
        if SCISSORS.fullmatch(line.rstrip("\r")):
            return
        if not line.startswith("#"):
            yield where, number, line


def file_lines(paths: list[Path]) -> Iterator[tuple[str, int, str]]:
    """Every line of whole files, as (where, line number, text)."""
    for path in paths:
        if not path.is_file():
            raise SystemExit(f"email_gate: {path} is not a file")
        for number, line in enumerate(path.read_bytes().decode("utf-8", errors="replace").split("\n"), start=1):
            yield str(path), number, line


def range_lines(commits: str) -> Iterator[tuple[str, int, str]]:
    """The lines every commit of a range adds, and its message; a merge is read against its first parent."""
    log = ["log", f"--format={COMMIT_MARK}%H", "--diff-merges=first-parent"]
    yield from added_lines(git_output([*log, "-p", *PATCH_OPTIONS, commits]))
    yield from message_lines(git_output(["log", f"--format={COMMIT_MARK}%H%n%B", commits]))


def findings(lines: Iterator[tuple[str, int, str]]) -> list[str]:
    """One line per address that may not stand."""
    return [f"{where}:{number}: e-mail address {masked(address)}" for where, number, text in lines for address in addresses_in(text)]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--staged", action="store_true", help="the staged changes (pre-commit)")
    parser.add_argument("--range", metavar="BASE..HEAD", help="every commit of a range (CI)")
    parser.add_argument("--message", metavar="FILE", type=Path, help="a commit message file (commit-msg)")
    parser.add_argument("files", nargs="*", metavar="FILE")
    chosen = parser.parse_args(argv)
    if sum((chosen.staged, chosen.range is not None, chosen.message is not None, bool(chosen.files))) != 1:
        parser.error("give exactly one of --staged, --range BASE..HEAD, --message FILE or files")
    if chosen.range is not None and ".." not in chosen.range:
        parser.error(f"--range takes BASE..HEAD, not {chosen.range!r}")
    if chosen.staged:
        lines = added_lines(git_output(["diff", "--cached", *PATCH_OPTIONS]))
    elif chosen.range is not None:
        lines = range_lines(chosen.range)
    elif chosen.message is not None:
        lines = kept_message_lines(chosen.message)
    else:
        lines = file_lines([Path(name) for name in chosen.files])
    found = findings(lines)
    for line in found:
        print(line)
    if found:
        print(f"email_gate: {len(found)} e-mail address(es) - the repository is public; take the address out "
              "(a generic client name, git's configured identity), or allow it in tools/email_gate.py with the reason")
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main())
