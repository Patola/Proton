#!/usr/bin/env python3
"""Maintain Proton Renegade: Valve's Proton plus the fixes listed in renegade/fixes.json.

The proton-renegade branch is a stack of commits on top of Valve's base branch:

    <base>  Valve's branch (fixes.json "base"), rebuilt by Valve with every release
    ...     Renegade's own commits and each fix's Proton-side commits
    <pin>   one commit that points the forked submodules (wine, vkd3d-proton, ...)
            at their own Renegade branches, regenerates README.md's fix list and
            records renegade/state.json

Commands:
    build   replay the stack onto a new base, optionally adding fixes, and re-pin
    notes   print the release notes for the current build
    push    push the forked submodule branches and the Proton branch

See renegade/README.md for the workflow.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

MANIFEST = "renegade/fixes.json"
STATE = "renegade/state.json"
PIN_TRAILER = "Renegade-Pin: yes"
README_BEGIN = "<!-- renegade-fixes:begin -->"
README_END = "<!-- renegade-fixes:end -->"


class Fail(Exception):
    pass


class Repo:
    def __init__(self, path):
        self.path = Path(path)

    def run(self, *args, env=None, stdin=None, check=True):
        full_env = dict(os.environ, **env) if env else None
        r = subprocess.run(["git", *args], cwd=self.path, env=full_env, input=stdin,
                           capture_output=True, text=True, encoding="utf-8")
        if check and r.returncode != 0:
            raise Fail(f"git {' '.join(args)} (in {self.path}) failed:\n"
                       f"{(r.stderr or r.stdout).strip()}")
        return r

    def out(self, *args, **kw):
        return self.run(*args, **kw).stdout.strip()

    def has_commit(self, rev):
        return self.run("cat-file", "-e", f"{rev}^{{commit}}", check=False).returncode == 0

    def ensure(self, sha, urls):
        """Make sure commit sha is present, fetching it by id from urls if needed."""
        if self.has_commit(sha):
            return
        for url in urls:
            if url and self.run("fetch", "--quiet", "--no-tags", url, sha,
                                check=False).returncode == 0 and self.has_commit(sha):
                return
        raise Fail(f"commit {sha} is not here and could not be fetched from {', '.join(u for u in urls if u)}")

    def entry(self, commit, path):
        """(mode, sha) of path in commit, or None."""
        line = self.out("ls-tree", commit, "--", path)
        if not line:
            return None
        mode, _type, sha = line.split("\t", 1)[0].split()
        return mode, sha

    def gitlink(self, commit, path):
        e = self.entry(commit, path)
        return e[1] if e and e[0] == "160000" else None

    def json_at(self, commit, path):
        r = self.run("show", f"{commit}:{path}", check=False)
        return json.loads(r.stdout) if r.returncode == 0 else None

    def subject(self, commit):
        return self.out("log", "-1", "--format=%s", commit)

    def message(self, commit):
        return self.run("log", "-1", "--format=%B", commit).stdout.rstrip("\n") + "\n"

    def is_pin(self, commit):
        return PIN_TRAILER in self.message(commit).splitlines()


# --- replaying commits without a work tree -------------------------------------------

TRAILER_RE = re.compile(r"^([A-Za-z0-9-]+: .*|\(cherry picked from commit [0-9a-f]+\))$")


def append_trailers(msg, lines):
    """Append lines to msg's trailer block, the way `git cherry-pick -x` does."""
    msg = msg.rstrip("\n")
    last_paragraph = msg.split("\n\n")[-1].splitlines()
    has_trailers = "\n\n" in msg and all(TRAILER_RE.match(l) for l in last_paragraph)
    return msg + ("\n" if has_trailers else "\n\n") + "\n".join(lines) + "\n"


