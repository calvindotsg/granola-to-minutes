#!/usr/bin/env python3
"""The merge-on-green rules that no file path can express: which changes need Calvin's review.

    gate-rules.py [--base REV] [--memory GLOB]... [--block-unignore]

Each repository's ./gate runs a vendored, sha256-pinned copy of this file (plan 3.4, Calvin's D5 and D6;
the orchestrator's 20 Oct ruling: one rules script, in calvindotsg/.github). It reads the change from
--base to HEAD and prints one line per rule, then

    flags=<advisory reasons|none>
    needs-calvin=<hard reasons|none> review=not-asked [ judge=<reasons|none>, under a trusted judge]

A control character in a reason (a file name with a newline) prints as \\xNN, so the line stays one line; so does a
space before `word=` (a file named `a review=x`), so a reason never holds a field of its own.

THE RULES. No GitHub review is read: Calvin, 12 Dec 2026 (records c461edcd 09:23:17, a7e77f7a 09:24:13, 2024cafa
09:25:48 SGT): a PR is never held for his approval click; what needs his eyes is decided at the plan stage.
  Advisory: printed in `flags=`, never block.
    deleted   the change deletes a tracked file
    memory    over 20 memory files changed (a sweep)
    binaries  (informational) a binary file in the change is listed with its size at HEAD, or "deleted". There is no
              limit. Never contents.
    gitignore a .gitignore change un-ignores: it adds a `!` line that names a secret-bearing path (credentials,
              tokens, keys, sessions, state) or opens a whole tree (`/**`, `/*`), or it removes an ignore line. A `!`
              line that names one file this same change adds is fine (`!bin/history-check`: a word in a file's own
              name is no secret), unless the file is named as a credential store or sits in a folder of secrets.
    workflows-edit  any change under .github/workflows/ that is not a `workflows` hit below (additions included)
  For his eyes, never blocking: each item prints as `hard: <rule>: <item>` and in `needs-calvin=`, exit 0, so the gate
  stays green. merge-green reads the reason and puts a "for your eyes" line in his next brief (his 2024cafa: a workflow
  or gate change "doesn't need my pr approval as well"). An exit 1 here would be a red no one can clear: no review is
  read, and a required GitHub check has no other way to turn green.
    gatefile  the change removes or changes a line of the repo's ./gate. A line only added is fine.
    rulesfile the change touches gate-rules.py or its pin, gate-rules.sha256.
    workflows a workflow file that holds the gate (the word `gate`, as in ./gate or the gate job) at the base has
              a line changed that is not a comment or whitespace (indentation counts), or is deleted. The whole file
              fails closed: a condition, a filter, a default shell, an env, a step anywhere in it. Edits to other
              workflow files, and comment or whitespace edits in this one, are fine (`workflows-edit`).
  Hard: each item prints the same way, exit 1. It is his: merge-green merges it only on his own words.
    settings  a settings.json that has Claude Code's `permissions` or `hooks` at the base loses a deny rule, or a
              hook command (or the statusLine command) at the base is gone or changed at HEAD, or HEAD holds a hook
              that the base does not (a new settings.json with a hook included). Adding a deny rule is fine.
  Fail, never liftable: each item prints as `blocked: <rule>: <item>`, exit 3. The builder fixes it.
    scan      an added line carries a secret's shape, or an email, phone number or chat id that the base
              tree does not already hold. The hit is named by file, line and kind; its value is never printed.
    guards    a script that a hook or the statusLine runs (read from settings.json at the base and HEAD) changes
              and its test does not: a test file in its directory named for it, else any test file there.
    unignore  only with --block-unignore, which a repository whose .gitignore is a whitelist passes from its ./gate: the
              `!` lines of `gitignore` above fail here and are not a flag. A dropped ignore line stays a flag. His
              answer of 14 Dec 2026 (record fe6e1055, "1a, 2a") lets through only a `!` line for a file the change adds.
  Gone since 21 Dec 2026 (Calvin, 08:43:43 SGT, record 1da59bed: "remove gate's 1,000-line limit and specific codeowners
  from merge on green convention. no need for hard line limit, use other rules instead."): `lines` (over 1,000 changed
  lines outside memory) and `codeowners` (a changed path he owns in CODEOWNERS). Neither prints a line.

THE TRUSTED JUDGE (GATE_TRUSTED_JUDGE=1)
    FAILS CLOSED today (TWO_KEY_ENFORCED = False): nothing in the merge path reads the tag, so with the variable set the
    judge rules print as they do without it and a refusal line says so (Codex, claude-code-user-config#832). The text below is what the tag will mean once a caller enforces it.
    Calvin, 26 Nov 2026 10:11:28 SGT (record 919abb82, "Two keys for four hits"): a change to the judge lands on
    two keys, with no review by him. When the caller sets GATE_TRUSTED_JUDGE=1, the gatefile, rulesfile and
    workflows hits print as a tag, `judge=<reasons>`, at the end of the last line, and not in `needs-calvin=`;
    merge-green holds such a PR to its two-key path. Every other rule is unchanged.
    The tag is honoured only when the judge that runs is the base's own: this rules file, the gate-rules.sha256
    beside it and the root ./gate must be byte for byte the base's copies in the working
    tree (the caller puts them there, as the shared workflow's trusted-judge input does). If any differs, the
    request is refused with the path named and the rules print as before, so a PR that edits its own gate
    to set the variable gains nothing. So is a module or folder in the rules file's folder that the base lacks or
    holds otherwise (Python would import it; a shell script there is not the judge), a rules file outside the repository, and a failed comparison. Only the
    value 1 asks.

EXIT CODES
    0 no hard or blocked rule fired (advisory flags, for-his-eyes reasons and judge tags do not count); 1 a hard rule
    fired;
    3 a scan, guards or unignore rule fired (it wins over 1); 2 cannot decide (bad base), which fails closed.

THE BASE, when --base is not given
    In Actions under a pull_request or pull_request_review event, HEAD must be GitHub's merge of the event's
    head sha, and its first parent is the base; any other HEAD there exits 2. Everywhere else, the merge-base
    with origin/main (else main). A branch head that merged main is never measured from its first parent.
"""

