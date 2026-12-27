#!/usr/bin/env python3
"""Runs the Rust and the Blood binary on the same inputs and reports every difference.

usage: differential.py RUST_BINARY BLOOD_BINARY [--cases N] [--seed N] [--show N]

Some wording may differ: help pages, completions, refused command lines, and errors that come from a library (JSON,
TOML, files, connections, redirects). For those only the text is ignored; type, exit code, requests and files must
still match. Every command and option that Rust offers must also be offered by Blood.

Each case runs in a new home and working directory, against a local mock server. git, gh and the
browser opener are stubs, so no case starts a real program or leaves this computer.
"""
import argparse, collections, http.server, json, os, random, re, shutil, subprocess, sys, tempfile, threading

STUBS = {
    "git": 'if [ "$1" = branch ]; then echo "${STUB_BRANCH-me/eng-77-thing}"; else printf "a1b2\\tFirst change\\nc3d4\\tSecond, change"; fi',
    "gh": 'echo "gh $*"',
    "open": 'echo "open $*"',
    "xdg-open": 'echo "open $*"',
}
KEY = "lin_api_differential"
SIGNATURE = "signed-upload-secret"
# Library errors whose wording is known to differ.
WORDING = re.compile(r"(invalid --variables-json: |cannot parse config |connection failure: |HTTP 200: |No such file or directory|Not a directory|File exists|paginated response |Connection refused|bad uri: |invalid URL|HTTP 301: )")
# A command line that the argument parser refuses, or a help page.
REFUSED = re.compile(r"^error\[type=usage, code=2\]: (error: |unexpected argument ')")
USAGE = re.compile(r"^Usage: (magi-linear-axi(?: [a-z][a-z-]*)*)", re.M)
SHELLS = ("bash", "fish", "zsh")


class Mock(http.server.ThreadingHTTPServer):
    daemon_threads = True
    replies = []
    seen = []


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def reply(self):
        size = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(size)
        names = ("Authorization", "Content-Type", "Content-Length", "X-Upload")
        self.server.seen.append((self.command, self.path, {n: self.headers.get(n) for n in names}, body.decode("utf-8", "replace")))
        at = len(self.server.seen) - 1
        replies = self.server.replies
        status, content = replies[min(at, len(replies) - 1)]
        data = content.encode() if isinstance(content, str) else content
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(data)
        self.close_connection = True

    do_POST = do_PUT = do_GET = reply

    def log_message(self, *_):
        pass


def tree(root):
    out = {}
    for base, _, names in os.walk(root):
        for name in names:
            path = os.path.join(base, name)
            with open(path, "rb") as f:
                out[os.path.relpath(path, root)] = f.read().decode("utf-8", "replace")
    return out