def stripped_tree(repo, parent, commit):
    """commit's tree with its submodule pointer and .gitmodules changes undone.

    The pin commit owns those, so a fix replayed onto the stack never carries them."""
    stripped = []
    for line in repo.out("diff-tree", "-r", "--no-renames", parent, commit).splitlines():
        meta, path = line.split("\t", 1)
        old_mode, new_mode = meta[1:].split()[:2]
        if "160000" in (old_mode, new_mode) or path == ".gitmodules":
            stripped.append(path)
    if not stripped:
        return f"{commit}^{{tree}}", []
    with tempfile.TemporaryDirectory() as d:
        env = {"GIT_INDEX_FILE": os.path.join(d, "index")}
        repo.run("read-tree", commit, env=env)
        for path in stripped:
            old = repo.entry(parent, path)
            if old:
                repo.run("update-index", "--add", "--cacheinfo", f"{old[0]},{old[1]},{path}", env=env)
            else:
                repo.run("update-index", "--force-remove", "--", path, env=env)
        return repo.out("write-tree", env=env), stripped


class Conflict(Fail):
    pass


def replay(repo, onto, commit, record_origin=False):
    """Cherry-pick commit onto onto without touching any work tree.

    Returns (new commit or None if it changes nothing on onto, stripped paths).
    The author, dates and message are kept. With record_origin, the message
    gets the "(cherry picked from commit ...)" line `git cherry-pick -x` adds."""
    parents = repo.out("rev-list", "--parents", "-n1", commit).split()[1:]
    if len(parents) != 1:
        raise Fail(f"{commit[:12]} is a merge or a root commit; the Renegade stack must be linear")
    parent = parents[0]
    theirs, stripped = stripped_tree(repo, parent, commit)
    if parent == onto and not stripped and not record_origin:
        return commit, []           # already in place: keep it as it is
    r = repo.run("merge-tree", "--write-tree", f"--merge-base={parent}^{{tree}}",
                 f"{onto}^{{tree}}", theirs, check=False)
    if r.returncode == 1:
        raise Conflict(f"{commit[:12]} \"{repo.subject(commit)}\" does not apply on {onto[:12]} "
                       f"in {repo.path}:\n{r.stdout.strip()}")
    if r.returncode != 0:
        raise Fail(f"git merge-tree failed in {repo.path}:\n{r.stderr.strip()}")
    tree = r.stdout.split("\n", 1)[0].strip()
    if tree == repo.out("rev-parse", f"{onto}^{{tree}}"):
        return None, stripped
    name, email, date, committed = repo.out("log", "-1", "--format=%an%x00%ae%x00%ad%x00%cd",
                                            "--date=raw", commit).split("\0")
    msg = repo.message(commit)
    extra = []
    if record_origin:
        extra.append(f"(cherry picked from commit {repo.out('rev-parse', commit)})")
    if stripped:
        extra.append(f"Renegade-Moved-To-Pin: {', '.join(stripped)}")
    if extra:
        msg = append_trailers(msg, extra)
    # Keeping the commit date too makes a rebuild with the same inputs give the same commits.
    env = {"GIT_AUTHOR_NAME": name, "GIT_AUTHOR_EMAIL": email, "GIT_AUTHOR_DATE": date,
           "GIT_COMMITTER_DATE": committed}
    return repo.out("commit-tree", tree, "-p", onto, "-F", "-", env=env, stdin=msg), stripped


# --- submodule forks ----------------------------------------------------------------

def resolve_url(base_url, url):
    """Resolve a relative submodule URL (../wine) against the superproject's URL."""
    if not url.startswith(("./", "../")):
        return url
    parts = base_url.rstrip("/").removesuffix(".git").split("/")
    for piece in url.split("/"):
        if piece == "..":
            parts.pop()
        elif piece != ".":
            parts.append(piece)
    return "/".join(parts)


def gitmodules(repo, commit):
    """{path: (name, url)} from commit's .gitmodules."""
    text = repo.run("show", f"{commit}:.gitmodules").stdout
    with tempfile.NamedTemporaryFile("w", suffix=".gitmodules", delete=False) as f:
        f.write(text)
    try:
        lines = repo.out("config", "-f", f.name, "--get-regexp", r"^submodule\..*\.(path|url)$").splitlines()
    finally:
        os.unlink(f.name)
    by_name = {}
    for line in lines:
        key, value = line.split(" ", 1)
        name, attr = key[len("submodule."):].rsplit(".", 1)
        by_name.setdefault(name, {})[attr] = value
    return {v["path"]: (name, v.get("url", "")) for name, v in by_name.items() if "path" in v}