import sys

# Run as a script, Python puts this file's folder first on the import path, so a file a PR adds beside it (an
# fnmatch.py, a json/ package) would run inside the judge before any check could look. Drop that entry before the
# first import that reads the path; `sys` is built in. Under -I or -P Python never adds it. No `from __future__`
# import either: it too is read from the path.
if __name__ == "__main__" and sys.path and not sys.flags.isolated and not getattr(sys.flags, "safe_path", False):
    del sys.path[0]

import fnmatch  # noqa: E402 (after the path is fixed)
import functools  # noqa: E402
import importlib.machinery  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402

MAX_MEMORY = 20
DEFAULT_MEMORY = ["projects/*/memory/*", "memory/*"]
# Each fired rule's items, (rule, item), for the `hard:` and `blocked:` lines; rules() fills it.
ITEMS: list = []
HARD_RULES = ("settings", "gatefile", "rulesfile", "workflows")   # each item prints as `hard:`, in needs-calvin=
EYES_RULES = ("gatefile", "rulesfile", "workflows")               # ...and these never block: exit 0, for his brief
FAIL_RULES = ("scan", "guards", "unignore")                       # never liftable: the builder fixes them
GATE_WORD = re.compile(r"\bgate\b", re.I)


def code_changes(minus, plus):
    """The (sign, line) pairs of one diff hunk that change more than comments or whitespace. A line that is blank or
    only a comment is dropped on both sides; the rest pair up in order, and a pair equal but for trailing whitespace
    cancels. Indentation is not whitespace here: in YAML it moves a line to another key."""
    code = lambda lines: [x for x in lines if x.strip() and not x.lstrip().startswith("#")]
    minus, plus = code(minus), code(plus)
    out = []
    for i in range(max(len(minus), len(plus))):
        a = minus[i] if i < len(minus) else None
        b = plus[i] if i < len(plus) else None
        if a is not None and b is not None and a.rstrip() == b.rstrip():
            continue
        out += [("-", a)] if a is not None else []
        out += [("+", b)] if b is not None else []
    return out


