"""tools/email_gate.py: what counts as an address, what may stand, which lines git's patch text adds, and the three modes
on a throwaway repository.

No test spells an address out: this file is itself read by the gate. `address()` joins the parts."""
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import email_gate as EG


def address(local: str = "jane.doe", domain: str = "university.edu") -> str:
    return f"{local}@{domain}"


FOUND = "e-mail address ja…@university.edu"


class Repo:
    """A throwaway git repository that the gate reads in place of this one."""

    def __init__(self, folder: Path, monkeypatch: pytest.MonkeyPatch):
        self.folder = folder
        monkeypatch.setattr(EG, "REPO", folder)
        self.git("init", "-q", "-b", "trunk")
        self.commit({"start.txt": "start\n"}, "start")

    def git(self, *arguments: str) -> str:
        identity = ["-c", "user.name=t", "-c", "user.email=" + address("t", "example.invalid")]
        return subprocess.run(["git", *identity, *arguments], cwd=self.folder, check=True, capture_output=True, text=True).stdout.strip()

    def stage(self, files: dict[str, str]) -> None:
        for name, text in files.items():
            (self.folder / name).parent.mkdir(parents=True, exist_ok=True)
            (self.folder / name).write_bytes(text.encode("utf-8"))
        self.git("add", "--", *files)

    def commit(self, files: dict[str, str], message: str) -> str:
        self.stage(files)
        self.git("commit", "-q", "-m", message)
        return self.git("rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Repo:
    return Repo(tmp_path, monkeypatch)


# ---- what an address is

@pytest.mark.parametrize("line", [
    'UA = {"User-Agent": "client/0.1 (mailto:' + address() + ')"}',
    " * Author: Jane Doe <" + address("j_doe+work", "mail.example-lab.co.uk") + ">",
    'git -c user.email="' + address("jd", "gmail.com") + '" commit',
    address().upper(),
    "mailto:" + address().replace("@", "%40"),
    "contact " + address("git", "gmail.com") + " for access",                    # a mailbox, whatever its name
    address("jane", "müller.de"),
    address() + "-x",
    address("someone", "host.example.de") + ":/srv",
])
def test_an_address_is_found_wherever_it_stands(line):
    assert len(EG.addresses_in(line)) == 1


@pytest.mark.parametrize("line", [
    "Co-Authored-By: Claude <" + address("noreply", "anthropic.com") + ">",
    "user.email=" + address("t", "example.invalid"),
    "contact: " + address("someone", "example.com") + " or " + address("1234+name", "users.noreply.github.com"),
    "systemctl status " + address("getty", "tty1.service") + " " + address("serial-getty", "ttyS0.service"),
    "origin  " + address("git", "github.com") + ":owner/repo.git and ssh://" + address("git", "hf.co") + "/owner/model",
    "a decorator @pytest.mark.slow and a handle @someone",
    "x = y@z",
    "pkg @ file:///wheels/pkg.whl and lodash@4.17.21 and @types/node",
])
def test_what_may_stand(line):
    assert EG.addresses_in(line) == []


def test_an_allowed_domain_is_not_a_suffix_of_another_one():
    assert EG.addresses_in(address("a", "notexample.com")) == [address("a", "notexample.com")]
    assert EG.addresses_in(address("noreply", "anthropic.com.evil.org")) != []


def test_a_finding_does_not_print_the_address_again():
    assert EG.masked(address()) == "ja…@university.edu"
    assert EG.masked(address("jd")) == "j…@university.edu" and EG.masked(address("jane").replace("@", "%40")) == "ja…@university.edu"


# ---- the lines a patch adds

def test_a_content_line_that_looks_like_a_header_is_content():
    patch = "\n".join([
        "diff --git a/log.txt b/log.txt", "--- a/log.txt", "+++ b/log.txt", "@@ -1,0 +2,3 @@",
        "+++ /dev/null", "+@@ -1 +1 @@", "+contact " + address(), "@@ -9 +12 @@", "-old", "\\ No newline at end of file", "+new"])
    lines = list(EG.added_lines(patch))
    assert [(where, number) for where, number, _ in lines] == [("log.txt", 0), ("log.txt", 2), ("log.txt", 3), ("log.txt", 4), ("log.txt", 12)]
    assert lines[1][2] == "++ /dev/null" and lines[4][2] == "new"


def test_a_patch_that_does_not_hold_what_its_header_counts_stops_the_gate():
    with pytest.raises(SystemExit, match="does not hold the lines"):
        list(EG.added_lines("+++ b/x.txt\n@@ -0,0 +1,2 @@\n+one\ndiff --git a/y b/y\n"))


def test_an_exempt_path_is_skipped_and_its_neighbour_is_not(monkeypatch):
    monkeypatch.setattr(EG, "EXEMPT_PATHS", (r"upstream/.*\.py",))
    patch = "".join(f"+++ b/{name}\n@@ -0,0 +1 @@\n+{address()}\n" for name in ("upstream/cphf.py", "upstream/notes.md", "ours/cphf.py"))
    assert [where for where, number, _ in EG.added_lines(patch) if number] == ["upstream/notes.md", "ours/cphf.py"]


# ---- the three modes, on a repository

def test_staged_reads_the_index_not_the_working_tree(repo, capsys):
    repo.stage({"deploy.sh": "echo one\necho " + address() + "\n", "notes.md": "nothing\n"})
    (repo.folder / "deploy.sh").write_text("echo one\n", encoding="utf-8")       # an unstaged edit that hides it in the working tree
    assert EG.main(["--staged"]) == 1
    out = capsys.readouterr().out
    assert f"deploy.sh:2: {FOUND}" in out and address() not in out and "1 e-mail address(es)" in out


def test_a_carriage_return_inside_a_line_stays_inside_it(repo, tmp_path):
    repo.stage({"progress.log": "epoch 1\repoch 2\repoch 3\nlast " + address() + "\r\n"})
    assert EG.findings(EG.added_lines(EG.git_output(["diff", "--cached", *EG.PATCH_OPTIONS]))) == [f"progress.log:2: {FOUND}"]
    assert EG.findings(EG.file_lines([repo.folder / "progress.log"])) == [f"{repo.folder / 'progress.log'}:2: {FOUND}"]


def test_the_root_commit_of_a_range_is_read(repo):
    repo.git("checkout", "-q", "--orphan", "fresh")
    repo.git("rm", "-rfq", ".")
    root = repo.commit({"first.txt": address() + "\n"}, "a new root")
    repo.git("config", "log.showRoot", "false")
    assert EG.findings(EG.range_lines("trunk..fresh")) == [f"commit {root[:10]} first.txt:1: {FOUND}"]


def test_a_message_line_that_imitates_the_commit_mark_is_read_as_text(repo):
    base = repo.git("rev-parse", "HEAD")
    sha = repo.commit({"a.txt": "a\n"}, "subject\n\n" + EG.COMMIT_MARK + address())
    assert EG.findings(EG.range_lines(f"{base}..HEAD")) == [f"commit {sha[:10]} message:3: {FOUND}"]


def test_an_address_in_a_file_name_is_found(repo):
    repo.stage({address() + "/notes.txt": "nothing\n"})
    assert EG.findings(EG.added_lines(EG.git_output(["diff", "--cached", *EG.PATCH_OPTIONS]))) == [f"{address()}/notes.txt:0: {FOUND}"]


def test_a_message_file_is_read_as_git_keeps_it(tmp_path, capsys):
    message = tmp_path / "COMMIT_EDITMSG"
    template = "\n# Author:    Jane <" + address() + ">\n# ------------------------ >8 ------------------------\n-old " + address() + "\n"
    message.write_text("subject\n\nbody" + template, encoding="utf-8")
    assert EG.main(["--message", str(message)]) == 0 and capsys.readouterr().out == ""
    message.write_text("subject\n\nReported-by: Jane <" + address() + ">" + template, encoding="utf-8")
    assert EG.main(["--message", str(message)]) == 1
    assert f"COMMIT_EDITMSG:3: {FOUND}" in capsys.readouterr().out


def test_staged_is_silent_without_an_address(repo, capsys):
    repo.stage({"deploy.sh": "echo one\n"})
    assert EG.main(["--staged"]) == 0 and capsys.readouterr().out == ""


def test_a_renamed_file_with_an_added_address_is_read(repo):
    body = "".join(f"line {i}\n" for i in range(40))
    repo.commit({"old name.sh": body}, "a script")
    repo.git("mv", "old name.sh", "new name.sh")
    repo.stage({"new name.sh": body + "echo " + address() + "\n"})
    assert EG.findings(EG.added_lines(EG.git_output(["diff", "--cached", *EG.PATCH_OPTIONS]))) == [f"new name.sh:41: {FOUND}"]


def test_line_numbers_are_gits_own_and_a_file_name_outside_ascii_is_read(repo):
    repo.stage({"café.md": "page one\x0cstill line one and still\r\nline two " + address() + "\n"})
    assert EG.findings(EG.added_lines(EG.git_output(["diff", "--cached", *EG.PATCH_OPTIONS]))) == [f"café.md:2: {FOUND}"]


def test_a_range_finds_what_one_commit_adds_and_a_later_one_removes(repo, capsys):
    base = repo.git("rev-parse", "HEAD")
    added = repo.commit({"client.py": "UA = '" + address() + "'\n"}, "add a client")
    repo.commit({"client.py": "UA = 'client'\n"}, "take the contact out")
    assert EG.main(["--range", f"{base}..HEAD"]) == 1
    assert f"commit {added[:10]} client.py:1: {FOUND}" in capsys.readouterr().out
    assert EG.main(["--range", "HEAD..HEAD"]) == 0


def test_a_range_reads_the_commit_messages(repo, capsys):
    base = repo.git("rev-parse", "HEAD")
    sha = repo.commit({"a.txt": "a\n"}, "a change\n\nReported-by: Jane <" + address() + ">\nCo-Authored-By: C <" + address("noreply", "anthropic.com") + ">")
    assert EG.main(["--range", f"{base}..HEAD"]) == 1
    assert f"commit {sha[:10]} message:3: {FOUND}" in capsys.readouterr().out


def test_a_range_reads_a_merge_against_its_first_parent(repo):
    base = repo.git("rev-parse", "HEAD")
    repo.git("checkout", "-q", "-b", "side")
    repo.commit({"side.txt": "side\n"}, "side")
    repo.git("checkout", "-q", "trunk")
    repo.commit({"main.txt": "main\n"}, "main")
    repo.git("merge", "-q", "--no-commit", "--no-ff", "side")
    repo.commit({"merged.txt": address() + "\n"}, "merge with an addition")
    repo.git("checkout", "-q", "side")
    side = repo.commit({"side.txt": "side " + address() + "\n"}, "side again")
    repo.git("checkout", "-q", "trunk")
    repo.git("merge", "-q", "--no-ff", "-m", "second merge", "side")
    found = EG.findings(EG.range_lines(f"{base}..HEAD"))
    assert [line.split(" ", 2)[2] for line in found].count(f"merged.txt:1: {FOUND}") == 1       # the merge's own addition, once
    assert f"commit {side[:10]} side.txt:1: {FOUND}" in found                                  # and the merged branch's commit


def test_an_unknown_commit_stops_the_gate_with_gits_reason(repo):
    with pytest.raises(SystemExit, match=r"email_gate: git log .* failed"):
        EG.main(["--range", "0123456789abcdef0123456789abcdef01234567..HEAD"])


def test_whole_files(tmp_path, capsys):
    clean, dirty = tmp_path / "clean.txt", tmp_path / "dirty.txt"
    clean.write_text("nothing here\n", encoding="utf-8")
    dirty.write_text("one\n" + address() + "\n", encoding="utf-8")
    assert EG.main([str(clean)]) == 0 and capsys.readouterr().out == ""
    assert EG.main([str(clean), str(dirty)]) == 1
    assert f"dirty.txt:2: {FOUND}" in capsys.readouterr().out
    with pytest.raises(SystemExit, match="is not a file"):
        EG.main([str(tmp_path / "absent.py")])


@pytest.mark.parametrize("arguments", [
    [], ["--staged", "x.txt"], ["--staged", "--range", "a..b"], ["--range", ""], ["--range", "HEAD"], ["--message", "m.txt", "x.txt"]])
def test_the_command_line_takes_exactly_one_well_formed_mode(arguments):
    with pytest.raises(SystemExit):
        EG.main(arguments)