def open_cache(top, cache_root, path, upstream_url):
    """A bare repository for submodule path, holding its Renegade stack."""
    d = cache_root / (path.replace("/", "_") + ".git")
    if not d.exists():
        common = (top.path / top.out("rev-parse", "--git-common-dir")).resolve()
        local = common / "modules" / path
        source = str(local) if (local / "HEAD").exists() else upstream_url
        print(f"  creating cache {d} from {source}")
        d.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", "--bare", "--quiet", source, str(d)], check=True)
    return Repo(d)


# --- the build ------------------------------------------------------------------------

def toplevel():
    return Repo(subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True,
                               text=True, check=True).stdout.strip())


def cache_dir(top, args):
    if args.cache:
        return Path(args.cache)
    return (top.path / top.out("rev-parse", "--git-common-dir")).resolve() / "renegade"


def fetch_base(top, manifest, ref):
    if ref:
        return top.out("rev-parse", "--verify", f"{ref}^{{commit}}")
    base = manifest["base"]
    print(f"Fetching {base['url']} {base['branch']}")
    top.run("fetch", "--quiet", "--no-tags", base["url"], base["branch"])
    return top.out("rev-parse", "FETCH_HEAD^{commit}")


def cmd_build(args):
    top = toplevel()
    head = top.out("rev-parse", "HEAD")
    manifest = top.json_at(head, MANIFEST)
    if manifest is None:
        raise Fail(f"{MANIFEST} is not committed at HEAD")
    fixes = {f["id"]: f for f in manifest["fixes"]}
    state = top.json_at(head, STATE)
    new_base = fetch_base(top, manifest, args.base)

    if state:
        old_base = state["base"]["commit"]
        top.ensure(old_base, [state["base"]["url"]])
    elif args.base:
        old_base = new_base
    else:
        raise Fail("no renegade/state.json at HEAD: for the first build, pass --base with the "
                   "commit the Renegade commits sit on")
    if top.run("merge-base", "--is-ancestor", old_base, head, check=False).returncode != 0:
        raise Fail(f"HEAD does not contain its recorded base {old_base[:12]}")
    if top.out("rev-list", "--merges", f"{old_base}..{head}"):
        raise Fail("the stack has merge commits; it must be linear")

    applied = list(state["fixes"]) if state else []
    for fid in args.add:
        if fid not in fixes:
            raise Fail(f"no fix '{fid}' in {MANIFEST}")
        if fid in applied:
            raise Fail(f"fix '{fid}' is already in the build")
    for fid in args.remove:
        if fid not in applied or fid not in fixes:
            raise Fail(f"fix '{fid}' is not in the build")
    applied = [fid for fid in applied if fid not in args.remove]
    # Commits replayed from a removed fix carry its source commit in their -x line.
    removed_origins = [f"(cherry picked from commit {item['commit']})" for fid in args.remove
                       for items in fixes[fid]["commits"].values() for item in items]

    def removed(repo, c):
        msg = repo.message(c)
        return any(origin in msg for origin in removed_origins)

    print(f"Base: {new_base[:12]} {top.subject(new_base)}")
    if new_base != old_base:
        print(f"  (was {old_base[:12]} {top.subject(old_base)})")

    # 1. The Proton stack, without the old pin commit(s).
    tip = new_base
    stack = top.out("rev-list", "--reverse", f"{old_base}..{head}").split()
    for c in stack:
        if top.is_pin(c):
            continue
        if removed(top, c):
            print(f"  removed: {c[:12]} {top.subject(c)}")
            continue
        new, _ = replay(top, tip, c)
        if new is None:
            print(f"  dropped (already in base): {c[:12]} {top.subject(c)}")
        else:
            tip = new
    for fid in args.add:
        for item in fixes[fid]["commits"].get("proton", []):
            top.ensure(item["commit"], [item.get("repo")])
            new, stripped = replay(top, tip, item["commit"], record_origin=True)
            note = f" (moved to the pin: {', '.join(stripped)})" if stripped else ""
            if new is None:
                print(f"  {fid}: nothing left to apply from {item['commit'][:12]}{note}")
            else:
                print(f"  {fid}: {item['commit'][:12]} -> {new[:12]} {top.subject(new)}{note}")
                tip = new
        applied.append(fid)

    # 2. The forked submodules' stacks.
    modules = gitmodules(top, new_base)
    cache_root = cache_dir(top, args)
    subs = {}
    for path, fork_url in manifest["forks"].items():
        if path not in modules:
            raise Fail(f"fork '{path}' is not a submodule in the base")
        old = (state or {}).get("submodules", {}).get(path)
        added = [item for fid in args.add for item in fixes[fid]["commits"].get(path, [])]
        if not old and not added:
            continue
        upstream_url = resolve_url(manifest["base"]["url"], modules[path][1])
        repo = open_cache(top, cache_root, path, upstream_url)
        new_up = top.gitlink(new_base, path)
        repo.ensure(new_up, [upstream_url, fork_url])
        sub_tip = new_up
        carried = []
        if old:
            repo.ensure(old["renegade"], [fork_url])
            carried = repo.out("rev-list", "--reverse", f"{old['upstream']}..{old['renegade']}").split()
        for c in carried:
            if removed(repo, c):
                print(f"  {path}: removed: {c[:12]} {repo.subject(c)}")
                continue
            new, _ = replay(repo, sub_tip, c)
            if new is None:
                print(f"  {path}: dropped (already upstream): {c[:12]} {repo.subject(c)}")
            else:
                sub_tip = new
        for item in added:
            repo.ensure(item["commit"], [item.get("repo"), fork_url])
            new, _ = replay(repo, sub_tip, item["commit"], record_origin=True)
            if new is None:
                print(f"  {path}: already upstream: {item['commit'][:12]} {repo.subject(item['commit'])}")
            else:
                print(f"  {path}: {item['commit'][:12]} -> {new[:12]} {repo.subject(new)}")
                sub_tip = new
        if sub_tip != new_up:
            repo.run("update-ref", f"refs/renegade/{sub_tip}", sub_tip)   # keeps every build reachable
            count = len(repo.out("rev-list", f"{new_up}..{sub_tip}").split())
            subs[path] = {"fork": fork_url, "upstream": new_up, "renegade": sub_tip, "commits": count,
                          "name": modules[path][0]}
            print(f"  {path}: {fork_url} {manifest['branch']} = upstream {new_up[:12]} + {count} commit(s)")
        else:
            print(f"  {path}: nothing left on top of upstream, back to {upstream_url}")

    # 3. The pin commit.
    new_state = {
        "base": {"url": manifest["base"]["url"], "branch": manifest["base"]["branch"],
                 "commit": new_base, "subject": top.subject(new_base)},
        "fixes": applied,
        "submodules": {p: {k: v for k, v in s.items() if k != "name"} for p, s in subs.items()},
    }
    pin = make_pin(top, tip, manifest, new_state, subs, args.trailer)
    print(f"Pin: {pin[:12]}")

    # 4. Move the branch.
    current = top.run("symbolic-ref", "--quiet", "--short", "HEAD", check=False).stdout.strip()
    target = args.branch or current
    if not target:
        raise Fail(f"detached HEAD: pass --branch; the new build is {pin}")
    before = top.run("rev-parse", "--verify", "--quiet", f"refs/heads/{target}", check=False).stdout.strip()
    if target == current:
        if top.out("status", "--porcelain", "--untracked-files=no"):
            raise Fail(f"the work tree has changes; not moving {target}. The new build is {pin}")
        top.run("reset", "--quiet", "--keep", pin)
        undo = f"git reset --keep {before[:12]}"
    else:
        top.run("branch", "--force", target, pin)
        undo = f"git branch --force {target} {before[:12]}" if before else f"git branch -D {target}"
    print(f"{target}: {before[:12] or '(new)'} -> {pin[:12]}  (undo: {undo})")