SECRETS = [
    ("github token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{60,})")),
    ("anthropic key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}")),
    ("openai key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9]{32,}")),
    ("aws key id", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("1password token", re.compile(r"\bops_[A-Za-z0-9_-]{40,}")),
]
IDENTIFIERS = [
    ("email", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    ("phone", re.compile(r"(?<![\w+])\+\d{1,3}[ -]?\d{3,4}[ -]?\d{4}\b|(?<![\w-])[689]\d{3}[ -]\d{4}\b")),
    ("chat id", re.compile(r"(?<![\w-])-100\d{9,13}\b")),
]
# Addresses that identify no one. Each domain is anchored at the end: a domain under example.com.evil.sg is someone's,
# and so is noreply@ at any domain not named here.
SAFE_EMAIL = re.compile(r"(^noreply@(anthropic\.com|github\.com)|@users\.noreply\.github\.com|@example\.(com|org|net)"
                        r"|\.(test|invalid|example))$", re.I)


def git(*args: str) -> str:
    # Bytes that are not UTF-8 (a font, a latin-1 file, an odd file name) must neither crash the run nor change:
    # surrogateescape carries them through, so a path read here is the same path when it goes back to git (F7).
    p = subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8", errors="surrogateescape")
    if p.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {p.stderr.strip()[:200]}")
    return p.stdout


def default_base() -> str:
    """GitHub's PR checkout is a merge commit whose first parent is the base and whose second is the PR head.
    Only there is HEAD^1 the base: a branch head that merged main also has two parents, and its first is the
    old branch tip (F12). So in Actions under a PR event, HEAD must be that merge of the event's head sha, or
    the base cannot be decided; everywhere else it is main's merge-base."""
    if os.environ.get("GITHUB_ACTIONS") == "true" and os.environ.get("GITHUB_EVENT_NAME") in (
            "pull_request", "pull_request_review"):
        try:
            with open(os.environ["GITHUB_EVENT_PATH"]) as f:
                head = json.load(f)["pull_request"]["head"]["sha"]
        except (OSError, KeyError, TypeError, ValueError) as e:
            raise RuntimeError(f"cannot read the PR head from the event ({type(e).__name__}): pass --base")
        parents = git("rev-list", "--parents", "-n", "1", "HEAD").split()
        if len(parents) == 3 and parents[2] == head:
            return parents[1]
        raise RuntimeError("HEAD is not GitHub's merge of this PR's head: pass --base")
    for ref in ("origin/main", "main"):
        try:
            return git("merge-base", ref, "HEAD").strip()
        except RuntimeError:
            continue
    raise RuntimeError("no base: pass --base")


def is_memory(path: str, globs: list[str]) -> bool:
    return any(fnmatch.fnmatchcase(path, g) for g in globs)


def in_base(base: str, rx: re.Pattern, needle: str) -> bool:
    """True if the base holds needle as a whole identifier: rx finds exactly it on some base line, not a longer one."""
    p = subprocess.run(["git", "grep", "-h", "-F", "-e", needle, base, "--"], capture_output=True, text=True,
                       errors="replace")
    return p.returncode == 0 and any(m.group(0) == needle for line in p.stdout.split("\n") for m in rx.finditer(line))


def rules(base: str, memory: list[str], block_unignore: bool = False) -> list[tuple[str, str]]:
    """[(rule, reason)] for every rule that fires."""
    hits = []
    deleted = [p for p in git("diff", "--name-only", "-z", "--no-renames", "--diff-filter=D", base, "HEAD").split("\0") if p]
    print(f"rule deleted: {len(deleted)} file(s)" + (f" ({', '.join(deleted[:5])})" if deleted else ""))
    if deleted:
        hits.append(("deleted", f"deletes {len(deleted)} tracked file(s)"))

    mem = 0
    binaries = []
    for row in git("diff", "--numstat", "-z", "--no-renames", base, "HEAD").split("\0"):
        if not row:
            continue
        add, rm, path = row.split("\t", 2)
        if add == "-" and rm == "-":
            try:
                size = f"{int(git('cat-file', '-s', f'HEAD:{path}').strip())} bytes"
            except (RuntimeError, ValueError):
                size = "deleted"
            binaries.append(f"rule binaries: {path} {size}")
        if is_memory(path, memory):
            mem += 1
    print("\n".join(binaries + [f"rule binaries: {len(binaries)} binary file(s), listed with no limit"]))
    print(f"rule memory: {mem} memory file(s) changed (limit {MAX_MEMORY})")
    if mem > MAX_MEMORY:
        hits.append(("memory", f"{mem} memory files"))

    # One diff per file, named by -z (never quoted), so no header line or odd path can hide a file from the scan.
    # Before a file's first @@ every line is header; after it every line is a hunk header or carries a one-char
    # prefix, so a "+" line is always an added line. Split on newlines only: splitlines() would also break on
    # a form feed or \x1c inside a line and drop the rest of it from the scan.
    found = []
    for path in git("diff", "--name-only", "-z", "--no-renames", "--diff-filter=d", base, "HEAD").split("\0"):
        if not path:
            continue
        hunk, n = False, 0
        # --text: a file git or the PR's own .gitattributes calls binary is still read line by line.
        for line in git("--literal-pathspecs", "diff", "-U0", "--text", "--no-textconv", "--no-color", "--no-ext-diff",
                        "--no-renames", base, "HEAD", "--", path).split("\n"):
            if line.startswith("@@"):
                m = re.search(r"\+(\d+)", line)
                hunk, n = True, int(m.group(1)) if m else 0
                continue
            if not hunk or not line.startswith("+"):
                continue
            text = line[1:]
            for kind, rx in SECRETS:
                if rx.search(text):
                    found.append(f"{path}:{n} {kind}")
            for kind, rx in IDENTIFIERS:
                for m in rx.finditer(text):
                    value = m.group(0)
                    if kind == "email" and SAFE_EMAIL.search(value):
                        continue
                    if not in_base(base, rx, value):
                        found.append(f"{path}:{n} new {kind}")
            n += 1
    print(f"rule scan: {len(found)} hit(s)" + "".join(f"\n  {f}" for f in found[:20]))
    if found:
        hits.append(("scan", f"scan hit ({len(found)})"))
        ITEMS.extend(("scan", f) for f in found)

    changed = [p for p in git("diff", "--name-only", "-z", "--no-renames", base, "HEAD").split("\0") if p]
    for name, found_here, reason in config_safety(base, changed, block_unignore):
        found_here = [quiet(base, f, changed) for f in found_here]
        print(f"rule {name}: {len(found_here)} hit(s)" + "".join(f"\n  {f}" for f in found_here[:20]))
        if found_here:
            hits.append((name, f"{reason} ({', '.join(found_here[:3])})"))
            ITEMS.extend((name, f) for f in found_here)
    return hits


# Files a tool keeps a login in, named with a leading `.` (or `_`, on Windows).
LOGIN_FILE = r"netrc|npmrc|pypirc|pgpass)"
# Calvin, 25 Nov 2026 10:49:19 SGT (record 5315bcee, "option 2"): with CODEOWNERS emptied, these changes still need
# him. They live here, in the pinned rules, so a PR to a config repo cannot weaken the check that judges it without
# also tripping `rulesfile`.
SECRET_WORDS = re.compile(r"credential|secret|token|passw|auth|cookie|\.env\b|\.pem\b|\.key\b|\.p12\b|id_rsa|id_ed25519"
                          r"|keychain|1password|settings\.local|session|history|(^|/)state(/|$)|\.jsonl\b"
                          r"|[._](" + LOGIN_FILE + r"\b", re.I)
# A file that holds secrets by its own name, and a folder that does: a `!` line for one is flagged even when the same
# change adds the file. Any other file the change adds passes, whatever words its name holds (Calvin, 28 Dec 2026, on
# terminal-config#306: `!bin/history-check` had read as a secret path). A name counts when a store word is its last part
# before the extensions, so .git-credentials and application_default_credentials.json do (Codex, #36), and
# rotate-tokens.py does not: source, text and op:// pointer files (.op) name a store without being one.
# A shell's history file has `_` or `.` before the word; a tool has `-` (bin/cpu-history).
SECRET_STORE = r"credentials?|secrets?|tokens?|auth|cookies?|sessions?|passwords?)"
CODE = r"py|sh|bash|zsh|fish|js|mjs|cjs|ts|tsx|swift|go|rs|rb|md|op"
SECRET_FILE = re.compile(r"^\.env|\.(env|pem|key|p12|jsonl)$|^id_(rsa|ed25519)|settings\.local|(^|[._])history$"
                         r"|^\.?(" + SECRET_STORE + r"(\.\w+)?$"
                         r"|[._-](" + SECRET_STORE + r"(\.(?!(?:" + CODE + r")$)\w+)*$"
                         r"|^[._](" + LOGIN_FILE + r"$", re.I)
SECRET_FOLDER = re.compile(r"(^|[/._-])(credentials?|secrets?|tokens?|auth|cookies?|sessions?|history|state|keychains?)/", re.I)
SCRIPT_REF = re.compile(r"(?:\$HOME|\$\{HOME\}|~)/\.claude/([^\s'\"]+)")


def show(rev: str, path: str):
    """The file's text at rev, or None when it is absent there."""
    try:
        return git("show", f"{rev}:{path}")
    except RuntimeError:
        return None


@functools.lru_cache(maxsize=None)
def holds_secret(base: str, path: str) -> bool:
    return any(rx.search(show(rev, path) or "") for rev in (base, "HEAD") for _, rx in SECRETS)


def quiet(base: str, item: str, changed: list) -> str:
    """The item, without the changed line it quotes when that line's file holds a secret's shape before or after the
    change: CI prints it. The whole file counts, as a key's later lines and a token cut at 80 characters match no shape."""
    path = max((p for p in changed if item.startswith((p + ": ", p + " "))), key=len, default="")
    if path and holds_secret(base, path):
        return f"{path}: text not shown, as the file holds a secret's shape"
    return item


def claude_settings(text):
    """(deny rules, hook commands, statusLine command) of a Claude Code settings.json, or None if it is not one."""
    try:
        data = json.loads(text) if text is not None else None
    except ValueError:
        return "unreadable"
    if not isinstance(data, dict) or not ("permissions" in data or "hooks" in data):
        return None
    perms = data.get("permissions") if isinstance(data.get("permissions"), dict) else {}
    deny = {d for d in perms.get("deny") or [] if isinstance(d, str)}
    hooks = set()
    for event, groups in (data.get("hooks") or {}).items():
        for g in groups if isinstance(groups, list) else []:
            for h in (g.get("hooks") or []) if isinstance(g, dict) else []:
                if isinstance(h, dict):
                    hooks.add((event, g.get("matcher", ""), h.get("command") or json.dumps(h, sort_keys=True)))
    status = data.get("statusLine") if isinstance(data.get("statusLine"), dict) else {}
    return deny, hooks, status.get("command", "")


def guard_paths(commands) -> set:
    """Repo paths of the scripts the commands run. The settings file sits at the repo root, which is ~/.claude."""
    return {m.group(1) for c in commands for m in SCRIPT_REF.finditer(c or "")}


def own_new_file(ignore_file: str, rule: str, added: set) -> bool:
    """Does this `!` line name exactly one file that the change itself adds, and no store of secrets? A pattern that can
    match anything else (a wildcard, a folder, a bare name that matches at any depth) does not count."""
    pat = rule[1:]
    if "/" not in pat or pat.endswith("/") or re.search(r"[*?\[\\]", pat):
        return False
    folder = ignore_file.rpartition("/")[0]
    path = (folder + "/" if folder else "") + pat.lstrip("/")
    return path in added and not SECRET_FOLDER.search(path) and not SECRET_FILE.search(path.rsplit("/", 1)[-1])


def norm(name: str) -> str:
    return name.lower().replace("-", "_")


def config_safety(base: str, changed: list, block_unignore: bool = False) -> list:
    """[(rule, hits, reason)] for the config-safety rules, in order, fired or not."""
    out = []

    settings, guards = [], set()
    for path in sorted({p for p in changed if p.rsplit("/", 1)[-1] == "settings.json"}
                       | {p for p in ("settings.json",) if show(base, p) is not None}):
        before, after = claude_settings(show(base, path)), claude_settings(show("HEAD", path))
        for side in (before, after):
            if isinstance(side, tuple) and "/" not in path:
                guards |= guard_paths([c for _, _, c in side[1]] + [side[2]])
        if path not in changed or before == "unreadable":
            continue
        if before is None:
            if not isinstance(after, tuple):
                continue
            before = (set(), set(), "")
        if not isinstance(after, tuple):
            settings.append(f"{path} is no longer Claude Code settings")
            continue
        settings += [f"{path} deny rule lost: {d}" for d in sorted(before[0] - after[0])]
        settings += [f"{path} hook lost or changed: {e} {m!r}" for e, m, _ in sorted(before[1] - after[1])]
        settings += [f"{path} hook new: {e} {m!r}" for e, m, _ in sorted(after[1] - before[1])]
        if before[2] and before[2] != after[2]:
            settings.append(f"{path} statusLine command changed")
    out.append(("settings", settings, "settings.json weakened"))

    ignores, opened = [], []
    added = {p for p in git("diff", "--name-only", "-z", "--no-renames", "--diff-filter=A", base, "HEAD").split("\0") if p}
    for path in [p for p in changed if p.rsplit("/", 1)[-1] == ".gitignore"]:
        # --text --no-textconv: a PR's own .gitattributes (`.gitignore -diff`) must not turn the diff into "Binary
        # files differ" and hide every line from this rule. The same holds for the gate below.
        for line in git("--literal-pathspecs", "diff", "-U0", "--text", "--no-textconv", "--no-color", "--no-ext-diff",
                        base, "HEAD", "--",
                        path).split("\n"):
            if line.startswith(("+++", "---")) or not line[:1] in ("+", "-"):
                continue
            rule = line[1:].strip()
            if not rule or rule.startswith("#"):
                continue
            if line[0] == "+" and rule.startswith("!") and own_new_file(path, rule, added):
                continue
            if line[0] == "+" and rule.startswith("!") and (SECRET_WORDS.search(rule) or rule.endswith(("/**", "/*"))):
                (opened if block_unignore else ignores).append(f"{path} un-ignores {rule}")
            elif line[0] == "-" and not rule.startswith("!"):
                ignores.append(f"{path} drops the ignore {rule}")
    out.append(("gitignore", ignores, ".gitignore un-ignores"))
    if block_unignore:
        out.append(("unignore", opened, ".gitignore opens a secret path or a whole tree"))

    untested = []
    head_files = [p for p in git("ls-files", "-z").split("\0") if p]
    for g in sorted(guards & set(changed)):
        folder = g.rsplit("/", 1)[0] if "/" in g else ""
        stem = norm(g.rsplit("/", 1)[-1].rsplit(".", 1)[0])
        here = lambda p: (p.rsplit("/", 1)[0] if "/" in p else "") == folder and p.rsplit("/", 1)[-1].startswith("test")
        named = [p for p in head_files if here(p) and stem in norm(p.rsplit("/", 1)[-1])]
        if not any(p in changed for p in (named or [p for p in head_files + changed if here(p)])):
            untested.append(f"{g} (its test: {named[0] if named else 'any test file beside it'})")
    out.append(("guards", untested, "hook guard changed without its test"))

    gate_lines = []
    if "gate" in changed:
        for line in git("--literal-pathspecs", "diff", "-U0", "--text", "--no-textconv", "--no-color", "--no-ext-diff",
                        base, "HEAD", "--", "gate").split("\n"):
            if line.startswith("-") and not line.startswith("---"):
                gate_lines.append(f"gate: {line[1:].strip()[:80]}")
    out.append(("gatefile", gate_lines, "gate line removed or changed"))

    rules_files = [p for p in changed if p.rsplit("/", 1)[-1] in ("gate-rules.py", "gate-rules.sha256")]
    out.append(("rulesfile", rules_files, "gate rules or pin changed"))

    # A workflow file that holds the gate (./gate, the gate job or its check name) at the base fails closed: any line
    # changed in it that is not a comment or whitespace is hard, and so is the file deleted. Codex reviewed #832 five
    # rounds, each finding one more YAML shape that stops ./gate with its line untouched (if: false, a tags filter, a
    # quoted key, `exit 0` in its run block, defaults.run.shell, a bare `-` step); the orchestrator's root fix, 21 Dec
    # 2026, matches no shape. Edits to any other workflow file, and comment or whitespace edits here, stay advisory.
    lost, other = [], []
    for path in [p for p in changed if p.startswith(".github/workflows/")]:
        here = []
        if GATE_WORD.search(show(base, path) or ""):
            hunk, minus, plus = False, [], []
            for line in git("--literal-pathspecs", "diff", "-U0", "--text", "--no-textconv", "--no-color",
                            "--no-ext-diff", "--no-renames", base, "HEAD", "--", path).split("\n") + ["@@"]:
                if line.startswith("@@"):
                    here += [f"{path}: {'+ ' if sign == '+' else ''}{text.strip()[:80]}"
                             for sign, text in code_changes(minus, plus)]
                    hunk, minus, plus = True, [], []
                elif hunk and line.startswith("-"):
                    minus.append(line[1:])
                elif hunk and line.startswith("+"):
                    plus.append(line[1:])
        lost += here
        if not here:
            other.append(path)
    out.append(("workflows", lost, "CI workflow gate step removed or changed"))
    out.append(("workflows-edit", other, "CI workflow changed"))
    return out


# A file Python could import as a module: this interpreter's suffixes, and every platform's, since the judge's run
# and the file's maker need not share one.
MODULE_SUFFIXES = tuple({*importlib.machinery.all_suffixes(), ".py", ".pyw", ".pyc", ".so", ".pyd"})
JUDGE_RULES = ("gatefile", "rulesfile", "workflows")   # tags, not needs-calvin, under a trusted judge
# Codex review of claude-code-user-config#832 (P1): GATE_TRUSTED_JUDGE turns the judge hits into a `judge=` tag, but
# ./gate drops the tag and merge-green never reads it, so no caller enforces the two keys. Until one does, the switch
# fails closed: the judge rules print as without it. Flip this only in the PR that makes the merge path read the tag.
TWO_KEY_ENFORCED = False


def blob(rev: str, path: str):
    """The blob id of path at rev, or None when it is absent there."""
    try:
        return git("rev-parse", "--verify", "--quiet", f"{rev}:{path}").strip() or None
    except RuntimeError:
        return None


def trusted_judge(base: str):
    """(True, "") when GATE_TRUSTED_JUDGE=1 and the judge in the working tree is the base's own; (False, why) when
    the variable is set but the judge differs; (False, "") when it is not set."""
    if os.environ.get("GATE_TRUSTED_JUDGE") != "1":
        return False, ""
    top = git("rev-parse", "--show-toplevel").strip()
    me = os.path.realpath(__file__)
    rel = os.path.relpath(me, os.path.realpath(top))
    if rel.startswith(".." + os.sep) or rel == "..":
        return False, f"this rules file is outside the repository ({me})"
    folder = os.path.dirname(rel)
    # This file and its pin are named, so a deleted one counts too.
    paths = [rel, os.path.join(folder, "gate-rules.sha256"), "gate"]
    # Python puts this file's folder first on the import path, so a file the PR added beside it (an fnmatch.py, a
    # json/ package) would run inside the judge: what Python could import from there, untracked files included, must
    # be the base's too. That is a module file (source, bytecode or extension) or a folder, each with a name an import
    # can spell; a folder counts whole. Other files (a shell script, a test-gate-rules.py) cannot run in the judge,
    # so a PR that changes them keeps it (.github#24: here the rules sit in scripts/ beside other scripts).
    # A __pycache__ is skipped: Python loads a cached .pyc only for a source file beside it.
    importable = lambda name: name.split(".", 1)[0].isidentifier()
    for root, dirs, files in os.walk(os.path.join(top, folder)):
        if root == os.path.join(top, folder):
            dirs[:] = [d for d in dirs if importable(d) and "." not in d]
            files = [f for f in files if importable(f) and f.endswith(MODULE_SUFFIXES)]
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        paths += [os.path.relpath(os.path.join(root, f), top) for f in sorted(files)]
        paths += [os.path.relpath(os.path.join(root, d), top) for d in dirs if os.path.islink(os.path.join(root, d))]
    for path in paths:
        here = os.path.join(top, path)
        now = git("hash-object", "--no-filters", "--", here).strip() \
            if os.path.isfile(here) and not os.path.islink(here) else None if not os.path.lexists(here) else "other"
        if now != blob(base, path):
            return False, f"{path} is not the base's copy"
    return True, ""


def plain(text: str) -> str:
    """A reason as one line: a path with a newline or other control character in it must not start a line of its
    own, which ./gate could read as the last needs-calvin line. A space before `word=` prints as \\x20 too, so a
    path named `a review=x` cannot add a field to the last line: ./gate cuts the reason at the last " review=" and
    orch.py at the first, and both must land on the real one (.github#23)."""
    return re.sub(r"[\x00-\x1f\x7f]| (?=[\w-]+=)", lambda m: f"\\x{ord(m.group(0)):02x}", text)


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(errors="backslashreplace")   # such a path prints escaped, never as a crash (F7)
    sys.stderr.reconfigure(errors="backslashreplace")
    base, memory, block_unignore = None, [], False
    i = 0
    while i < len(argv):
        if argv[i] == "--block-unignore":
            block_unignore = True
            i += 1
            continue
        if argv[i] in ("--base", "--memory") and i + 1 < len(argv):
            if argv[i] == "--base":
                base = argv[i + 1]
            else:
                memory.append(argv[i + 1])
            i += 2
        else:
            print(f"gate-rules: unknown argument {argv[i]}\n" + __doc__.split("\n\n")[1], file=sys.stderr)
            return 2
    try:
        base = base or default_base()
        hits = rules(base, memory or DEFAULT_MEMORY, block_unignore)
    except (RuntimeError, ValueError) as e:
        print(f"needs-calvin=undecided review=not-asked\ngate-rules: {e}", file=sys.stderr)
        return 2
    try:
        trusted, refused = trusted_judge(base)
    except RuntimeError as e:
        trusted, refused = False, f"cannot compare the judge with the base: {e}"
    if trusted and not TWO_KEY_ENFORCED:
        trusted, refused = False, "nothing in the merge path enforces the two keys yet"
    if refused:
        print(f"gate-rules: trusted judge refused: {refused}; no judge= tag")
    judged = [h for h in hits if trusted and h[0] in JUDGE_RULES]
    hits = [h for h in hits if h not in judged]
    tag = f" judge={plain('; '.join(r for _, r in judged)) or 'none'}" if trusted else ""
    if trusted:
        print("gate-rules: trusted judge: the base's judge runs; gatefile, rulesfile and workflows print as tags")
    left = {h[0] for h in hits}
    hard = [h for h in hits if h[0] in HARD_RULES]
    fail = [h for h in hits if h[0] in FAIL_RULES]
    flags = [h for h in hits if h[0] not in HARD_RULES + FAIL_RULES]
    print(f"flags={plain('; '.join(r for _, r in flags)) or 'none'}")
    for rule, item in ITEMS:
        if rule in left and rule in HARD_RULES:
            print(plain(f"hard: {rule}: {item}"))
        elif rule in left and rule in FAIL_RULES:
            print(plain(f"blocked: {rule}: {item}"))
    if fail:
        print(plain("gate-rules: blocked: " + "; ".join(r for _, r in fail)) + " (fix the change; no approval clears it)")
    # No GitHub review is read. merge-green reads needs-calvin=: a for-his-eyes reason goes in his brief and blocks nothing.
    print(f"needs-calvin={plain('; '.join(r for _, r in hard)) or 'none'} review=not-asked{tag}")
    return 3 if fail else 1 if any(h[0] not in EYES_RULES for h in hard) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