class Lab:
    def __init__(self, rust, blood):
        self.root = os.path.realpath(tempfile.mkdtemp(prefix="axi-diff-"))
        self.bins = {}
        for name, source in (("rust_", rust), ("blood", blood)):
            os.makedirs(os.path.join(self.root, name))
            self.bins[name] = os.path.join(self.root, name, "magi-linear-axi")
            shutil.copy(source, self.bins[name])
        self.stubs = os.path.join(self.root, "stubs")
        os.makedirs(self.stubs)
        for name, body in STUBS.items():
            path = os.path.join(self.stubs, name)
            with open(path, "w") as f:
                f.write("#!/bin/sh\n" + body + "\n")
            os.chmod(path, 0o755)
        self.server = Mock(("127.0.0.1", 0), Handler)
        self.url = "http://127.0.0.1:%d/graphql" % self.server.server_port
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def run_one(self, name, case):
        home, cwd = os.path.join(self.root, "home"), os.path.join(self.root, "cwd")
        for path in (home, cwd):
            shutil.rmtree(path, ignore_errors=True)
            os.makedirs(path)
        for path, content in {"note.md": "From a file\n", "data.bin": "\0\1binary", **case.get("files", {})}.items():
            full = os.path.join(home if path.startswith("~/") else cwd, path[2:] if path.startswith("~/") else path)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w") as f:
                f.write(content)
        env = {"HOME": home, "PATH": self.stubs + ":/bin", "LINEAR_API_KEY": KEY, "LINEAR_API_URL": self.url}
        for key, value in case.get("env", {}).items():
            if value is None:
                env.pop(key, None)
            else:
                env[key] = value
        self.server.replies = [(s, b.replace("@URL@", self.url) if isinstance(b, str) else b) for s, b in case.get("replies", [(200, '{"data":{"ok":true}}')])]
        self.server.seen = []
        args = [a.replace("@URL@", self.url) for a in case["args"]]
        try:
            done = subprocess.run([self.bins[name]] + args, input=case.get("stdin", "").encode(), capture_output=True, cwd=cwd, env=env, timeout=20)
            result = {"exit": done.returncode, "stdout": done.stdout.decode("utf-8", "replace"), "stderr": done.stderr.decode("utf-8", "replace")}
        except subprocess.TimeoutExpired:
            result = {"exit": "timeout", "stdout": "", "stderr": ""}
        result.update(requests=self.server.seen, home=tree(home), cwd=tree(cwd))
        return json.loads(json.dumps(result).replace(os.path.join(self.root, name), "@BIN@"))

    known_count = 0

    @staticmethod
    def known(args, a, b):
        """The parser differences that are intended; blood/README.md lists them."""
        refused_a, refused_b = (r["exit"] == 2 and REFUSED.search(r["stderr"]) for r in (a, b))
        if refused_a and not refused_b:
            # Blood accepts a repeated flag, and shows help even when another argument is wrong.
            asks_help = b["exit"] == 0 and not b["requests"] and {"-h", "--help", "-V", "--version"} & set(args)
            return bool(asks_help or re.search(r"the argument '--[a-z-]+' cannot be used multiple times", a["stderr"]))
        if refused_b and not refused_a:
            # Rust accepts a global option once before and once after a subcommand, `-h=x`, and an unused --limit with --web or --app.
            opens = {"-w", "--web", "-a", "--app"} & set(args)
            return bool(re.search(r"'--(format|endpoint|workspace) <[A-Z]+>' cannot be used multiple times", b["stderr"])
                        or opens and "'--limit <LIMIT>' requires '--fields" in b["stderr"]
                        or any(re.match(r"-[hV]=", w) for w in args))
        # Rust asks for no issues at all when `issue` has no subcommand.
        wanted = [q[3].get("variables", {}) if isinstance(q[3], dict) else {} for q in a["requests"][:1] + b["requests"][:1]]
        return "list" not in args and len(wanted) == 2 and "issue" in args and [v.get("first") for v in wanted] == [0, 50] and "0" not in args

    def compare(self, case):
        a, b = self.run_one("rust_", case), self.run_one("blood", case)
        leaks = [s for s in (KEY, SIGNATURE) if s in b["stdout"] + b["stderr"] + json.dumps([b["home"], b["cwd"]])]
        for r in (a, b):
            r["requests"] = [q[:3] + [json.loads(q[3])] if q[3].startswith("{") else q for q in r["requests"]]
        if self.known(case["args"], a, b):
            self.known_count += 1
            b = dict(a)
        if a["exit"] == b["exit"] == 2 and all(REFUSED.search(r["stderr"]) for r in (a, b)):
            for r in (a, b):
                r["stdout"], r["stderr"] = r["stdout"][:12], ""
        if a["exit"] == b["exit"] != 0 and all(WORDING.search(r["stderr"]) for r in (a, b)):
            for r in (a, b):
                kind = re.search(r"error\[type=(\w+), code=(\d)\]", r["stderr"])
                r["stdout"], r["stderr"] = r["stdout"][:12], [r["stderr"].count("retrying"), kind.groups()]
        if a["exit"] == b["exit"] == 0 and all(USAGE.search(r["stdout"]) for r in (a, b)):
            for r in (a, b):
                r["stdout"] = USAGE.search(r["stdout"]).group(1)
        if case.get("number_text"):
            for r in (a, b):
                r["requests"] = [request[3] for request in r["requests"]]
        if case.get("other_error") and a["exit"] == b["exit"] != 0:
            for r in (a, b):
                r["stdout"] = r["stderr"] = ""
        for r in (a, b):
            path = ".codex/config.toml"
            if case.get("toml_layout") and path in r["home"]:
                r["home"][path] = sorted(l for l in r["home"][path].splitlines() if l and not l.startswith("#"))
        found = {k: (a[k], b[k]) for k in a if a[k] != b[k]}
        if leaks:
            found["LEAK"] = ("", leaks)
        return found