def make_pin(top, onto, manifest, state, subs, trailers):
    with tempfile.TemporaryDirectory() as d:
        env = {"GIT_INDEX_FILE": os.path.join(d, "index")}
        top.run("read-tree", onto, env=env)

        def put(path, content, mode="100644"):
            blob = top.out("hash-object", "-w", "--stdin", stdin=content)
            top.run("update-index", "--add", "--cacheinfo", f"{mode},{blob},{path}", env=env)

        if subs:
            gm = Path(d) / "gitmodules"
            gm.write_text(top.run("show", f"{onto}:.gitmodules").stdout, encoding="utf-8")
            for path, s in subs.items():
                top.run("config", "-f", str(gm), f"submodule.{s['name']}.url", s["fork"])
                top.run("update-index", "--add", "--cacheinfo", f"160000,{s['renegade']},{path}", env=env)
            put(".gitmodules", gm.read_text(encoding="utf-8"))
        put(STATE, json.dumps(state, indent=2, ensure_ascii=False) + "\n")
        readme = top.run("show", f"{onto}:README.md", check=False).stdout
        if README_BEGIN in readme and README_END in readme:
            head, rest = readme.split(README_BEGIN, 1)
            _, tail = rest.split(README_END, 1)
            listing = render_fixes(manifest, state, link_base=None, headings="###")
            in_progress = render_in_progress(manifest, state, link_base=None)
            if in_progress:
                listing += ("\n\n### In progress (not fixed yet)\n\n"
                            "This build also carries unfinished work on these games: each says how far it works.\n\n"
                            + in_progress)
            put("README.md", f"{head}{README_BEGIN}\n{listing}\n{README_END}{tail}")
        tree = top.out("write-tree", env=env)

    lines = [f"Proton Renegade: pin on {state['base']['branch']} {state['base']['commit'][:12]}", "",
             f"Base: {state['base']['subject']}",
             f"Fixes: {', '.join(state['fixes']) or 'none'}"]
    for path, s in subs.items():
        lines.append(f"{path}: {s['fork']} {manifest['branch']} {s['renegade'][:12]} = "
                     f"upstream {s['upstream'][:12]} + {s['commits']} commit(s)")
    lines += ["", PIN_TRAILER, *trailers]
    return top.out("commit-tree", tree, "-p", onto, "-F", "-", stdin="\n".join(lines) + "\n")


