#!/usr/bin/env python3
"""Exercise the CLI over loopback with a per-run CA and no machine trust changes."""

import argparse
import concurrent.futures
from contextlib import ExitStack
import json
from pathlib import Path
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile

KEY = "lin_api_test_only"
QUERY = "query { viewer { id } }"
REPLY = b'{"data":{"viewer":{"id":"loopback"}}}'


def certificates(work, openssl_path):
    def openssl(*args):
        subprocess.run([openssl_path, *args], cwd=work, check=True, capture_output=True)

    # OpenSSL 1.1.1 appends -addext to its default v3_ca profile, which can
    # produce duplicate Basic Constraints. Use only fixture-owned extensions.
    (work / "ca.cnf").write_text("""[req]
distinguished_name = names
x509_extensions = root
default_md = sha256
[root]
basicConstraints = critical,CA:TRUE
keyUsage = critical,keyCertSign,cRLSign
subjectKeyIdentifier = hash
[ca]
default_ca = local
[local]
database = index
serial = serial
new_certs_dir = .
default_md = sha256
default_days = 1
policy = names
[names]
commonName = supplied
""")
    for ca in ("trusted", "other"):
        openssl("req", "-new", "-x509", "-newkey", "rsa:2048", "-nodes", "-config", "ca.cnf",
                "-days", "2", "-subj", f"/CN=AXI test CA {ca}", "-keyout", f"{ca}.key",
                "-out", f"{ca}.pem")
    (work / "index").touch()
    (work / "serial").write_text("01\n")
    for name, ca, ip in (("good", "trusted", "127.0.0.1"),
                         ("wrong-name", "trusted", "127.0.0.2"),
                         ("expired", "trusted", "127.0.0.1"),
                         ("untrusted", "other", "127.0.0.1")):
        openssl("req", "-new", "-newkey", "rsa:2048", "-nodes", "-config", "ca.cnf",
                "-subj", f"/CN={name}", "-keyout", f"{name}.key", "-out", f"{name}.csr")
        (work / "leaf.cnf").write_text(f"[leaf]\nbasicConstraints=CA:FALSE\n"
                                       f"extendedKeyUsage=serverAuth\nsubjectAltName=IP:{ip}\n")
        dates = ["-startdate", "20000101000000Z", "-enddate", "20000102000000Z"] if name == "expired" else []
        openssl("ca", "-batch", "-notext", "-config", "ca.cnf", "-cert", f"{ca}.pem",
                "-keyfile", f"{ca}.key", "-extfile", "leaf.cnf", "-extensions", "leaf",
                "-in", f"{name}.csr", "-out", f"{name}.pem", *dates)


def report_certificates(work, openssl_path, leaf):
    # Only inspect certificate files, never the private keys alongside them.
    names = ["trusted"]
    if leaf == "untrusted":
        names.append("other")
    names.append("good" if leaf == "tls12" else leaf)
    for name in names:
        cert = work / f"{name}.pem"
        print(f"TLS fixture certificate: {cert.name}", file=sys.stderr, flush=True)
        try:
            subprocess.run([openssl_path, "x509", "-in", cert, "-noout", "-text",
                            "-certopt", "no_pubkey,no_sigdump", "-sha256", "-fingerprint"],
                           stdout=sys.stderr, check=False, timeout=5)
        except (OSError, subprocess.TimeoutExpired) as exc:
            print(f"Could not inspect {cert.name}: {exc}", file=sys.stderr, flush=True)


def fixture_project(work, source):
    project = work / "blood"
    # Copy only Blood sources and the manifest/lock. Never read local config files.
    shutil.copytree(source, project, ignore=lambda _, names: [
        name for name in names if name not in {"commands", "linear", "package.lock"}
        and not name.endswith(".blood")
    ])
    # Change only root discovery, not certificate validation or the CLI entry point.
    # The production binary has no test trust switch and cannot see this CA.
    (project / "trust.blood").write_text('''namespace axi.trust

pub layer FileRoots: std.sys.TlsRoots needs { std.sys.Fs } {
    fn system_roots() -> std.sys.RootSource fails { std.sys.IoError } {
        let bytes = std.sys.Fs.read_regular_bounded("trusted.pem", 4_194_304)?
        return .Pem(bytes.clone())
    }
}
''')
    entry = project / "main.blood"
    text = entry.read_text()
    # Host also provides TlsRoots; shadow it in an inner scope.
    if ", axi.trust.FileRoots, http.Client.Reactor" in text:  # 0.0.22 baseline
        text = text.replace(", axi.trust.FileRoots, http.Client.Reactor(config) } { start() }",
                            " } { provide { axi.trust.FileRoots, http.Client.Reactor(config) } { start() } }")
        entry.write_text(text)
    assert "provide { axi.trust.FileRoots, http.Client.Reactor(config) }" in text
    return project


def build(project, mode):
    program = project.parent / f"axi-{mode}"
    subprocess.run(["blood", "build", f"--{mode}", "axi.main", "-o", program], cwd=project, check=True)
    return program


def observe(listener, context):
    listener.settimeout(6)
    peer, _ = listener.accept()
    with peer:
        peer.settimeout(15)
        if context is None:
            # Accept TCP but never answer the ClientHello. Count raw input until
            # the client gives up; no TLS handshake has taken place.
            wire = bytearray()
            while chunk := peer.recv(8192):
                wire.extend(chunk)
            return bytes(wire), None, None
        try:
            tls = context.wrap_socket(peer, server_side=True)
        except (ssl.SSLError, ConnectionResetError) as exc:
            return b"", None, str(exc)
        with tls, tls.makefile("rb") as http:
            # Record any HTTP bytes, not just a complete request. On success
            # validate the exact body and authorization before answering.
            line = http.readline(8192)
            if not line:
                return b"", None, None
            headers = {}
            while header := http.readline(8192).strip():
                name, value = header.split(b":", 1)
                headers[name.lower()] = value.strip()
            body = http.read(int(headers[b"content-length"]))
            tls.sendall(b"HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Length: "
                        + str(len(REPLY)).encode() + b"\r\n\r\n" + REPLY)
            return line + body, headers.get(b"authorization"), None