def commands(binary):
    """Every command path with the words its help page offers."""
    out = []

    def walk(path):
        text = subprocess.run([binary] + path + ["--help"], capture_output=True, text=True, env={}).stdout
        part, subs, options = "", [], []
        for line in text.splitlines():
            if line.endswith(":") and not line.startswith(" "):
                part = line
            elif part == "Commands:" and line.startswith("  "):
                subs.append(line.split()[0].rstrip(","))
            elif part in ("Options:", "Global Options:") and line.lstrip().startswith("-"):
                words = line.replace(",", " ").split()
                names = [w for w in words if w.startswith("-") and len(w) > 1]
                options.append((names, any(w.startswith("<") for w in words)))
        out.append((path, subs, options))
        for s in subs:
            walk(path + [s])

    walk([])
    return out


def not_offered(rust, blood):
    """Commands and options of the Rust table that the Blood table does not have."""
    offers = {tuple(path): (set(subs), {(n, takes) for names, takes in options for n in names}) for path, subs, options in blood}
    for path, subs, options in rust:
        words, spellings = offers.get(tuple(path), (set(), set()))
        yield from (" ".join(path + [s]) for s in subs if s not in words)
        yield from (" ".join(path + [n]) for names, takes in options for n in names if (n, takes) not in spellings)


VALUES = ["", "x", "ENG-1", "eng-12", "5", "0", "-3", "+7", "4294967296", "abc", "1.5", "json", "toon", "compact", "a=b", 'k={"a":[1,2.50]}', "note.md", "missing.md", "blocks", "related", "duplicate", "2026-01-31", "onTrack", "sub/dir", "query { viewer { id } }", '{"n":1}', "[1]", "é ü 漢", "two words", "--", "-", "-x", "--bogus", "--limt", "--formt", "--fied"]


def random_args(rng, table):
    path, subs, options = rng.choice(table)
    args = list(path)
    if subs and rng.random() < 0.3:
        word = rng.choice(subs)
        at = rng.randrange(len(word))
        args.append(rng.choice([word[:at] + word[at + 1:], word + "s", word[:at] + "z" + word[at:]]))
    for _ in range(rng.choice([0, 1, 1, 2, 2, 3, 4, 6])):
        roll = rng.random()
        if roll < 0.62:
            names, takes = rng.choice(options)
            if names[-1] in ("--help", "--version") and rng.random() < 0.8:
                continue
            name = rng.choice(names)
            if rng.random() < 0.06 and len(name) > 4:
                at = rng.randrange(2, len(name))
                name = name[:at] + name[at + 1:]
            if not takes:
                args.append(name if rng.random() < 0.95 else name + "=1")
            elif rng.random() < 0.3:
                args.append(name + ("=" if name.startswith("--") else rng.choice(["", "="])) + rng.choice(VALUES))
            else:
                args.append(name)
                if rng.random() < 0.93:
                    args.append({"--format": rng.choice(["json", "toon"]), "--limit": rng.choice(["5", "0", "x"]), "--fields": "compact", "--endpoint": "@URL@"}.get(name) if rng.random() < 0.7 and name in ("--format", "--limit", "--fields", "--endpoint") else rng.choice(VALUES))
        elif roll < 0.95:
            args.append(rng.choice(VALUES))
        else:
            args.insert(rng.randrange(len(args) + 1), rng.choice(["--full", "--format=json", "--format", "--"]))
    return args