# --- notes ------------------------------------------------------------------------------

def version_of(state):
    m = re.search(r"-(\d+\.\d+)-\d+-(\d{8})-", state["base"]["subject"])
    return f"{m.group(1)}-{m.group(2)}" if m else state["base"]["commit"][:8]


def absolute_links(text, link_base):
    if not link_base:
        return text
    return re.sub(r"\]\((?!https?://|#)([^)]+)\)", lambda m: f"]({link_base}/{m.group(1)})", text)


def fix_branch_link(manifest, f):
    """Where a fix's code lives: its game branch, in each fork it changes if any. A component of
    several submodules is written as a comma-separated list ("wine, dxvk")."""
    repo = manifest["repository"]
    forks = [manifest["forks"][c] for c in (c.strip() for c in f["component"].split(","))
             if c in manifest["forks"]]
    where = f"[`{f['branch']}`]({repo}/tree/{f['branch']})"
    if forks:
        places = " and ".join(f"[`{f['branch']}`]({fork}/tree/{f['branch']}) in "
                              f"{fork.split('github.com/')[-1]}" for fork in forks)
        where = f"{places}, used by the Proton branch {where}"
    return where


def render_in_progress(manifest, state, link_base):
    """The fixes built in while they are still being worked on: they do not fix their game yet."""
    fixes = [f for f in manifest["fixes"] if f["id"] in state["fixes"] and f.get("in_progress")]
    out = []
    for f in fixes:
        links = []
        if f.get("steam_appid"):
            links.append(f"[Steam {f['steam_appid']}](https://store.steampowered.com/app/{f['steam_appid']}/)")
        if f.get("valve_report"):
            url = f["valve_report"]["url"]
            label = re.sub(r"^https://github\.com/([^/]+/[^/]+)/(issues|pull)/(\d+).*", r"\1#\3", url)
            links.append(f"Valve's report [{label}]({url})")
        out.append(f"- **{f['game']}** ({', '.join(links)}): {f['progress']} "
                   f"In `{f['component']}`: branch {fix_branch_link(manifest, f)}.")
    return absolute_links("\n".join(out), link_base)