def invoke(work, program, port, guard):
    env = {"HOME": str(work), "LINEAR_API_KEY": KEY}
    if guard:
        env.update(BLOOD_RT_GUARD="1", BLOOD_RT_SCRUB="1")
    run = subprocess.run([program, "--endpoint", f"https://127.0.0.1:{port}/graphql",
                          "--format", "json", "api", QUERY], cwd=work,
                         env=env,
                         capture_output=True, text=True, timeout=20)
    assert KEY not in run.stdout + run.stderr, "credential leaked to output"
    return run


def tcp_timeout(work, program, guard):
    # Linux drops new SYNs once the unaccepted connection queue is full.
    # Keep the filler connected and never accept until the CLI returns.
    with ExitStack() as stack:
        listener = stack.enter_context(socket.socket())
        listener.bind(("127.0.0.1", 0))
        listener.listen(0)
        address = listener.getsockname()
        for _ in range(16):
            try:
                stack.enter_context(socket.create_connection(address, timeout=0.25))
            except TimeoutError:
                break
        else:
            raise AssertionError("could not fill loopback TCP backlog")
        run = invoke(work, program, address[1], guard)
        assert run.returncode == 1 and "timeout: TimeoutPhase.Connect" in run.stderr, run
        listener.setblocking(False)
        while True:
            try:
                peer, _ = listener.accept()
            except BlockingIOError:
                break
            with peer:
                peer.setblocking(False)
                try:
                    data = peer.recv(8192)
                except BlockingIOError:
                    data = b""
                assert not data, "unexpected wire data during TCP connect timeout"
        return run.stderr.strip()


def exercise(work, program, name, baseline, guard):
    context = None
    if name != "stalled-handshake":
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        version = ssl.TLSVersion.TLSv1_2 if name == "tls12" else ssl.TLSVersion.TLSv1_3
        context.minimum_version = context.maximum_version = version
        cert = "good" if name == "tls12" else name
        context.load_cert_chain(work / f"{cert}.pem", work / f"{cert}.key")
    with socket.socket() as listener, concurrent.futures.ThreadPoolExecutor(1) as pool:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        port = listener.getsockname()[1]
        result = pool.submit(observe, listener, context)
        run = invoke(work, program, port, guard)
        received, auth, handshake_error = result.result()
    if name == "good":
        assert run.returncode == 0 and json.loads(run.stdout) == json.loads(REPLY)["data"], (run, handshake_error)
        assert auth == KEY.encode() and received.startswith(b"POST /graphql HTTP/1.1\r\n")
        assert json.loads(received.split(b"\r\n", 1)[1])["query"] == QUERY
    else:
        expected = {
            "wrong-name": "CertError.NameMismatch",
            "expired": "CertError.Expired",
            "untrusted": "CertError.UnknownIssuer",
            "tls12": "code: 70",
            "stalled-handshake": "timeout: TimeoutPhase.Connect",
        }[name]
        assert run.returncode == 1 and expected in run.stderr, run
        if name == "tls12" and not baseline:
            assert "this client requires TLS 1.3" in run.stderr, run
        if name == "stalled-handshake":
            # At least one handshake record, no application-data records.
            assert received
            while received:
                assert len(received) >= 5 and received[0] == 22, received[:5]
                length = 5 + int.from_bytes(received[3:5], "big")
                assert len(received) >= length
                received = received[length:]
        else:
            assert not received and auth is None and handshake_error, (name, handshake_error)
    return run.stderr.strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--baseline", action="store_true", help="expect the Blood 0.0.22 TLS diagnostic")
    args = parser.parse_args()
    openssl_path = shutil.which("openssl")
    if openssl_path is None:
        parser.error("openssl was not found in PATH")
    openssl_version = subprocess.check_output([openssl_path, "version"], text=True, timeout=5).strip()
    print(f"Certificate generator: {openssl_path} ({openssl_version})", flush=True)
    print(f"Python: {sys.executable} ({sys.version.splitlines()[0]}); TLS library: {ssl.OPENSSL_VERSION}", flush=True)
    with tempfile.TemporaryDirectory(prefix="axi-tls-") as directory:
        work = Path(directory)
        certificates(work, openssl_path)
        project = fixture_project(work, args.source)
        runs = (("release", False),) if args.baseline else (("dev", False), ("dev", True), ("release", True))
        programs = {}
        for mode, guard in runs:
            if mode not in programs:
                programs[mode] = build(project, mode)
            program = programs[mode]
            print(f"{mode}, guard={guard}", flush=True)
            for name in ("good", "wrong-name", "expired", "untrusted", "tls12", "stalled-handshake"):
                try:
                    result = exercise(work, program, name, args.baseline, guard)
                except Exception:
                    print(f"TLS fixture case failed: {name}", file=sys.stderr, flush=True)
                    if name != "stalled-handshake":
                        report_certificates(work, openssl_path, name)
                    raise
                print(f"{name}: {result or 'OK'}", flush=True)
            if sys.platform.startswith("linux"):
                print(f"tcp-timeout: {tcp_timeout(work, program, guard)}", flush=True)


if __name__ == "__main__":
    main()