def random_json(rng, depth=0):
    roll = rng.random()
    if depth > 3 or roll < 0.55:
        return rng.choice([
            None, True, False, 0, -1, 42, 1.5, -0.0, 1e21, 1e-7, 123456789012345678, 18446744073709551615, 0.1, 100.0, 1e16, 5e-324, 2.5e20,
            "", "plain", "two words", " lead", "trail ", "true", "null", "42", "-1", "1e5", "05", "0x1", "-", "- item", "a:b", "a,b", "a|b", "tab\there", "line\nbreak", 'quote"d', "back\\slash", "[x]", "{y}", "#z", "é 漢 🙂", "\u0001", "\u007f", "\u2028", "x" * 239, "x" * 240, "x" * 241, "é" * 250,
        ])
    if roll < 0.78:
        keys = ["id", "name", "a b", "x.y", "", "1", "é", "k:v", "nodes", "true", "_u", "a-b", "tab\tk"]
        if depth < 3 and rng.random() < 0.45:
            chosen = rng.sample(keys, rng.randint(1, 3))
            return [{k: random_json(rng, 4) for k in (chosen if rng.random() < 0.9 else reversed(chosen))} for _ in range(rng.randint(1, 3))]
        return {k: random_json(rng, depth + 1) for k in rng.sample(keys, rng.randint(0, 4))}
    return [random_json(rng, depth + 1) for _ in range(rng.randint(0, 4))]