def render_fixes(manifest, state, link_base, headings):
    """The table and per-game sections for README.md or the release notes."""
    fixes = [f for f in manifest["fixes"] if f["id"] in state["fixes"] and not f.get("in_progress")]
    repo = manifest["repository"]
    if not fixes:
        return "No fixes yet."
    out = ["| Game or mod | Type | Valve's report | Why it is here |", "|---|---|---|---|"]
    for f in fixes:
        report = f["valve_report"]["url"] if f.get("valve_report") else None
        number = f"[#{report.rstrip('/').rsplit('/', 1)[1]}]({report})" if report else "none"
        anchor = re.sub(r"[^a-z0-9 -]", "", f["game"].lower()).replace(" ", "-")
        guide = f" · [setup guide]({f['guide']})" if f.get("guide") else ""
        out.append(f"| [{f['game']}](#{anchor}){guide} | {f['kind']} | {number} | {f['reason']} |")
    for f in fixes:
        out += ["", f"{headings} {f['game']}", ""]
        links = []
        if f.get("steam_appid"):
            links.append(f"[Steam {f['steam_appid']}](https://store.steampowered.com/app/{f['steam_appid']}/)")
        if f.get("mod_url"):
            links.append(f"[the mod]({f['mod_url']})")
        if f.get("guide"):
            links.append(f"**[setup guide]({f['guide']})**")
        if f.get("video"):
            links.append(f"[{f['video']['label']}]({f['video']['url']})")
        if links:
            out += [" · ".join(links), ""]
        out.append(f"- **Problem with Valve's Proton:** {f['problem']}")
        out.append(f"- **Cause:** {f['cause']}")
        out.append(f"- **Fix:** {f['fix']} In `{f['component']}`: branch {fix_branch_link(manifest, f)}.")
        if f.get("valve_report"):
            url = f["valve_report"]["url"]
            label = re.sub(r"^https://github\.com/([^/]+/[^/]+)/(issues|pull)/(\d+).*", r"\1#\3", url)
            note = f" {f['valve_report']['note']}" if f["valve_report"].get("note") else ""
            out.append(f"- **Valve's report:** [{label}]({url}).{note}")
        out.append(f"- **Why it is here:** {f['why']}")
        if f.get("usage"):
            out.append(f"- **How to use it:** {f['usage']}")
        if f.get("other_games"):
            out.append(f"- **Other games:** {f['other_games']}")
        out.append(f"- **Credit:** {f['credit']}")
        out.append("- **Tested:**")
        for t in f.get("tested", []):
            build = f"[{t['in']}]({t['url']})" if t.get("url") else f"`{t['in']}`"
            out.append(f"  - in {build}: {t['text']}")
    return absolute_links("\n".join(out), link_base)


def cmd_notes(args):
    top = toplevel()
    rev = args.rev
    state = top.json_at(rev, STATE)
    if not state:
        raise Fail(f"no {STATE} at {rev}: build first")
    manifest = top.json_at(rev, MANIFEST)
    tag = args.tag or f"proton-renegade-{version_of(state)}"
    repo = manifest["repository"]
    base = state["base"]
    base_link = f"{base['url']}/commit/{base['commit']}"
    out = [f"Unofficial build of Valve's Proton with fixes Valve's Proton does not carry. "
           f"Based on {manifest['base']['label']} `{base['subject']}` "
           f"([{base['commit'][:8]}]({base_link})).",
           "",
           f"> This is not a Valve release. Please report problems with this build at "
           f"{repo}/issues, not on Valve's issue tracker.",
           "", "## Fixed in this build", "",
           render_fixes(manifest, state, link_base=f"{repo}/blob/{tag}", headings="###")]
    in_progress = render_in_progress(manifest, state, link_base=f"{repo}/blob/{tag}")
    if in_progress:
        out += ["", "## Work in progress", "",
                "This build also carries unfinished work on these games: each says how far it works.", "",
                in_progress]
    out += ["", "## Installation", "",
           f"1. Download `{tag}.tar.xz` and, to check it, `{tag}.sha512sum`:",
           "   ```bash", f"   sha512sum -c {tag}.sha512sum", "   ```",
           "2. Extract it into Steam's `compatibilitytools.d` folder:",
           "   ```bash", "   mkdir -p ~/.steam/root/compatibilitytools.d",
           f"   tar -xf {tag}.tar.xz -C ~/.steam/root/compatibilitytools.d/", "   ```",
           "   For Flatpak Steam, use `~/.var/app/com.valvesoftware.Steam/data/Steam/compatibilitytools.d/`.",
           "3. Restart Steam completely.",
           f"4. In the game's **Properties → Compatibility**, tick \"Force the use of a specific Steam Play "
           f"compatibility tool\" and choose **{tag}**.",
           "5. Check the game's section above for anything else it needs.",
           "", "## Sources", "",
           f"- Proton: tag [`{tag}`]({repo}/tree/{tag}), branch `{manifest['branch']}`, "
           f"on top of [{base['commit'][:12]}]({base_link})."]
    for path, s in state["submodules"].items():
        out.append(f"- {path}: [{s['renegade'][:12]}]({s['fork']}/commits/{s['renegade']}) in {s['fork']}, "
                   f"which is upstream `{s['upstream'][:12]}` plus {s['commits']} commit(s).")
    out += ["", "Every fix keeps its original author; commits taken from elsewhere say where they came from "
            "with a `(cherry picked from commit ...)` line. Fixes written with an LLM say so in their "
            "commits and above."]
    assets = [a for f in manifest["fixes"] if f["id"] in state["fixes"] for a in f.get("assets", [])]
    if assets:
        out += ["", f"<!-- attach: {' '.join(assets)} -->"]
    print("\n".join(out))


# --- push -------------------------------------------------------------------------------

def cmd_push(args):
    top = toplevel()
    head = top.out("rev-parse", "HEAD")
    if not top.is_pin(head):
        raise Fail("HEAD is not a Renegade pin commit: build first")
    state = top.json_at(head, STATE)
    manifest = top.json_at(head, MANIFEST)
    cache_root = cache_dir(top, args)
    dry = ["--dry-run"] if args.dry_run else []
    for path, s in state["submodules"].items():
        repo = Repo(cache_root / (path.replace("/", "_") + ".git"))
        refs = [f"+{s['renegade']}:refs/heads/{manifest['branch']}"]
        if args.tag:
            refs.append(f"{s['renegade']}:refs/tags/{args.tag}")
        print(f"{path}: pushing {s['renegade'][:12]} to {s['fork']}")
        r = repo.run("push", *dry, s["fork"], *refs, check=False)
        print((r.stderr or r.stdout).strip())
        if r.returncode:
            raise Fail(f"push to {s['fork']} failed")
    refs = [f"+{head}:refs/heads/{manifest['branch']}"]
    if args.tag:
        refs.append(f"{head}:refs/tags/{args.tag}")
    remote = args.remote or manifest["repository"]
    print(f"Proton: pushing {head[:12]} to {remote}")
    r = top.run("push", *dry, remote, *refs, check=False)
    print((r.stderr or r.stdout).strip())
    if r.returncode:
        raise Fail(f"push to {remote} failed")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)

    b = sub.add_parser("build", help="replay the stack onto a new base and re-pin the submodules")
    b.add_argument("--base", help="base commit or ref to build on (default: fetch the base branch "
                                  "named in fixes.json)")
    b.add_argument("--add", action="append", default=[], metavar="ID",
                   help="also apply this fix from fixes.json (repeatable)")
    b.add_argument("--remove", action="append", default=[], metavar="ID",
                   help="take this fix out of the build, e.g. once Valve fixed the game (repeatable)")
    b.add_argument("--branch", help="branch to move to the new build (default: the current one)")
    b.add_argument("--trailer", action="append", default=[], help="extra trailer line for the pin commit")
    b.add_argument("--cache", help="where the submodule stacks are kept (default: <git dir>/renegade)")
    b.set_defaults(func=cmd_build)

    n = sub.add_parser("notes", help="print release notes for a build")
    n.add_argument("--rev", default="HEAD", help="the pin commit (default: HEAD)")
    n.add_argument("--tag", help="release tag (default: proton-renegade-<version>-<date>)")
    n.set_defaults(func=cmd_notes)

    u = sub.add_parser("push", help="push the submodule stacks and the Proton branch (force)")
    u.add_argument("--tag", help="also push this tag to the Proton repository and to each fork")
    u.add_argument("--remote", help="Proton remote (default: the repository in fixes.json)")
    u.add_argument("--dry-run", action="store_true")
    u.add_argument("--cache", help="as for build")
    u.set_defaults(func=cmd_push)

    args = p.parse_args()
    try:
        args.func(args)
    except Fail as e:
        print(f"renegade: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