def fixed_cases():
    page = lambda ids, more, cursor: json.dumps({"data": {"a": {"b": {"nodes": [{"id": i} for i in ids], "pageInfo": {"hasNextPage": more, "endCursor": cursor}}}}})
    q = "query { viewer { id } }"
    hook = lambda c: {"type": "command", "command": c}
    settings = json.dumps({"z": 1, "hooks": {"Stop": [], "SessionStart": [{"matcher": "x", "hooks": [hook("other"), hook("/old/magi-linear-axi"), hook("magi-linear-axi")]}, 5, {"hooks": "no"}, {"hooks": [hook("/a/magi-linear-axi")]}]}, "a": [1.0, 2]})
    codex = json.dumps({"hooks": {"SessionStart": [{"command": "keep"}, {"command": "/old/magi-linear-axi", "n": 1}, {"command": "magi-linear-axi"}, 7]}})
    yield "home", dict(args=[])
    yield "home json, no key", dict(args=["--format", "json"], env={"LINEAR_API_KEY": None})
    yield "no key", dict(args=["team", "list"], env={"LINEAR_API_KEY": None})
    yield "blank key", dict(args=["team", "list"], env={"LINEAR_API_KEY": "  "})
    yield "query on stdin", dict(args=["api"], stdin=q)
    yield "option as a value", dict(args=["team", "create", "-n", "x", "--description", "--bogus"])
    yield "option as an inline value", dict(args=["team", "create", "-n", "x", "--description=--bogus"])
    yield "blank stdin", dict(args=["api"], stdin=" \n")
    yield "variables", dict(args=["api", q, "--variables-json", '{"a":1,"b":[1.0,1e3]}', "--variable", "a=x", "--variable", "c=null", "--variable", "d=1=2", "--variable", "e="], number_text=True)
    yield "variables not an object", dict(args=["api", q, "--variables-json", "[1]"])
    yield "variables not json", dict(args=["api", q, "--variables-json", "{"])
    yield "silent", dict(args=["api", q, "--silent"])
    yield "pages", dict(args=["api", q, "--paginate"], replies=[(200, page([1, 2], True, "c1")), (200, page([3], True, "c2")), (200, page([], False, None))])
    yield "page connection changed", dict(args=["api", q, "--paginate"], replies=[(200, page([1], True, "c1")), (200, '{"data":{"nodes":[],"pageInfo":{}}}')])
    yield "no connection", dict(args=["api", q, "--paginate"])
    for status in (301, 400, 401, 404, 429, 500, 502, 503, 504):
        for kind, body in (("json", '{"errors":[{"message":"bad %s"}]}' % KEY), ("text", "plain " + KEY + " end"), ("long", "y" * 2000), ("empty", "")):
            if status == 301 and kind != "text":
                continue
            yield "status %d %s read" % (status, kind), dict(args=["user", "list"], replies=[(status, body)])
            yield "status %d %s write" % (status, kind), dict(args=["api", q], replies=[(status, body)])
    yield "recovers", dict(args=["user", "list"], replies=[(503, ""), (500, "x"), (200, '{"data":{"users":{"nodes":[]}}}')])
    yield "graphql errors", dict(args=["user", "list"], replies=[(200, '{"errors":[{"message":"no"}],"data":null}')])
    yield "empty errors", dict(args=["user", "list"], replies=[(200, '{"errors":[],"data":{"a":1}}')])
    yield "null errors", dict(args=["user", "list"], replies=[(200, '{"errors":null,"data":{"a":1}}')])
    yield "no data member", dict(args=["user", "list"], replies=[(200, '{"a":1}')])
    yield "reply not json", dict(args=["user", "list"], replies=[(200, "<html>")])
    yield "refused connection, read", dict(args=["user", "list", "--endpoint", "http://127.0.0.1:1/graphql"])
    yield "refused connection, write", dict(args=["api", q, "--endpoint", "http://127.0.0.1:1/graphql"])
    for url in ("http://example.com/graphql", "ftp://localhost/x", "nonsense", "", "http://localhost.evil.test/", "http://127.0.0.1@evil.test/"):
        yield "endpoint " + url, dict(args=["user", "list", "--endpoint", url], other_error=url.startswith("ftp"))
    yield "schema file", dict(args=["schema", "-o", "deep/schema.json"], replies=[(200, '{"data":{"__schema":{"types":[{"name":"é","n":1.0,"e":[],"o":{}}]}}}')])
    yield "whoami", dict(args=["auth", "whoami"], replies=[(200, '{"data":{"viewer":{"id":"1","name":"A","email":"a@b.c"}}}')])
    prepared = '{"data":{"fileUpload":{"success":true,"uploadFile":{"assetUrl":"https://asset/x","uploadUrl":"@URL@/put","headers":[{"key":"X-Upload","value":"v"}]}}}}'
    done = '{"data":{"attachmentCreate":{"success":true},"commentCreate":{"success":true}}}'
    yield "attach", dict(args=["issue", "attach", "ENG-1", "data.bin", "-t", "T", "-c", "C"], replies=[(200, prepared), (200, ""), (200, done)])
    yield "attach public", dict(args=["issue", "attach", "ENG-1", "note.md", "--public"], replies=[(200, prepared), (200, ""), (200, done)])
    yield "attach upload fails", dict(args=["issue", "attach", "ENG-1", "data.bin"], replies=[(200, prepared), (503, "busy " + KEY)])
    yield "attach upload refused", dict(args=["issue", "attach", "ENG-1", "data.bin"], replies=[(200, prepared.replace("@URL@/put", "http://127.0.0.1:1/put?sig=" + SIGNATURE))])
    yield "attach bad upload address", dict(args=["issue", "attach", "ENG-1", "data.bin"], replies=[(200, prepared.replace("@URL@/put", "ftp://127.0.0.1/put?sig=" + SIGNATURE))], other_error=True)
    yield "attach missing file", dict(args=["issue", "attach", "ENG-1", "missing.bin"])
    yield "comment with files", dict(args=["issue", "comment", "add", "ENG-1", "-b", "B", "-a", "note.md", "-a", "data.bin"], replies=[(200, prepared), (200, ""), (200, prepared), (200, ""), (200, done)])
    for branch in ("main", "x/ENG-9-a", "eng-5", "", "a-1b/zz-22"):
        yield "branch " + branch, dict(args=["issue", "identifier"], env={"STUB_BRANCH": branch})
    yield "commits", dict(args=["issue", "commits"])
    yield "mine", dict(args=["issue", "mine", "--team", "eng", "-s", "Todo", "-s", "Done", "--label", "a"], replies=[(200, '{"data":{"viewer":{"id":"me"}}}'), (200, '{"data":{"issues":{"nodes":[]}}}')])
    yield "project endpoint", dict(args=["user", "list"], env={"LINEAR_API_URL": None}, files={".linear.toml": 'endpoint = "http://127.0.0.1:1/project"\n'})
    yield "global endpoint", dict(args=["user", "list"], env={"LINEAR_API_URL": None}, files={"~/.config/linear/linear.toml": 'endpoint = "http://127.0.0.1:1/global"\n'})
    yield "broken config", dict(args=["user", "list"], files={".linear.toml": "endpoint = "})
    for target in ([], ["--claude"], ["--codex"], ["--opencode"], ["--pi"], ["--pi", "--claude"]):
        name = " ".join(target) or "all"
        yield "setup " + name, dict(args=["setup"] + target)
        yield "setup path " + name, dict(args=["setup", "--path", "elsewhere"] + target, env={"PI_CODING_AGENT_DIR": "ignored"})
    yield "setup pi directory", dict(args=["setup", "--pi"], env={"PI_CODING_AGENT_DIR": "pi-root"})
    yield "setup merges", dict(args=["setup"], toml_layout=True, files={"~/.claude/settings.json": settings, "~/.codex/hooks.json": codex, "~/.codex/config.toml": 'model = "m"\n\n[features]\nother = true\n'})
    for name, body in (("list", "[]"), ("hooks", '{"hooks":1}'), ("session", '{"hooks":{"SessionStart":{}}}'), ("broken", "{")):
        yield "setup bad claude " + name, dict(args=["setup", "--claude"], files={"~/.claude/settings.json": body})
        yield "setup bad codex " + name, dict(args=["setup", "--codex"], files={"~/.codex/hooks.json": body})
    yield "setup bad features", dict(args=["setup", "--codex"], files={"~/.codex/config.toml": "features = 1\n"})
    yield "setup broken toml", dict(args=["setup", "--codex"], files={"~/.codex/config.toml": "a = = 1\n"})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("rust")
    parser.add_argument("blood")
    parser.add_argument("--cases", type=int, default=1500)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--show", type=int, default=20)
    options = parser.parse_args()
    lab = Lab(options.rust, options.blood)
    rng = random.Random(options.seed)
    table = commands(lab.bins["rust_"])

    def cases():
        for path, _, _ in table:
            yield "help", " ".join(path), dict(args=path + ["--help"])
        for name, case in fixed_cases():
            yield "fixed", name, case
        for i in range(options.cases):
            yield "arguments", str(i), dict(args=random_args(rng, table), stdin="From stdin")
        for i in range(options.cases):
            body = json.dumps({"data": random_json(rng)}, ensure_ascii=rng.random() < 0.5)
            args = ["api", "q"] + rng.choice([[], ["--full"], ["--format", "json"], ["--format", "json", "--full"]])
            yield "json", str(i), dict(args=args, replies=[(200, body)])

    count, bad, shown = collections.Counter(), collections.Counter(), collections.Counter()
    missing = list(not_offered(table, commands(lab.bins["blood"])))
    for shell in SHELLS:
        done = subprocess.run([lab.bins["blood"], "completions", shell], capture_output=True, text=True, env={})
        missing += ["%s completions: %s" % (shell, s) for s in table[0][1] if done.returncode or s not in done.stdout]
    count["offered"], bad["offered"] = sum(len(subs) + len(names) for _, subs, names in table), len(missing)
    for name in missing[:options.show]:
        print("== not offered: " + name)
    try:
        for group, name, case in cases():
            count[group] += 1
            found = lab.compare(case)
            if not found:
                continue
            bad[group] += 1
            if shown[group] >= options.show:
                continue
            shown[group] += 1
            print("== %s %s: %s" % (group, name, json.dumps(case["args"], ensure_ascii=False)))
            for key, (a, b) in found.items():
                print("  %s\n    rust:  %s\n    blood: %s" % (key, json.dumps(a, ensure_ascii=False)[:700], json.dumps(b, ensure_ascii=False)[:700]))
    finally:
        shutil.rmtree(lab.root, ignore_errors=True)
    print("known parser differences: %d" % lab.known_count)
    for group in count:
        print("%s: %d cases, %d different" % (group, count[group], bad[group]))
    return 1 if sum(bad.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
