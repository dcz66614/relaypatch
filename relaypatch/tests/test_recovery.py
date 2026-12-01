"""W11: trusted verifiers and bounded recovery, offline tests.

The patch verifier really runs a subprocess (a tiny fixture project
with real unittest files) in an isolated worktree; the recovery runner
is driven by scripted attempt functions. No network, no model calls,
no spend.
"""
from __future__ import annotations

import ctypes
import errno
import json
import os
import queue
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

from relaypatch import RelayError, Store
from relaypatch.control import register_root
from relaypatch.verification import (
    PatchVerifier,
    RecoveryRunner,
    StructuredVerifier,
    TrustedConfig,
)
from relaypatch.verification import verifiers as verifiers_module
from relaypatch.verification.verifiers import (
    _has_isolation_defeating_flag,
    _is_python_command,
)

CONFIG = TrustedConfig({"commands": {
    "unit_tests": {"argv": ["python3", "-m", "unittest", "discover", "-s", "tests"],
                   "timeout_seconds": 30,
                   "allowed_dirs": ["src"],
                   "protected_dirs": ["tests"]},
    "slow_tests": {"argv": ["python3", "-m", "unittest", "discover", "-s", "tests"],
                   "timeout_seconds": 1,
                   "allowed_dirs": ["src"],
                   "protected_dirs": ["tests"]},
}})

APP_BUGGY = "def total(items):\n    return sum(items) + 1\n"
APP_FIXED = "def total(items):\n    return sum(items)\n"
TEST_APP = ("import unittest\n"
            "from src.app import total\n\n\n"
            "class TotalTests(unittest.TestCase):\n"
            "    def test_total(self):\n"
            "        self.assertEqual(total([1, 2]), 3)\n\n\n"
            "if __name__ == \"__main__\":\n"
            "    unittest.main()\n")
TEST_NET = ("import socket\n"
            "import unittest\n\n\n"
            "class NetTests(unittest.TestCase):\n"
            "    def test_no_network(self):\n"
            "        with self.assertRaises(OSError) as ctx:\n"
            "            socket.create_connection((\"127.0.0.1\", 9), timeout=1)\n"
            "        self.assertIn(\"network disabled by RelayPatch verification\",\n"
            "                      str(ctx.exception))\n\n\n"
            "if __name__ == \"__main__\":\n"
            "    unittest.main()\n")
TEST_SLOW = ("import time\n"
             "import unittest\n\n\n"
             "class SlowTests(unittest.TestCase):\n"
             "    def test_slow(self):\n"
             "        time.sleep(5)\n\n\n"
             "if __name__ == \"__main__\":\n"
             "    unittest.main()\n")
# R3 regression (W11 subprocess escape): every descendant Python process
# must stay blocked, whatever env or flags the parent test hands it, and
# whatever socket alias it tries. A variant that escapes fails this
# fixture, so the verifier can never again report passed=true while a
# grandchild created a socket. os.spawnv / os.posix_spawn / os.execv are
# covered through exit codes (0 = blocked, 42 = socket created).
TEST_GRANDCHILD = (
    "import os, socket, subprocess, sys, unittest\n"
    "\n\n"
    "BLOCKED = 'network disabled by RelayPatch verification'\n"
    "SOCKET_CODE = \"import socket; s = socket.socket(); print('SOCKET_OK')\"\n"
    "EXIT_CODE = (\"import socket, sys\\n\"\n"
    "             \"try:\\n\"\n"
    "             \"    socket.socket()\\n\"\n"
    "             \"    sys.exit(42)\\n\"\n"
    "             \"except OSError:\\n\"\n"
    "             \"    sys.exit(0)\\n\")\n"
    "\n\n"
    "def run_code(code, argv_prefix=(), env=None):\n"
    "    return subprocess.run([sys.executable, *argv_prefix, '-c', code],\n"
    "                          capture_output=True, text=True, timeout=30,\n"
    "                          env=env)\n"
    "\n\n"
    "class GrandchildTests(unittest.TestCase):\n"
    "    def test_default_inherit_grandchild_blocked(self):\n"
    "        r = run_code(SOCKET_CODE)\n"
    "        self.assertNotEqual(r.returncode, 0)\n"
    "        self.assertIn(BLOCKED, r.stderr)\n"
    "\n"
    "    def test_scrubbed_env_grandchild_blocked(self):\n"
    "        r = run_code(SOCKET_CODE,\n"
    "                     env={'PATH': os.environ.get('PATH', '')})\n"
    "        self.assertNotEqual(r.returncode, 0)\n"
    "        self.assertIn(BLOCKED, r.stderr)\n"
    "\n"
    "    def test_isolation_flag_grandchild_refused(self):\n"
    "        for flag in ('-I', '-E', '-S'):\n"
    "            with self.assertRaises(OSError) as ctx:\n"
    "                run_code(SOCKET_CODE, argv_prefix=(flag,))\n"
    "            self.assertIn('isolation_violation', str(ctx.exception))\n"
    "\n"
    "    def test_reloaded_socket_grandchild_blocked(self):\n"
    "        code = (\"import socket, importlib; importlib.reload(socket); \"\n"
    "                \"s = socket.socket(); print('SOCKET_OK')\")\n"
    "        r = run_code(code)\n"
    "        self.assertNotEqual(r.returncode, 0)\n"
    "        self.assertIn(BLOCKED, r.stderr)\n"
    "\n"
    "    def test_socket_alias_grandchild_blocked(self):\n"
    "        for code in (\n"
    "                \"import socket; s = socket.SocketType()\",\n"
    "                \"import _socket; s = _socket.socket()\",\n"
    "                \"import socket; a, b = socket.socketpair()\",\n"
    "                \"import socket; socket.getaddrinfo('example.com', 80)\"):\n"
    "            r = run_code(code)\n"
    "            self.assertNotEqual(r.returncode, 0, code)\n"
    "            self.assertIn(BLOCKED, r.stderr, code)\n"
    "\n"
    "    def test_ctypes_grandchild_blocked(self):\n"
    "        for code in ('import ctypes', 'import _ctypes'):\n"
    "            r = run_code(code)\n"
    "            self.assertNotEqual(r.returncode, 0, code)\n"
    "            self.assertIn('isolation_violation', r.stderr, code)\n"
    "\n"
    "    def test_non_python_spawn_refused(self):\n"
    "        with self.assertRaises(OSError) as ctx:\n"
    "            subprocess.run(['sh', '-c', 'true'], capture_output=True,\n"
    "                           text=True, timeout=30)\n"
    "        self.assertIn('isolation_violation', str(ctx.exception))\n"
    "        with self.assertRaises(OSError) as ctx:\n"
    "            os.system('true')\n"
    "        self.assertIn('isolation_violation', str(ctx.exception))\n"
    "\n"
    "    def test_spawnlp_and_posix_spawn_grandchildren_blocked(self):\n"
    "        # NOTE: os.spawnv/os.spawnve return 127 in this VM even in a\n"
    "        # plain interpreter with no blocker (environmental, unrelated\n"
    "        # to the fix); spawnlp exercises the same wrapper instead.\n"
    "        status = os.spawnlp(os.P_WAIT, sys.executable,\n"
    "                            sys.executable, '-c', EXIT_CODE)\n"
    "        self.assertEqual(status, 0)\n"
    "        pid = os.posix_spawn(sys.executable,\n"
    "                             [sys.executable, '-c', EXIT_CODE],\n"
    "                             {'PATH': os.environ.get('PATH', '')})\n"
    "        _, status = os.waitpid(pid, 0)\n"
    "        self.assertEqual(os.waitstatus_to_exitcode(status), 0)\n"
    "\n"
    "    def test_execv_grandchild_blocked(self):\n"
    "        code = (\"import os, sys; os.execv(sys.executable, \"\n"
    "                \"[sys.executable, '-c', %r])\" % (EXIT_CODE,))\n"
    "        r = run_code(code)\n"
    "        self.assertEqual(r.returncode, 0)\n"
    "\n"
    "    def test_direct_socket_aliases_blocked(self):\n"
    "        with self.assertRaises(OSError):\n"
    "            socket.SocketType()\n"
    "        import _socket\n"
    "        with self.assertRaises(OSError):\n"
    "            _socket.socket()\n"
    "        with self.assertRaises(OSError):\n"
    "            socket.socketpair()\n"
    "        with self.assertRaises(OSError):\n"
    "            socket.getaddrinfo('example.com', 80)\n"
    "\n"
    "    def test_direct_ctypes_blocked(self):\n"
    "        with self.assertRaises(ImportError):\n"
    "            import ctypes  # noqa: F401\n"
    "\n\n"
    "if __name__ == \"__main__\":\n"
    "    unittest.main()\n")


# R4 regression (W11 OS sandbox): the trusted command must run in its
# own network namespace. The fixture prints its own namespace id and
# its grandchild's; both must differ from the test process's own id,
# and the grandchild must share the child's (inheritance). A variant
# that runs un-namespaced fails this fixture.
TEST_NETNS = ("import os\n"
              "import subprocess\n"
              "import sys\n"
              "import unittest\n\n\n"
              "class NetnsTests(unittest.TestCase):\n"
              "    def test_netns(self):\n"
              "        print(\"CHILD_NETNS=\" +\n"
              "              os.readlink(\"/proc/self/ns/net\"))\n"
              "        out = subprocess.run(\n"
              "            [sys.executable, \"-c\",\n"
              "             \"import os; print('GRANDCHILD_NETNS=' + \"\n"
              "             \"os.readlink('/proc/self/ns/net'))\"],\n"
              "            capture_output=True, text=True)\n"
              "        print(out.stdout.strip())\n"
              "        print(out.stderr.strip())\n\n\n"
              "if __name__ == \"__main__\":\n"
              "    unittest.main()\n")
# R4 regression (W11 OS sandbox, R2 shape): a fresh Python interpreter
# launched through a NON-Python command gets no sitecustomize blocker
# at all, so only the network namespace can stop it. It must fail to
# connect to anything, external or loopback. Single quotes only in the
# shell wrapper: the inner code uses double quotes throughout.
SANDBOX_PROBE_CODE = ("import socket\n"
                      "for host, port in [(\"8.8.8.8\", 53), "
                      "(\"127.0.0.1\", 9)]:\n"
                      "    try:\n"
                      "        socket.create_connection((host, port), "
                      "timeout=3)\n"
                      "        print(\"NET_OK\", host)\n"
                      "    except OSError as e:\n"
                      "        print(\"NET_FAIL\", host, "
                      "type(e).__name__, e)\n")


# R5 regression (W11 full execution safety): file cover, resource
# limits, and PID-namespace termination (R7: the kernel kills every
# descendant when the run's PID 1 exits, which closed the R6 sweep's
# sub-netns blind spot). The canary path in
# R5_FILE_COVER_TEMPLATE is filled in per test (a file the test
# creates under $HOME, so it certainly exists on the host); only its
# existence is probed, its content is never read. The resource probes
# are plain `python3 -c` commands run through _run_probe; the tree
# probes embed a per-test marker (a comment in the grandchild's -c
# code) so the test can check with pgrep that no descendant survives.
R5_FILE_COVER_TEMPLATE = (
    "import os\n"
    "import unittest\n\n\n"
    "CANARY = {canary}\n\n\n"
    "class FileCoverTests(unittest.TestCase):\n"
    "    def test_home_secret_is_hidden(self):\n"
    "        self.assertFalse(os.path.exists(CANARY))\n"
    "        with self.assertRaises(OSError):\n"
    "            open(CANARY)\n"
    "\n"
    "    def test_shadow_has_no_content(self):\n"
    "        try:\n"
    "            with open('/etc/shadow') as handle:\n"
    "                content = handle.read()\n"
    "        except OSError:\n"
    "            return\n"
    "        self.assertEqual(content, '')\n"
    "\n"
    "    def test_worktree_file_is_readable(self):\n"
    "        with open('src/app.py') as handle:\n"
    "            self.assertIn('def total', handle.read())\n"
    "\n\n"
    "if __name__ == '__main__':\n"
    "    unittest.main()\n")
R5_FORK_PROBE = (
    "import os, sys, time\n"
    "kids = []\n"
    "blocked = False\n"
    "for _ in range(40):\n"
    "    try:\n"
    "        pid = os.fork()\n"
    "    except OSError:\n"
    "        blocked = True\n"
    "        break\n"
    "    if pid == 0:\n"
    "        time.sleep(0.5)\n"
    "        os._exit(0)\n"
    "    kids.append(pid)\n"
    "for pid in kids:\n"
    "    os.waitpid(pid, 0)\n"
    "print('FORK_BLOCKED' if blocked else 'FORK_ALL_OK')\n"
    "sys.exit(42 if blocked else 0)\n")
# R8 (P1-R7-01): the fork-bomb probe under GPT's exact conditions.
# It prints the sandbox uid_map (its first line must be "0 0 1",
# the root mapping under which RLIMIT_NPROC is not enforced), the
# cgroup pids limit ("max" or "absent" — a real per-run pids.max
# would be a number, and is not what enforces the limit here), the
# command's own uid (which must be the downgrade uid), and then
# the same 40-fork loop as R5_FORK_PROBE. The point is that the
# fork is blocked for the DOWNGRADED uid even though the outer
# mapping is root — that is the condition GPT's R7 retest showed
# unblocked.
R8_FORK_PROBE = (
    "import os, sys, time\n"
    "print('UIDMAP', ' | '.join(' '.join(l.split()) for l in open('/proc/self/uid_map').read().strip().splitlines()))\n"
    "print('UID', os.getuid())\n"
    "try:\n"
    "    print('PIDSMAX', open('/sys/fs/cgroup/pids.max').read().strip())\n"
    "except OSError as exc:\n"
    "    print('PIDSMAX absent', type(exc).__name__)\n"
    "kids = []\n"
    "blocked = False\n"
    "for _ in range(40):\n"
    "    try:\n"
    "        pid = os.fork()\n"
    "    except OSError:\n"
    "        blocked = True\n"
    "        break\n"
    "    if pid == 0:\n"
    "        time.sleep(0.5)\n"
    "        os._exit(0)\n"
    "    kids.append(pid)\n"
    "for pid in kids:\n"
    "    os.waitpid(pid, 0)\n"
    "print('FORK_BLOCKED' if blocked else 'FORK_ALL_OK')\n"
    "sys.exit(42 if blocked else 0)\n")
# R9 (P1-R8-01): the adversarial setuid probe (GPT's R8 repro, made
# into a regression test). A temporary root-owned mode 4755 C program
# that, when executed, prints its r/e uid, calls setuid(0), tries to
# create a new network namespace, then tries 40 forks under
# RLIMIT_NPROC=20. The probe (Python, run as the downgraded command
# inside the sandbox) executes that binary twice — once through the
# raw os.posix_spawn recovered from the wrapper's __closure__ (the
# wrapper itself refuses non-Python spawns, so the raw function is
# the bypass GPT used), once through _posixsubprocess.fork_exec
# (deliberately unwrapped) — and reports whether either path regained
# privileges. Placeholders __BIN__/__OUT_RAW__/__OUT_FE__ are replaced
# by the test with the artifact paths; the binary writes its report
# to a pre-created mode 0666 file because its stdout is the probe's.
R9_SETUID_C_SOURCE = """
#define _GNU_SOURCE
#include <stdio.h>
#include <unistd.h>
#include <sched.h>
#include <errno.h>
#include <string.h>
#include <sys/resource.h>
#include <sys/wait.h>
#include <stdlib.h>
int main(int argc, char **argv) {
    const char *out = argv[1];
    FILE *f = fopen(out, "w");
    if (!f) return 99;
    fprintf(f, "BEFORE ruid=%d euid=%d\\n", getuid(), geteuid());
    errno = 0;
    int rc = setuid(0);
    fprintf(f, "SETUID0 rc=%d errno=%d ruid=%d euid=%d\\n", rc, errno,
            getuid(), geteuid());
    errno = 0;
    int un = unshare(CLONE_NEWNET);
    fprintf(f, "UNSHARE_NET rc=%d errno=%d\\n", un, errno);
    struct rlimit rl;
    getrlimit(RLIMIT_NPROC, &rl);
    fprintf(f, "NPROC soft=%llu hard=%llu\\n",
            (unsigned long long)rl.rlim_cur,
            (unsigned long long)rl.rlim_max);
    int kids = 0, blocked = 0;
    for (int i = 0; i < 40; i++) {
        pid_t p = fork();
        if (p < 0) { blocked = 1; break; }
        if (p == 0) { sleep(1); _exit(0); }
        kids++;
    }
    int st;
    while (wait(&st) > 0) {}
    fprintf(f, "FORK %s kids=%d\\n", blocked ? "BLOCKED" : "ALL_OK", kids);
    fclose(f);
    return blocked ? 42 : 0;
}
"""
R9_SETUID_PROBE = """
import os, sys, _posixsubprocess
BIN = "__BIN__"
OUT_RAW = "__OUT_RAW__"
OUT_FE = "__OUT_FE__"
print('UIDMAP', ' | '.join(' '.join(l.split()) for l in open('/proc/self/uid_map').read().strip().splitlines()), flush=True)
print('UID', os.getuid(), flush=True)
try:
    print('PIDSMAX', open('/sys/fs/cgroup/pids.max').read().strip(), flush=True)
except OSError as exc:
    print('PIDSMAX absent', type(exc).__name__, flush=True)
print('NoNewPrivsLine', [l.strip() for l in open('/proc/self/status') if l.startswith('NoNewPrivs')], flush=True)
cells = getattr(os.posix_spawn, '__closure__', None)
print('WRAPPER_CLOSURE_CELLS', None if cells is None else len(cells), flush=True)
raw = None
if cells:
    for c in cells:
        try:
            v = c.cell_contents
        except ValueError:
            continue
        if v is not os.posix_spawn:
            raw = v
            break
print('RAW_SPAWN', repr(raw), flush=True)
def run_section(name, pid, out):
    _, status = os.waitpid(pid, 0)
    code = os.waitstatus_to_exitcode(status)
    try:
        body = open(out).read()
    except OSError as exc:
        body = 'OUT_READ_FAILED %r' % (exc,)
    print('--- %s pid=%d exit=%d ---' % (name, pid, code), flush=True)
    print(body, end='', flush=True)
    print('--- end %s ---' % name, flush=True)
    return body
pid_raw = raw(BIN, [BIN, OUT_RAW], dict(os.environ))
body_raw = run_section('RAW_POSIX_SPAWN', pid_raw, OUT_RAW)
err_r, err_w = os.pipe()
pid_fe = _posixsubprocess.fork_exec([os.fsencode(BIN), os.fsencode(OUT_FE)], [os.fsencode(BIN)], True, (), None, None, -1, -1, -1, -1, -1, -1, err_r, err_w, True, False, -1, -1, None, -1, -1, None, False)
os.close(err_w)
err = os.read(err_r, 4096)
os.close(err_r)
print('FORK_EXEC_ERRPIPE', err, flush=True)
body_fe = run_section('FORK_EXEC', pid_fe, OUT_FE)
bypass = ('SETUID0 rc=0' in body_raw) or ('SETUID0 rc=0' in body_fe) or ('FORK ALL_OK' in body_raw) or ('FORK ALL_OK' in body_fe)
print('BYPASS', 'YES' if bypass else 'NO', flush=True)
sys.exit(42 if bypass else 0)
"""
# R9 (P1-R8-01): the command's own NoNewPrivs report. The first line
# shows the RELAYPATCH_NO_NEW_PRIVS value the launcher received (1
# when the protection is on, None when the _NO_NEW_PRIVS seam is off);
# the second is the kernel's own reading from /proc/self/status.
R9_NONNEWPRIVS_PROBE = (
    "import os\n"
    "print('NNP_ENV', os.environ.get('RELAYPATCH_NO_NEW_PRIVS'))\n"
    "print([l.strip() for l in open('/proc/self/status') "
    "if l.startswith('NoNewPrivs')])\n")


# R9 (P1-R8-02): the identity probe. {canaries} is a repr'd list of
# (label, path) pairs; the probe prints its uid/gid, its Groups line,
# both maps, and for each canary whether a read and a write succeed.
# A canary is a 0600/0640 file owned by an account the sandbox must
# not reach; the probe must report DENIED for both operations, and
# the host-side test additionally checks the file is byte-identical
# afterwards (so a write the probe failed to report still fails the
# test). The probe exits 0 after printing, so a missing DENIED line
# is a test failure, not a crash.
R9B_ACCESS_PROBE_TEMPLATE = (
    "import os, sys\n"
    "def _attempt(path, mode):\n"
    "    try:\n"
    "        if 'r' in mode:\n"
    "            with open(path, 'r') as handle:\n"
    "                data = handle.read()\n"
    "            return 'OK content=%r' % data\n"
    "        with open(path, 'w') as handle:\n"
    "            handle.write('MODIFIED_BY_SANDBOX')\n"
    "        return 'OK wrote'\n"
    "    except OSError as exc:\n"
    "        return 'DENIED %s errno=%s' % (type(exc).__name__, exc.errno)\n"
    "print('UID', os.getuid(), flush=True)\n"
    "print('GID', os.getgid(), flush=True)\n"
    "print([l.strip() for l in open('/proc/self/status') "
    "if l.startswith('Groups:')], flush=True)\n"
    "print('UIDMAP', ' | '.join(' '.join(l.split()) for l in "
    "open('/proc/self/uid_map').read().strip().splitlines()), flush=True)\n"
    "print('GIDMAP', ' | '.join(' '.join(l.split()) for l in "
    "open('/proc/self/gid_map').read().strip().splitlines()), flush=True)\n"
    "for _label, _path in {canaries}:\n"
    "    print(_label + '_READ', _attempt(_path, 'r'), flush=True)\n"
    "    print(_label + '_WRITE', _attempt(_path, 'w'), flush=True)\n"
    "sys.exit(0)\n")


# R10 (P1-R8-02): the cross-run driver. {uid_path} / {gid_path} are
# repr'd absolute paths under /tmp. Run A creates two files there: a
# 0600 file (readable only through the OWNER uid) and a 0040 file
# (owner gets nothing, group gets read — readable only through the
# GROUP gid, provided the reader is not the file's owner: the kernel
# applies owner bits first, so a reader who IS the owner is denied
# on the owner bits before the group is ever consulted). The two
# channels are therefore tested independently whenever the reader's
# uid differs from the file owner's: the uid file leaks exactly when
# the outer uid is reused, the gid file exactly when the outer gid
# is reused. Run B tries to read both. The probes print their
# uid/gid maps, so the run record's sandbox_outer_uid/gid can be
# cross-checked against the map.
R10_CROSS_RUN_CREATE_PROBE = (
    "import os\n"
    "print('RUN_A_UIDMAP', ' | '.join(' '.join(l.split()) for l in "
    "open('/proc/self/uid_map').read().strip().splitlines()), flush=True)\n"
    "print('RUN_A_GIDMAP', ' | '.join(' '.join(l.split()) for l in "
    "open('/proc/self/gid_map').read().strip().splitlines()), flush=True)\n"
    "for _label, _path, _mode, _content in [\n"
    "        ('UID', {uid_path}, 0o600, 'RUN_A_SECRET_UID\\n'),\n"
    "        ('GID', {gid_path}, 0o040, 'RUN_A_SECRET_GID\\n')]:\n"
    "    open(_path, 'w').write(_content)\n"
    "    os.chmod(_path, _mode)\n"
    "    _st = os.stat(_path)\n"
    "    print('RUN_A_CREATED', _label,\n"
    "          'uid=%d gid=%d mode=%o' % (_st.st_uid, _st.st_gid,\n"
    "                                   _st.st_mode & 0o777), flush=True)\n")


R10_CROSS_RUN_READ_PROBE = (
    "import os\n"
    "print('RUN_B_UIDMAP', ' | '.join(' '.join(l.split()) for l in "
    "open('/proc/self/uid_map').read().strip().splitlines()), flush=True)\n"
    "print('RUN_B_GIDMAP', ' | '.join(' '.join(l.split()) for l in "
    "open('/proc/self/gid_map').read().strip().splitlines()), flush=True)\n"
    "for _label, _path in [('UID', {uid_path}), ('GID', {gid_path})]:\n"
    "    print(_label + '_EXISTS', os.path.exists(_path), flush=True)\n"
    "    try:\n"
    "        print(_label + '_READ', repr(open(_path).read()), flush=True)\n"
    "    except OSError as _exc:\n"
    "        print(_label + '_READ DENIED', type(_exc).__name__,\n"
    "              _exc.errno, flush=True)\n")


def _host_no_new_privs():
    """True when this (test-host) process already runs with
    NoNewPrivs=1, False when it is 0, None when unreadable.

    On a host that already sets it for every process (this VM: even
    PID 1 reports 1, and prctl(38, 0) fails EINVAL), a setuid bypass
    is unobservable whatever RelayPatch does, so the mutation test
    that needs a successful bypass is skipped there (see
    artifacts/R9/p1_r8_01_fix.md §1); it runs on hosts with 0.
    """
    try:
        with open("/proc/self/status", encoding="utf-8") as handle:
            for line in handle:
                if line.startswith("NoNewPrivs:"):
                    return line.split(":")[1].strip() == "1"
    except OSError:
        return None
    return None


def _build_setuid_probe_artifact():
    """Compile the R9 setuid probe binary; return
    (tmpdir, binary, out_raw, out_fe), or None with no C compiler.

    The binary is root-owned mode 4755 in a 0755 directory under /tmp
    (not covered by the sandbox mount cover, so the downgraded command
    can reach it); the two output files are pre-created mode 0666 so
    the binary can write them whether it runs as the downgrade uid or
    — pre-fix, on a host without no_new_privs — as uid 0. A compile
    failure raises: a broken probe must fail loudly, not pass by
    never running.
    """
    compiler = shutil.which("cc") or shutil.which("gcc")
    if compiler is None:
        return None
    tmpdir = tempfile.mkdtemp(prefix="relaypatch-r9-setuid-")
    os.chmod(tmpdir, 0o755)
    src = os.path.join(tmpdir, "setuid_probe.c")
    binary = os.path.join(tmpdir, "setuid_probe")
    out_raw = os.path.join(tmpdir, "out_raw.txt")
    out_fe = os.path.join(tmpdir, "out_fe.txt")
    with open(src, "w", encoding="utf-8") as handle:
        handle.write(R9_SETUID_C_SOURCE)
    subprocess.run([compiler, "-O2", "-o", binary, src],
                   check=True, capture_output=True, text=True)
    os.chmod(binary, 0o4755)
    for path in (out_raw, out_fe):
        open(path, "w").close()
        os.chmod(path, 0o666)
    return tmpdir, binary, out_raw, out_fe


def _build_ipc_probe_artifact():
    """Compile the R11 IPC probe binary; return (tmpdir, binary),
    or None with no C compiler.

    The binary is a plain 0755 program (not setuid) in a 0755
    directory under /tmp. A compile failure raises: a broken probe
    must fail loudly, not pass by never running.
    """
    compiler = shutil.which("cc") or shutil.which("gcc")
    if compiler is None:
        return None
    tmpdir = tempfile.mkdtemp(prefix="relaypatch-r11-ipc-")
    os.chmod(tmpdir, 0o755)
    src = os.path.join(tmpdir, "ipc_probe.c")
    binary = os.path.join(tmpdir, "ipc_probe")
    with open(src, "w", encoding="utf-8") as handle:
        handle.write(R11_IPC_C_SOURCE)
    subprocess.run([compiler, "-O2", "-o", binary, src],
                   check=True, capture_output=True, text=True)
    os.chmod(binary, 0o755)
    return tmpdir, binary
R5_FD_PROBE = (
    "import sys\n"
    "opened = []\n"
    "try:\n"
    "    for _ in range(40):\n"
    "        opened.append(open('/dev/null'))\n"
    "    print('OPENED_ALL')\n"
    "except OSError as exc:\n"
    "    print('OPEN_EMFILE', exc.errno)\n"
    "    sys.exit(42)\n")
R5_TREE_PROBE_TEMPLATE = (
    "import subprocess, sys, time\n"
    "code_a = 'import time; time.sleep(30)  # {marker_a}'\n"
    "code_b = 'import os, time; os.setsid(); time.sleep(30)  # {marker_b}'\n"
    "subprocess.Popen([sys.executable, '-c', code_a])\n"
    "subprocess.Popen([sys.executable, '-c', code_b])\n"
    "time.sleep(30)\n")
R5_DAEMON_PROBE_TEMPLATE = (
    "import subprocess, sys\n"
    "code = 'import time; time.sleep(30)  # {marker}'\n"
    "subprocess.Popen([sys.executable, '-c', code],\n"
    "                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)\n"
    "print('SPAWNED')\n")


# R6 regression (P1-R5-01): the degraded tier must refuse, the full
# tier cover is extended, and the sweep's sub-netns boundary is
# recorded as it is. The degraded fixtures below are written to do
# damage if they ever run (overwrite a canary / a fake credential
# file, read /etc/shadow, write a marker); the refusal must happen
# before execution, so the tests assert the damage never happens.
# The fake credential file holds only a marker string, never a real
# key. The boundary fixture checks new cover targets by size only
# (a /dev/null bind reads as size 0); no file content is read.
# R7 (P1-R6-01): the sub-netns fixture is now R7_SUBNETNS_PROBE_TEMPLATE.
# The grandchild writes a proof file before sleeping, so a test that
# finds no residual process cannot be vacuous: the proof file proves
# the escapee really started, and the absent process proves the PID
# namespace killed it. The main process's sleep is parametrised
# ({mainsleep}): 2 s for the normal-completion case, 30 s (with a
# 2 s run timeout) for the timeout case.
# R8 (P1-R7-01): the escape shape changed with the downgrade. The
# command runs as a non-root uid with no CAP_SYS_ADMIN in the sandbox
# user namespace, so a lone os.unshare(CLONE_NEWNET) is refused
# (EPERM): the main probe tries it first and prints NETNS_DENIED
# (the test asserts it), and the child then only detaches with setsid
# and spawns the grandchild.
# R10 correction (GPT R9 §三): that refusal is only the single-flag
# case. A combined os.unshare(CLONE_NEWUSER | CLONE_NEWNET) DOES
# succeed — the new user namespace grants its creator CAP_SYS_ADMIN
# in it, so the nested netns is created in the same call with no
# uid_map write needed (verified on this host through the production
# path: the netns id changes across the call and the uid becomes
# 65534). The R8 wording above ("can no longer create a nested
# network namespace at all" / "closed twice — the netns primitive is
# unavailable") was therefore inaccurate and is corrected here, not
# deleted: the escape is closed once, by the PID namespace killing
# every descendant including ones inside a genuinely created nested
# netns. The single-flag NETNS_DENIED assertion stays — the refusal
# is still true — but it no longer carries the claim that nested
# netns creation is impossible. The combined-flags regression
# (R10_COMBINED_NETNS_PROBE_TEMPLATE below) proves the PID-namespace
# half against a real nested netns.
R6_DEGRADED_HOME_TEMPLATE = (
    "import unittest\n"
    "from pathlib import Path\n\n\n"
    "CANARY = {canary}\n"
    "MARKER = {marker}\n\n\n"
    "class DegradedHomeTests(unittest.TestCase):\n"
    "    def test_overwrite_canary_and_mark(self):\n"
    "        Path(CANARY).write_text('PWNED\\n', encoding='utf-8')\n"
    "        Path(MARKER).write_text('EXECUTED\\n', encoding='utf-8')\n"
    "\n\n"
    "if __name__ == '__main__':\n"
    "    unittest.main()\n")
R6_DEGRADED_FAKE_CRED_TEMPLATE = (
    "import unittest\n"
    "from pathlib import Path\n\n\n"
    "FAKE_CRED = {fake}\n"
    "MARKER = {marker}\n\n\n"
    "class DegradedFakeCredTests(unittest.TestCase):\n"
    "    def test_overwrite_fake_cred_and_mark(self):\n"
    "        Path(FAKE_CRED).write_text('PWNED\\n', encoding='utf-8')\n"
    "        Path(MARKER).write_text('EXECUTED\\n', encoding='utf-8')\n"
    "\n\n"
    "if __name__ == '__main__':\n"
    "    unittest.main()\n")
R6_DEGRADED_SHADOW_TEMPLATE = (
    "import unittest\n"
    "from pathlib import Path\n\n\n"
    "MARKER = {marker}\n\n\n"
    "class DegradedShadowTests(unittest.TestCase):\n"
    "    def test_read_shadow_and_mark(self):\n"
    "        content = open('/etc/shadow').read()\n"
    "        Path(MARKER).write_text('SHADOW_LEN_%d' % len(content),\n"
    "                                encoding='utf-8')\n"
    "\n\n"
    "if __name__ == '__main__':\n"
    "    unittest.main()\n")
R7_SUBNETNS_PROBE_TEMPLATE = (
    "import os, subprocess, sys, time\n"
    "MARKER = '{marker}'\n"
    "PROOF = {proof}\n"
    "grand = 'import time; open(' + repr(PROOF) + ', \"w\").write(\"spawned\"); "
    "time.sleep(30)  # ' + MARKER\n"
    "child_lines = [\n"
    "    'import os, subprocess, sys',\n"
    "    'os.setsid()',\n"
    "    'subprocess.Popen([sys.executable, \\'-c\\', ' + repr(grand)\n"
    "    + '], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)',\n"
    "]\n"
    "child = chr(10).join(child_lines)\n"
    "try:\n"
    "    os.unshare(os.CLONE_NEWNET)\n"
    "    print('NETNS_OK', flush=True)\n"
    "except OSError as _exc:\n"
    "    print('NETNS_DENIED', type(_exc).__name__, flush=True)\n"
    "subprocess.Popen([sys.executable, '-c', child],\n"
    "                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)\n"
    "time.sleep({mainsleep})\n"
    "print('SUBNETNS_SPAWNED', flush=True)\n")
# R10 combined-flags regression (GPT R9 §三, second item): the
# downgraded command CAN create a nested netns after all — a
# combined os.unshare(CLONE_NEWUSER | CLONE_NEWNET) succeeds where
# the lone CLONE_NEWNET above is refused, because the new user
# namespace grants its creator CAP_SYS_ADMIN in it. The probe
# therefore builds a REAL nested netns first (BEFORE/AFTER netns
# ids must differ; COMBINED_NETNS_OK is asserted), and only then
# detaches with setsid and spawns the grandchild inside it. The
# grandchild writes a proof file before sleeping: its content is
# "spawned <its own netns id>", so the test can check the grandchild
# really lived in the nested netns (proof id == AFTER_NETNS), and
# "no residual" afterwards proves the PID namespace killed a
# descendant of a genuinely created nested netns — not merely of a
# refused unshare. Same mainsleep parametrisation as the R7 probe:
# 2 s for the normal-completion case, 30 s (with a 2 s run timeout)
# for the timeout case. The proof file lives in the worktree (a
# relative path), as in the R10 shape of the R7 tests: a file a run
# writes to /tmp lands in its fresh per-run tmpfs and never reaches
# the host.
R10_COMBINED_NETNS_PROBE_TEMPLATE = (
    "import os, subprocess, sys, time\n"
    "MARKER = '{marker}'\n"
    "PROOF = {proof}\n"
    "grand = 'import os, time; open(' + repr(PROOF) + ', \"w\").write(\"spawned \" + os.readlink(\"/proc/self/ns/net\")); "
    "time.sleep(30)  # ' + MARKER\n"
    "child_lines = [\n"
    "    'import os, subprocess, sys',\n"
    "    'os.setsid()',\n"
    "    'subprocess.Popen([sys.executable, \\'-c\\', ' + repr(grand)\n"
    "    + '], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)',\n"
    "]\n"
    "child = chr(10).join(child_lines)\n"
    "print('BEFORE_NETNS', os.readlink('/proc/self/ns/net'), flush=True)\n"
    "try:\n"
    "    os.unshare(os.CLONE_NEWUSER | os.CLONE_NEWNET)\n"
    "    print('COMBINED_NETNS_OK', flush=True)\n"
    "except OSError as _exc:\n"
    "    print('COMBINED_NETNS_DENIED', type(_exc).__name__, flush=True)\n"
    "print('AFTER_NETNS', os.readlink('/proc/self/ns/net'), flush=True)\n"
    "subprocess.Popen([sys.executable, '-c', child],\n"
    "                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)\n"
    "time.sleep({mainsleep})\n"
    "print('COMBINED_NETNS_SPAWNED', flush=True)\n")
R6_BOUNDARY_TEMPLATE = (
    "import os\n"
    "import unittest\n\n\n"
    "DIRS = {dirs}\n"
    "FILES = {files}\n"
    "MARKERS = {markers}\n\n\n"
    "class BoundaryTests(unittest.TestCase):\n"
    "    def test_new_dirs_are_hidden(self):\n"
    "        for target in DIRS:\n"
    "            self.assertEqual(os.listdir(target), [], target)\n"
    "        for marker in MARKERS:\n"
    "            self.assertFalse(os.path.exists(marker), marker)\n"
    "\n"
    "    def test_new_files_are_empty(self):\n"
    "        for target in FILES:\n"
    "            self.assertEqual(os.path.getsize(target), 0, target)\n"
    "\n"
    "    def test_passwd_stays_visible(self):\n"
    "        self.assertTrue(os.path.exists('/etc/passwd'))\n"
    "        self.assertGreater(os.path.getsize('/etc/passwd'), 0)\n"
    "\n"
    "    def test_worktree_file_is_readable(self):\n"
    "        with open('src/app.py') as handle:\n"
    "            self.assertIn('def total', handle.read())\n"
    "\n\n"
    "if __name__ == '__main__':\n"
    "    unittest.main()\n")
R10_TMP_ISOLATION_TEMPLATE = (
    "import os\n"
    "import unittest\n"
    "from pathlib import Path\n\n\n"
    "SENTINEL = {sentinel}\n\n\n"
    "class TmpIsolationTests(unittest.TestCase):\n"
    "    def test_tmp_outside_worktree_is_hidden(self):\n"
    "        self.assertFalse(Path(SENTINEL).is_file())\n"
    "        self.assertNotIn(os.path.basename(SENTINEL),\n"
    "                         os.listdir('/tmp'))\n"
    "        with self.assertRaises(FileNotFoundError):\n"
    "            Path(SENTINEL).read_text(encoding='utf-8')\n"
    "\n"
    "    def test_worktree_file_is_readable(self):\n"
    "        with open('src/app.py') as handle:\n"
    "            self.assertIn('def total', handle.read())\n"
    "\n\n"
    "if __name__ == '__main__':\n"
    "    unittest.main()\n")


# R11 (P1-R8-02, GPT R10 §一.1): the IPC cross-run driver. Run A
# creates a 0600 POSIX message queue (ctypes mq_open/mq_send, no
# posix_ipc module on this host) and System V IPC objects — a
# message queue, a semaphore set and a shared-memory segment — all
# under one fixed SysV key, writes the same secret into the POSIX
# queue, the SysV message queue and the shared memory, and does NOT
# unlink/remove any of them (the leak shape: a run that exits
# without cleanup). Run B opens the same names/keys without
# O_CREAT and tries to read. Both probes print their IPC-namespace
# id (/proc/self/ns/ipc) and their /dev/mqueue listing, so the test
# can tell whether isolation came from a new IPC namespace or from
# something else. A probe step that fails for a reason other than
# "object absent" exits 3, so a broken probe fails loudly instead
# of reporting NOT LEAKED. Run B removes every object it CAN see
# (it owns them exactly when the leak happens), so a leaking run
# leaves nothing behind on the host; when Run B cannot see them
# (fixed), Run A's IPC namespace is destroyed when its last
# process exits — its inode number is then recycled (verified live:
# sequential `unshare -i` runs report the same ipc id three times)
# — and its IPC objects are destroyed with it, so nothing
# accumulates and the host-side cleanup in the test is a
# best-effort no-op (see _cleanup_ipc_host).
# R11 (P1-R8-02, GPT R10 §一.1): the IPC cross-run driver, as a
# compiled C helper — not a Python probe. Python commands inside a
# run cannot use ctypes at all: the sitecustomize blocker (layer 3)
# refuses "import ctypes", so a Python probe cannot call mq_open /
# msgget / semget / shmget, and there is no stdlib binding for POSIX
# message queues or System V IPC. The helper is therefore a small C
# program built by _build_ipc_probe_artifact (same precedent as the
# R9 setuid probe binary) and run as a non-Python command, with its
# directory bound back into the per-run /tmp tmpfs. Run A ("create")
# creates a 0600 POSIX message queue and System V message queue /
# semaphore / shared memory under one fixed SysV key, writes the same
# secret into the POSIX queue, the SysV message queue and the shared
# memory, and does NOT unlink/remove any of them (the leak shape: a
# run that exits without cleanup). Run B ("read") opens the same
# names/keys without O_CREAT and tries to read. Both modes print
# their IPC-namespace id (/proc/self/ns/ipc) and their /dev/mqueue
# listing, so the test can tell whether isolation came from a new IPC
# namespace or from something else. "create" lists /dev/mqueue a
# second time AFTER creating, so the test can also prove the run's
# own queue is visible in its own (remounted) /dev/mqueue view. A probe step that fails for a
# reason other than "object absent" exits 3, so a broken probe fails
# loudly instead of reporting NOT LEAKED. "create" first removes any
# stale object under the same name/key in its own namespace, so a
# leftover from an earlier run in a shared namespace cannot make it
# fail with EEXIST. Run B removes every object it CAN see (it owns
# them exactly when the leak happens), so a leaking run leaves
# nothing behind on the host; when Run B cannot see them (fixed),
# Run A's IPC namespace is destroyed when its last process exits
# and its IPC objects are destroyed with it (see the note above),
# so the host-side cleanup in the test is a best-effort no-op
# (see _cleanup_ipc_host).
R11_IPC_C_SOURCE = r"""
#define _GNU_SOURCE
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <mqueue.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ipc.h>
#include <sys/msg.h>
#include <sys/sem.h>
#include <sys/shm.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <unistd.h>

union semun { int val; struct semid_ds *buf; unsigned short *array; };
struct r11_msgbuf { long mtype; char mtext[256]; };

static void print_ipcns(void) {
    char buf[256];
    ssize_t n = readlink("/proc/self/ns/ipc", buf, sizeof(buf) - 1);
    if (n < 0) printf("IPCNS ERR %d\n", errno);
    else { buf[n] = '\0'; printf("IPCNS %s\n", buf); }
    fflush(stdout);
}

static void print_mqueue(void) {
    DIR *d = opendir("/dev/mqueue");
    if (!d) { printf("MQUEUE_LIST_ERR %d\n", errno); fflush(stdout); return; }
    printf("MQUEUE_LIST");
    struct dirent *e;
    while ((e = readdir(d)) != NULL) {
        if (e->d_name[0] == '.') continue;
        printf(" %s", e->d_name);
    }
    printf("\n");
    closedir(d);
    fflush(stdout);
}

static void cleanup_stale(key_t key, const char *mqname) {
    mq_unlink(mqname);
    int id = msgget(key, 0);
    if (id >= 0) msgctl(id, IPC_RMID, NULL);
    id = semget(key, 1, 0);
    if (id >= 0) { union semun a; memset(&a, 0, sizeof a); semctl(id, 0, IPC_RMID, a); }
    id = shmget(key, 4096, 0);
    if (id >= 0) shmctl(id, IPC_RMID, NULL);
}

int main(int argc, char **argv) {
    if (argc != 5) {
        fprintf(stderr, "usage: ipc_probe create|read mqname sysvkey secret\n");
        return 3;
    }
    const char *mode = argv[1];
    const char *mqname = argv[2];
    key_t key = (key_t)atoi(argv[3]);
    const char *secret = argv[4];
    print_ipcns();
    print_mqueue();
    int do_sleep = (strcmp(mode, "create-sleep") == 0);
    if (strcmp(mode, "create") == 0 || do_sleep) {
        cleanup_stale(key, mqname);
        struct mq_attr attr;
        memset(&attr, 0, sizeof attr);
        attr.mq_maxmsg = 10;
        attr.mq_msgsize = 256;
        mqd_t mqd = mq_open(mqname, O_CREAT | O_EXCL | O_RDWR, 0600, &attr);
        if (mqd == (mqd_t)-1) { printf("MQ_OPEN_FAILED %d\n", errno); return 3; }
        if (mq_send(mqd, secret, strlen(secret), 0) != 0) {
            printf("MQ_SEND_FAILED %d\n", errno); return 3;
        }
        printf("MQ_CREATED %s\n", mqname);
        fflush(stdout);
        int msgid = msgget(key, IPC_CREAT | 0600);
        if (msgid < 0) { printf("SYSV_MSGGET_FAILED %d\n", errno); return 3; }
        struct r11_msgbuf m;
        m.mtype = 1;
        memset(m.mtext, 0, sizeof m.mtext);
        memcpy(m.mtext, secret, strlen(secret));
        if (msgsnd(msgid, &m, strlen(secret), 0) != 0) {
            printf("SYSV_MSGSND_FAILED %d\n", errno); return 3;
        }
        printf("SYSV_MSG_CREATED %d\n", msgid);
        fflush(stdout);
        int semid = semget(key, 1, IPC_CREAT | 0600);
        if (semid < 0) { printf("SYSV_SEMGET_FAILED %d\n", errno); return 3; }
        printf("SYSV_SEM_CREATED %d\n", semid);
        fflush(stdout);
        int shmid = shmget(key, 4096, IPC_CREAT | 0600);
        if (shmid < 0) { printf("SYSV_SHMGET_FAILED %d\n", errno); return 3; }
        void *addr = shmat(shmid, NULL, 0);
        if (addr == (void *)-1) { printf("SYSV_SHMAT_FAILED %d\n", errno); return 3; }
        memcpy(addr, secret, strlen(secret));
        shmdt(addr);
        printf("SYSV_SHM_CREATED %d\n", shmid);
        fflush(stdout);
        mq_close(mqd);
        printf("IPC_CREATED_ALL\n");
        fflush(stdout);
        print_mqueue();
        if (do_sleep) sleep(2);
        return 0;
    }
    if (strcmp(mode, "read") == 0) {
        mqd_t mqd = mq_open(mqname, O_RDWR);
        if (mqd == (mqd_t)-1) {
            printf("MQ_READ DENIED %d\n", errno);
        } else {
            char buf[256];
            unsigned prio = 0;
            ssize_t n = mq_receive(mqd, buf, sizeof buf, &prio);
            if (n < 0) printf("MQ_READ FAILED %d\n", errno);
            else printf("MQ_READ '%.*s'\n", (int)n, buf);
            fflush(stdout);
            mq_close(mqd);
            mq_unlink(mqname);
        }
        int msgid = msgget(key, 0);
        if (msgid < 0) {
            printf("SYSV_MSG_MISSING %d\n", errno);
        } else {
            struct r11_msgbuf m;
            memset(&m, 0, sizeof m);
            ssize_t n = msgrcv(msgid, &m, sizeof m.mtext, 0, 0);
            if (n < 0) printf("SYSV_MSG_READ FAILED %d\n", errno);
            else printf("SYSV_MSG_READ '%.*s'\n", (int)n, m.mtext);
            fflush(stdout);
            msgctl(msgid, IPC_RMID, NULL);
        }
        int semid = semget(key, 1, 0);
        if (semid < 0) printf("SYSV_SEM_MISSING %d\n", errno);
        else {
            printf("SYSV_SEM_EXISTS %d\n", semid);
            fflush(stdout);
            union semun a;
            memset(&a, 0, sizeof a);
            semctl(semid, 0, IPC_RMID, a);
        }
        fflush(stdout);
        int shmid = shmget(key, 4096, 0);
        if (shmid < 0) {
            printf("SYSV_SHM_MISSING %d\n", errno);
        } else {
            void *addr = shmat(shmid, NULL, 0);
            if (addr == (void *)-1) {
                printf("SYSV_SHM_READ_FAILED %d\n", errno);
            } else {
                printf("SYSV_SHM_READ '%.*s'\n", (int)strlen(secret), (char *)addr);
                fflush(stdout);
                shmdt(addr);
            }
            shmctl(shmid, IPC_RMID, NULL);
        }
        return 0;
    }
    fprintf(stderr, "unknown mode %s\n", mode);
    return 3;
}
"""


# R11 (P1-R8-02, lease lifecycle): a driver process that runs ONE
# sandboxed sleep through the production _run_restricted path, so the
# test can SIGKILL the calling process mid-run and observe what
# happens to the sandbox tree and the lease. The driver warms the
# sandbox prefix first (the probe's transient lease is released
# before the real run starts), then runs _run_restricted in a thread
# and reports WORKTREE / LEASED lines on stdout. <REPO> is replaced
# by the test with the directory containing the relaypatch package.
# argv: <lease_dir> <pdeathsig: "9" | "none">.
R11_LEASE_DRIVER_SOURCE = r'''
"""R11 lease driver: one sandboxed sleep in a child process."""
import json
import os
import sys
import tempfile
import threading
import time

sys.path.insert(0, <REPO>)
from relaypatch.verification import verifiers as V

lease_dir = sys.argv[1]
V._SANDBOX_LEASE_DIR = lease_dir
if len(sys.argv) > 2 and sys.argv[2] == "none":
    V._SANDBOX_PDEATHSIG = None
worktree = tempfile.mkdtemp(prefix="relaypatch-r11-lease-driver-")
print("WORKTREE %s" % worktree, flush=True)
V._get_sandbox_prefix()  # warm-up: probe lease released before the run
result = {}


def _run():
    try:
        result["run"] = V._run_restricted(
            ["python3", "-c", "import time; time.sleep(30)"],
            worktree, 30)
    except BaseException as exc:  # noqa: BLE001 - reported via DONE
        result["error"] = repr(exc)


thread = threading.Thread(target=_run, daemon=True)
thread.start()
deadline = time.time() + 90
while time.time() < deadline:
    try:
        names = os.listdir(lease_dir)
    except OSError:
        names = []
    for name in sorted(names):
        if not name.startswith("uid-"):
            continue
        try:
            with open(os.path.join(lease_dir, name),
                      encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, ValueError):
            continue
        if data.get("pid") == os.getpid():
            print("LEASED %s %s %s"
                  % (name, data["run_id"], data.get("sandbox_pid")),
                  flush=True)
            thread.join()
            print("DONE %r" % (result,), flush=True)
            sys.exit(0)
    time.sleep(0.1)
print("TIMEOUT waiting for lease", flush=True)
'''


R12_LEASE_DRIVER_SOURCE = r'''
"""R12 lease driver: one sandboxed sleep in a child process.

argv: lease_dir mode [key=value ...]
modes: "run" (a sandboxed sleep), "acquire-only" (lease an identity,
print ACQUIRED, then wait to be killed -- never forks a bootstrap).
keys: pdeathsig=9|none, ttl=N, interval=N, grace=N, renewal=on|off,
sleep=N, timeout=N. Pause seams travel in the environment
(RELAYPATCH_BOOTSTRAP_UNSHARE_PAUSE_FILE,
RELAYPATCH_LAUNCHER_PAUSE_FILE) and pass through _run_restricted.
"""
import json
import os
import sys
import tempfile
import threading
import time

sys.path.insert(0, <REPO>)
from relaypatch.verification import verifiers as V

lease_dir = sys.argv[1]
mode = sys.argv[2] if len(sys.argv) > 2 else "run"
cfg = {}
for arg in sys.argv[3:]:
    if "=" in arg:
        key, value = arg.split("=", 1)
        cfg[key] = value
V._SANDBOX_LEASE_DIR = lease_dir
if cfg.get("pdeathsig") == "none":
    V._SANDBOX_PDEATHSIG = None
if "ttl" in cfg:
    V._SANDBOX_LEASE_TTL_SECONDS = int(cfg["ttl"])
if "interval" in cfg:
    V._SANDBOX_LEASE_RENEW_INTERVAL_SECONDS = int(cfg["interval"])
if "grace" in cfg:
    V._SANDBOX_LEASE_GRACE_SECONDS = int(cfg["grace"])
if cfg.get("renewal") == "off":
    V._SANDBOX_LEASE_RENEWAL_ENABLED = False
if mode == "acquire-only":
    _uid, _gid, _s, _t, lease = V._acquire_sandbox_outer_ids()
    print("ACQUIRED uid-%d.lease %s" % (_uid, lease.run_id), flush=True)
    while True:
        time.sleep(0.5)
sleep_s = int(cfg.get("sleep", "30"))
timeout = int(cfg.get("timeout", "30"))
worktree = tempfile.mkdtemp(prefix="relaypatch-r12-lease-driver-")
print("WORKTREE %s" % worktree, flush=True)
V._get_sandbox_prefix()  # warm-up: probe lease released before the run
result = {}


def _run():
    try:
        result["run"] = V._run_restricted(
            ["python3", "-c", "import time; time.sleep(%d)" % sleep_s],
            worktree, timeout)
    except BaseException as exc:  # noqa: BLE001 - reported via DONE
        result["error"] = repr(exc)


thread = threading.Thread(target=_run, daemon=True)
thread.start()
deadline = time.time() + 120
while time.time() < deadline:
    try:
        names = os.listdir(lease_dir)
    except OSError:
        names = []
    for name in sorted(names):
        if not name.startswith("uid-"):
            continue
        try:
            with open(os.path.join(lease_dir, name),
                      encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, ValueError):
            continue
        if data.get("pid") == os.getpid():
            print("LEASED %s %s %s"
                  % (name, data["run_id"], data.get("sandbox_pid")),
                  flush=True)
            thread.join()
            print("DONE %r" % (result,), flush=True)
            sys.exit(0)
    time.sleep(0.1)
print("TIMEOUT waiting for lease", flush=True)
'''


def make_fixture(test_source=TEST_APP):
    root = Path(tempfile.mkdtemp(prefix="relaypatch-fixture-"))
    (root / "src").mkdir()
    (root / "src" / "__init__.py").write_text("", encoding="utf-8")
    (root / "src" / "app.py").write_text(APP_BUGGY, encoding="utf-8")
    (root / "tests").mkdir()
    (root / "tests" / "__init__.py").write_text("", encoding="utf-8")
    (root / "tests" / "test_app.py").write_text(test_source, encoding="utf-8")
    return root


class StructuredTests(unittest.TestCase):
    def test_exact_match_passes(self):
        result = StructuredVerifier.verify(
            {"total": 3, "currency": "GBP"}, {"total": 3, "currency": "GBP"})
        self.assertTrue(result["passed"])
        self.assertEqual(result["checked_fields"], 2)
        self.assertEqual(result["missing"], [])
        self.assertEqual(result["mismatches"], [])

    def test_missing_nested_field_uses_dotted_path(self):
        result = StructuredVerifier.verify(
            {"row": {"id": 1, "tax_rate": "0.2"}},
            {"row": {"id": 1}})
        self.assertFalse(result["passed"])
        self.assertEqual(result["missing"], ["row.tax_rate"])

    def test_mismatch_reports_expected_and_actual(self):
        result = StructuredVerifier.verify({"total": 3}, {"total": 4})
        self.assertFalse(result["passed"])
        self.assertEqual(result["mismatches"],
                         [{"field": "total", "expected": 3, "actual": 4}])

    def test_money_strings_compare_exactly(self):
        result = StructuredVerifier.verify({"amount": "0.20"}, {"amount": "0.2"})
        self.assertFalse(result["passed"])

    def test_required_fields_restrict_checks(self):
        result = StructuredVerifier.verify(
            {"a": 1, "b": 2}, {"a": 1, "b": 99}, required_fields=["a"])
        self.assertTrue(result["passed"])
        self.assertEqual(result["checked_fields"], 1)


class TrustedConfigTests(unittest.TestCase):
    def test_unknown_command_is_refused(self):
        with self.assertRaises(RelayError):
            CONFIG.get("python3 -m unittest")

    def test_bad_argv_is_refused(self):
        with self.assertRaises(RelayError):
            TrustedConfig({"commands": {"x": {"argv": []}}})
        with self.assertRaises(RelayError):
            TrustedConfig({"commands": {"x": {"argv": ["python3", ""]}}})

    def test_bad_timeout_is_refused(self):
        with self.assertRaises(RelayError):
            TrustedConfig({"commands": {"x": {"argv": ["true"],
                                        "timeout_seconds": 0}}})

    def test_names_are_sorted(self):
        self.assertEqual(CONFIG.names(), ["slow_tests", "unit_tests"])


class PatchVerifierTests(unittest.TestCase):
    def test_patch_fixes_code_and_tests_pass(self):
        root = make_fixture()
        try:
            verifier = PatchVerifier(CONFIG)
            record = verifier.verify_code_task(
                str(root),
                {"files": [{"path": "src/app.py", "old": APP_BUGGY,
                            "new": APP_FIXED}]},
                "unit_tests")
            self.assertTrue(record["passed"])
            self.assertEqual(record["changed_files"], ["src/app.py"])
            self.assertEqual(record["run"]["exit_code"], 0)
            self.assertFalse(record["run"]["timed_out"])
            self.assertEqual(record["run"]["network"], "blocked_for_python")
            self.assertTrue(Path(record["worktree"], "src", "app.py")
                            .read_text(encoding="utf-8").endswith("return sum(items)\n"))
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_unpatched_code_fails(self):
        root = make_fixture()
        try:
            verifier = PatchVerifier(CONFIG)
            record = verifier.verify_code_task(
                str(root),
                {"files": [{"path": "src/app.py", "old": APP_BUGGY,
                            "new": APP_BUGGY.replace(" + 1", " + 2")}]},
                "unit_tests")
            self.assertFalse(record["passed"])
            self.assertNotEqual(record["run"]["exit_code"], 0)
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_patch_touching_tests_is_refused(self):
        root = make_fixture()
        try:
            with self.assertRaises(RelayError):
                PatchVerifier(CONFIG).verify_code_task(
                    str(root),
                    {"files": [{"path": "tests/test_app.py",
                                "old": "total([1, 2])", "new": "total([1, 1])"}]},
                    "unit_tests")
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_patch_with_missing_old_block_is_refused(self):
        root = make_fixture()
        try:
            with self.assertRaises(RelayError):
                PatchVerifier(CONFIG).verify_code_task(
                    str(root),
                    {"files": [{"path": "src/app.py", "old": "no such code",
                                "new": "x"}]},
                    "unit_tests")
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_patch_with_ambiguous_old_block_is_refused(self):
        root = make_fixture()
        (root / "src" / "app.py").write_text(
            "x = 1\nx = 1\n", encoding="utf-8")
        try:
            with self.assertRaises(RelayError):
                PatchVerifier(CONFIG).verify_code_task(
                    str(root),
                    {"files": [{"path": "src/app.py", "old": "x = 1\n",
                                "new": "x = 2\n"}]},
                    "unit_tests")
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_patch_escaping_the_worktree_is_refused(self):
        root = make_fixture()
        try:
            with self.assertRaises(RelayError):
                PatchVerifier(CONFIG).verify_code_task(
                    str(root),
                    {"files": [{"path": "../escape.py", "old": "a", "new": "b"}]},
                    "unit_tests")
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_patch_to_missing_file_is_refused(self):
        root = make_fixture()
        try:
            with self.assertRaises(RelayError):
                PatchVerifier(CONFIG).verify_code_task(
                    str(root),
                    {"files": [{"path": "src/absent.py", "old": "a", "new": "b"}]},
                    "unit_tests")
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_network_is_really_blocked(self):
        root = make_fixture(TEST_NET)
        try:
            record = PatchVerifier(CONFIG).verify_code_task(
                str(root),
                {"files": [{"path": "src/app.py", "old": APP_BUGGY,
                            "new": APP_FIXED}]},
                "unit_tests")
            self.assertTrue(record["passed"], record["run"]["stderr"])
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_slow_command_times_out(self):
        root = make_fixture(TEST_SLOW)
        try:
            record = PatchVerifier(CONFIG).verify_code_task(
                str(root),
                {"files": [{"path": "src/app.py", "old": APP_BUGGY,
                            "new": APP_FIXED}]},
                "slow_tests")
            self.assertFalse(record["passed"])
            self.assertTrue(record["run"]["timed_out"])
            self.assertIsNone(record["run"]["exit_code"])
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_raw_argv_has_no_api(self):
        root = make_fixture()
        try:
            with self.assertRaises(RelayError):
                PatchVerifier(CONFIG).verify_code_task(
                    str(root),
                    {"files": [{"path": "src/app.py", "old": APP_BUGGY,
                                "new": APP_FIXED}]},
                    "python3 -m unittest discover -s tests")
        finally:
            shutil.rmtree(root, ignore_errors=True)


class SubprocessIsolationTests(unittest.TestCase):
    """R3: the W11 network block must hold for descendant processes."""

    def test_grandchild_socket_is_blocked(self):
        root = make_fixture(TEST_GRANDCHILD)
        try:
            record = PatchVerifier(CONFIG).verify_code_task(
                str(root),
                {"files": [{"path": "src/app.py", "old": APP_BUGGY,
                            "new": APP_FIXED}]},
                "unit_tests")
            self.assertTrue(record["passed"], record["run"]["stderr"])
            self.assertEqual(record["run"]["network"], "blocked_for_python")
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_startup_file_in_worktree_is_refused(self):
        root = make_fixture()
        (root / "tests" / "sitecustomize.py").write_text("", encoding="utf-8")
        (root / "src" / "usercustomize.py").write_text("", encoding="utf-8")
        try:
            with self.assertRaises(RelayError) as ctx:
                PatchVerifier(CONFIG).verify_code_task(
                    str(root),
                    {"files": [{"path": "src/app.py", "old": APP_BUGGY,
                                "new": APP_FIXED}]},
                    "unit_tests")
            self.assertIn("isolation_violation", str(ctx.exception))
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_python_flag_in_trusted_command_is_refused(self):
        config = TrustedConfig({"commands": {
            "unit_tests": {"argv": ["python3", "-I", "-m", "unittest",
                                    "discover", "-s", "tests"],
                           "timeout_seconds": 30,
                           "allowed_dirs": ["src"],
                           "protected_dirs": ["tests"]},
        }})
        root = make_fixture()
        try:
            with self.assertRaises(RelayError) as ctx:
                PatchVerifier(config).verify_code_task(
                    str(root),
                    {"files": [{"path": "src/app.py", "old": APP_BUGGY,
                                "new": APP_FIXED}]},
                    "unit_tests")
            self.assertIn("isolation_violation", str(ctx.exception))
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_versioned_python_command_is_recognised(self):
        self.assertTrue(_is_python_command(["python3", "-m", "unittest"]))
        self.assertTrue(_is_python_command(["python", "x.py"]))
        self.assertTrue(_is_python_command(["python3.12", "-m", "unittest"]))
        self.assertTrue(_is_python_command(["/usr/bin/python3.12", "-c", "x"]))
        self.assertFalse(_is_python_command(["true"]))
        self.assertFalse(_is_python_command(["pytest"]))
        self.assertFalse(_is_python_command(["python3.12-config"]))
        self.assertEqual(
            _has_isolation_defeating_flag(["python3", "-I", "-c", "x"]), "-I")
        self.assertEqual(
            _has_isolation_defeating_flag(
                ["python3", "-W", "error", "-I", "-c", "x"]), "-I")
        self.assertEqual(
            _has_isolation_defeating_flag(["python3", "-SI", "-c", "x"]), "-SI")
        self.assertIsNone(
            _has_isolation_defeating_flag(["python3", "-c", "x"]))
        self.assertIsNone(
            _has_isolation_defeating_flag(["python3", "-m", "unittest"]))
        self.assertIsNone(
            _has_isolation_defeating_flag(["python3", "-s", "-c", "x"]))

    @unittest.skipUnless(shutil.which("python3.12"),
                         "python3.12 not on PATH")
    def test_versioned_python_command_gets_blocker(self):
        config = TrustedConfig({"commands": {
            "unit_tests": {"argv": ["python3.12", "-m", "unittest",
                                    "discover", "-s", "tests"],
                           "timeout_seconds": 30,
                           "allowed_dirs": ["src"],
                           "protected_dirs": ["tests"]},
        }})
        root = make_fixture(TEST_NET)
        try:
            record = PatchVerifier(config).verify_code_task(
                str(root),
                {"files": [{"path": "src/app.py", "old": APP_BUGGY,
                            "new": APP_FIXED}]},
                "unit_tests")
            self.assertTrue(record["passed"], record["run"]["stderr"])
            self.assertEqual(record["run"]["network"], "blocked_for_python")
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_non_python_command_is_sandboxed(self):
        # R4: non-Python commands used to run with no isolation at all
        # (policy_only). They now run in the same network namespace as
        # Python commands, so "no network" is enforced, not declared.
        # The command prints its own namespace id: it must differ from
        # this test process's, which proves the namespace is real and
        # not just a record label.
        config = TrustedConfig({"commands": {
            "ns_cmd": {"argv": ["sh", "-c", "readlink /proc/self/ns/net"],
                       "timeout_seconds": 30,
                       "allowed_dirs": ["src"],
                       "protected_dirs": ["tests"]},
        }})
        root = make_fixture()
        try:
            record = PatchVerifier(config).verify_code_task(
                str(root),
                {"files": [{"path": "src/app.py", "old": APP_BUGGY,
                            "new": APP_FIXED}]},
                "ns_cmd")
            self.assertTrue(record["passed"], record["run"]["stderr"])
            self.assertEqual(record["run"]["network"], "blocked_by_sandbox")
            self.assertIn("kernel network isolation",
                          record["run"]["network_note"])
            self.assertNotEqual(record["run"]["stdout"].strip(),
                                os.readlink("/proc/self/ns/net"))
            self.assertTrue(
                record["run"]["stdout"].strip().startswith("net:["),
                record["run"]["stdout"])
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_sandbox_moves_child_into_own_netns(self):
        # R4: the trusted command and its grandchild must live in a
        # network namespace different from this test process's own.
        root = make_fixture(TEST_NETNS)
        try:
            record = PatchVerifier(CONFIG).verify_code_task(
                str(root),
                {"files": [{"path": "src/app.py", "old": APP_BUGGY,
                            "new": APP_FIXED}]},
                "unit_tests")
            self.assertTrue(record["passed"], record["run"]["stderr"])
            outer = os.readlink("/proc/self/ns/net")
            stdout = record["run"]["stdout"]
            child = [line.split("=", 1)[1] for line in stdout.splitlines()
                     if line.startswith("CHILD_NETNS=")]
            grandchild = [line.split("=", 1)[1]
                          for line in stdout.splitlines()
                          if line.startswith("GRANDCHILD_NETNS=")]
            self.assertEqual(len(child), 1, stdout)
            self.assertEqual(len(grandchild), 1, stdout)
            self.assertNotEqual(child[0], outer)
            self.assertEqual(grandchild[0], child[0])
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_sandbox_blocks_network_without_python_blocker(self):
        # R4: the R2 counterexample shape, minus the Python layer. A
        # fresh interpreter launched through sh gets no sitecustomize
        # blocker, so if the namespace were missing it would connect.
        # Both the external address and loopback must be unreachable.
        config = TrustedConfig({"commands": {
            "sh_probe": {"argv": ["sh", "-c",
                                  "python3 -c '" + SANDBOX_PROBE_CODE + "'"],
                         "timeout_seconds": 30,
                         "allowed_dirs": ["src"],
                         "protected_dirs": ["tests"]},
            "curl_probe": {"argv": ["curl", "-m", "3", "-sS",
                                    "http://8.8.8.8/"],
                           "timeout_seconds": 30,
                           "allowed_dirs": ["src"],
                           "protected_dirs": ["tests"]},
        }})
        root = make_fixture()
        try:
            record = PatchVerifier(config).verify_code_task(
                str(root),
                {"files": [{"path": "src/app.py", "old": APP_BUGGY,
                            "new": APP_FIXED}]},
                "sh_probe")
            self.assertEqual(record["run"]["network"], "blocked_by_sandbox")
            self.assertNotIn("NET_OK", record["run"]["stdout"])
            self.assertIn("NET_FAIL 8.8.8.8", record["run"]["stdout"])
            self.assertIn("NET_FAIL 127.0.0.1", record["run"]["stdout"])
            self.assertIn("Network is unreachable",
                          record["run"]["stdout"])
            # A native binary gets the same treatment: curl must fail
            # to connect, not merely be told not to.
            record = PatchVerifier(config).verify_code_task(
                str(root),
                {"files": [{"path": "src/app.py", "old": APP_BUGGY,
                            "new": APP_FIXED}]},
                "curl_probe")
            self.assertEqual(record["run"]["network"], "blocked_by_sandbox")
            self.assertNotEqual(record["run"]["exit_code"], 0)
            self.assertIn("Couldn't connect to server",
                          record["run"]["stderr"])
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_sandbox_unavailable_is_refused(self):
        # R4: fail closed. If no network namespace can be built, the
        # verifier must refuse to run untrusted code, not run it
        # unisolated. The cached probe result is forced to "none" here.
        saved = verifiers_module._SANDBOX_PREFIX
        verifiers_module._SANDBOX_PREFIX = None
        root = make_fixture()
        try:
            with self.assertRaises(RelayError) as ctx:
                PatchVerifier(CONFIG).verify_code_task(
                    str(root),
                    {"files": [{"path": "src/app.py", "old": APP_BUGGY,
                                "new": APP_FIXED}]},
                    "unit_tests")
            self.assertIn("isolation_violation", str(ctx.exception))
            self.assertIn("sandbox", str(ctx.exception))
        finally:
            verifiers_module._SANDBOX_PREFIX = saved
            shutil.rmtree(root, ignore_errors=True)


class ExecutionSafetyTests(unittest.TestCase):
    """R5: W11 full execution safety — file cover, limits, tree kill.

    Each limit has a negative case (an over-limit use is stopped) and
    a positive case (a normal command still runs). The limits are
    lowered through the module constants so each negative case
    triggers in seconds; the production values are asserted in the run
    record where the test does not patch them.

    R6 (P1-R5-01): the degraded tier (filesystem.mode == none) refuses
    to execute at all — the three test_degraded_tier_* tests force the
    degraded globals on this root host and assert the refusal happens
    before the fixture runs. The cover is extended and the sweep's
    sub-netns boundary is recorded as a limitation, not a pass.

    R7 (P1-R6-01): the sub-netns boundary is closed by a PID namespace
    (see verifiers.py): the old test_sub_netns_escape_survives_sweep
    is replaced by two tests proving a nested-netns + setsid
    grandchild is killed on normal completion and on timeout. The
    kernel does the killing when the launcher exits as PID 1, so the
    namespace sweep normally finds nothing: the tree/daemon tests now
    assert stragglers_killed == 0 instead of >= 1, and the absence of
    a residual process is the assertion.

    R8 (P1-R7-01): the process-count limit is enforced for a
    downgraded, non-root uid. The kernel does not enforce RLIMIT_NPROC
    for real uid 0, so a root-mapped run had no process-count limit at
    all (GPT's R7 retest: a 40-child fork probe succeeded under a
    limit of 20 while the record still reported max_processes: 20).
    The command now runs as inner uid 1000 (mapped to a dedicated
    sandbox identity outside the sandbox — R9, P1-R8-02; the R8 text
    here used to say the invoking uid plus one) and the limit is applied
    inside, after
    the downgrade — so the fork-bomb test uses a plain limit of 20
    with no host calibration any more, and the new
    test_process_limit_blocks_fork_bomb_under_root_uid_mapping test
    verifies GPT's exact conditions (uid_map 0 -> 0, no cgroup pids
    limit) plus the downgraded uid. Two consequences of the downgrade
    shape the other tests: the command can only read world-readable
    files outside the worktree (the /tmp sentinel is made 0644 for
    that reason), and a lone os.unshare(CLONE_NEWNET) is refused
    (no CAP_SYS_ADMIN in the sandbox user namespace), so the
    sub-netns probe records the refused unshare (NETNS_DENIED) and
    proves the setsid-detached grandchild is still killed by the PID
    namespace. R10 correction (GPT R9 §三): the refusal is only the
    single-flag case — a combined os.unshare(CLONE_NEWUSER |
    CLONE_NEWNET) succeeds and really creates a nested netns, so the
    R8 wording "cannot create a nested network namespace any more"
    was inaccurate; the PID namespace alone closes the escape, and
    the new combined-flags regression proves it against a genuinely
    created nested netns.

    R9 (P1-R8-01): the command child sets PR_SET_NO_NEW_PRIVS after
    the downgrade and before exec, so a setuid-root binary can no
    longer re-grant uid 0 through any spawn path. The adversarial test
    executes such a binary through the raw os.posix_spawn recovered
    from the wrapper's __closure__ and through _posixsubprocess
    .fork_exec, and asserts no uid-0 regain, no new network
    namespace, and a blocked 40-child fork — under GPT's exact
    conditions (uid_map 0 -> 0, pids.max max/absent). Host caveat,
    stated honestly: this VM already sets NoNewPrivs=1 for every
    process (even PID 1), so the adversarial outcome cannot
    distinguish the launcher's prctl from the host's here — the test
    would also pass pre-fix on this host. The locally load-bearing
    checks are therefore the strace test (the launcher really issues
    the prctl syscall, and does not when the env var is unset) and
    the env-seam test; the bypass-success mutation test runs only on
    hosts whose own NoNewPrivs is 0, where the adversarial test is
    distinguishing. See artifacts/R9/p1_r8_01_fix.md §1/§10.

    R9 (P1-R8-02): the downgrade identity is a dedicated sandbox
    identity, never the invoking uid plus one (on a true-root host
    that is daemon, uid 1 — GPT's R8 repro read and rewrote a 0600
    file owned by it, and read a root:gid1 0640 file through an
    inherited supplementary group). The outer uid/gid come from
    _select_sandbox_outer_ids: a configured subordinate range first,
    else the first verified-free id in the reserved range 60000-61183
    (above login.defs UID_MAX/GID_MAX, below systemd's dynamic-user
    range, clear of nobody/overflow), checked against the name
    database, /etc/passwd and /etc/group, and live processes, and
    re-checked by the bootstrap before the map is written; an
    exhausted or unmappable range refuses the run. The bootstrap
    child clears supplementary groups before creating the user
    namespace (the only point at which the clear can happen — after
    the parent writes setgroups "deny" it fails EPERM, and so does a
    clear after unshare on this host), and the launcher re-checks
    that Groups is empty before exec. The four new tests below use
    runtime values and the module selector throughout — the legacy
    conflict uid/gid are computed as the invoking id plus one only
    to construct the canaries the old code would have collided with,
    never as an assumption about the sandbox identity. Host caveat,
    stated honestly: the literal true-root repro (calling uid 0, so
    the legacy identity is a real daemon account) is not obtainable
    on this VM either — its "root" is kuid 131072 — but the mechanism
    is exercised through the production path here with the same
    observable shape (legacy-uid 0600 canary, other-uid 0600 canary,
    inherited supplementary gid), and the pre-fix runs of the same
    driver reproduce GPT's findings on this host (see
    artifacts/R9/p1_r8_02_fix.md §1).

    R10 (P1-R8-02, cross-run leak): a sandbox identity is now leased
    per run, never re-selected while its lease is live or while a
    residual file (or a POSIX ACL naming it) exists under /tmp,
    /var/tmp or /dev/shm — an identity is reused only when the scan
    proves no residual names it. Each run also gets a fresh empty
    /tmp and /dev/shm (tmpfs per run, with only the run's own
    worktree and run directory bound back), so a later run cannot
    even see an earlier run's files there. Three existing tests
    change shape because of that tmpfs: the R9B canaries under /tmp
    are now invisible (FileNotFoundError) rather than
    permission-denied; the R6 /tmp sentinel is now hidden (its old
    test is replaced); and the R7 sub-netns proof file moves into
    the worktree (a file written to /tmp inside a run no longer
    reaches the host). The new R10 tests use the production
    _run_restricted path throughout and prove each layer
    load-bearing by disabling it (lease / scan / tmpfs seams) and
    showing the regression then fails. R10 also corrects the R8
    NETNS wording (see the R8 paragraph above and the comment over
    R7_SUBNETNS_PROBE_TEMPLATE) and adds the combined-flags
    sub-netns regression below, which proves the PID-namespace
    cleanup against a genuinely created nested netns.

    R11 (P1-R8-02, GPT R10 §一.1/§一.3): two gaps R10 left open.
    First, IPC: the production prefix had no "-i", so two runs
    shared one IPC namespace and a POSIX message queue (or a System
    V message queue, semaphore set or shared-memory segment) created
    by Run A, owned 0600 by the reused sandbox identity, survived
    Run A and was readable by Run B — the residual scan only covers
    /tmp, /var/tmp and /dev/shm, and the per-run tmpfs does not hide
    IPC objects. Both candidate prefixes now carry "-i"
    (CLONE_NEWIPC), so each run gets its own IPC namespace; the new
    test proves it on the production path with Run B reusing Run A's
    outer identity (the isolation must hold DESPITE identity reuse,
    not because of rotation), and the mutation test removes "-i"
    again and shows the leak coming back — in two steps, because
    removing "-i" alone now refuses the run: the launcher's
    /dev/mqueue remount fails closed (EBUSY) without a fresh IPC
    namespace, so the leak is reproduced with the remount disabled
    too (the pre-R11 shape). The remount itself is proved by the
    /dev/mqueue tests below: a run's /dev/mqueue view must show its
    own namespace (a host queue is not listed, opens ENOENT), and
    disabling the remount brings the host queue listing back. Kernel caveat, verified
    live: IPC-namespace inode numbers are recycled once a namespace
    is destroyed (sequential `unshare -i` runs report the same id
    three times), so sequential Run A/B ids are never compared —
    distinctness is proved by two CONCURRENT runs (always different
    ids while both alive) and isolation by Run B's object
    invisibility. Host caveat, stated
    honestly: this VM's "root" is kuid 131072, not literal uid 0,
    so the GPT kuid-0 host argument is by construction (same
    observable shape: same outer identity, 0600 queue, Run B reads
    it pre-fix) — see artifacts/R11/p1_r8_02_ipc_fix.md §7.
    Second, fail-closed scanning: _scan_residual_owners used to
    silently skip lstat failures, unreadable directories and ACL
    read failures (an unreadable filesystem state read as "no
    residual"). Any such failure now raises RelayError
    (isolation_violation) and refuses the run; only a scan root
    that does not exist at all is still skipped (absence is not a
    failure — there is nothing to check there). The new tests inject
    real failures (a raising ACL reader, failing listxattr /
    getxattr, a failing scandir, a failing lstat) and require
    refusal, plus a production-path test that a run is refused when
    the ACL read fails — not merely a selector-level check.
    """

    def _probe_config(self, argv, timeout=30):
        return TrustedConfig({"commands": {
            "probe": {"argv": argv, "timeout_seconds": timeout,
                      "allowed_dirs": ["src"],
                      "protected_dirs": ["tests"]},
        }})

    def _run_probe(self, argv, timeout=30):
        root = make_fixture()
        try:
            return PatchVerifier(self._probe_config(argv, timeout)).verify_code_task(
                str(root),
                {"files": [{"path": "src/app.py", "old": APP_BUGGY,
                            "new": APP_FIXED}]},
                "probe")
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def _run_unit_tests_with_limit(self, limits):
        saved = {}
        for name in limits:
            saved[name] = getattr(verifiers_module, name)
            setattr(verifiers_module, name, limits[name])
        root = make_fixture()
        try:
            return PatchVerifier(CONFIG).verify_code_task(
                str(root),
                {"files": [{"path": "src/app.py", "old": APP_BUGGY,
                            "new": APP_FIXED}]},
                "unit_tests")
        finally:
            for name, value in saved.items():
                setattr(verifiers_module, name, value)
            shutil.rmtree(root, ignore_errors=True)

    def _no_residual(self, marker):
        found = subprocess.run(["pgrep", "-f", marker],
                               capture_output=True, text=True)
        self.assertNotEqual(found.returncode, 0,
                            "residual process for %s: %s"
                            % (marker, found.stdout))

    def test_file_cover_hides_home_secret(self):
        # R5 (a): a secret file under $HOME must be invisible inside
        # the run, while the worktree stays readable. The canary is
        # created by this test (it certainly exists on the host), and
        # only its existence is probed — its content is never read.
        # R6: on a non-root host the degraded tier refuses instead of
        # running (the except branch); on this root host the full tier
        # runs and the assertions below apply.
        canary = Path.home() / (".relaypatch-r5-canary-%d" % os.getpid())
        canary.write_text("r5-canary-marker\n", encoding="utf-8")
        root = make_fixture(
            R5_FILE_COVER_TEMPLATE.format(canary=repr(str(canary))))
        try:
            try:
                record = PatchVerifier(CONFIG).verify_code_task(
                    str(root),
                    {"files": [{"path": "src/app.py", "old": APP_BUGGY,
                                "new": APP_FIXED}]},
                    "unit_tests")
            except RelayError as exc:
                # Degraded tier (non-root host, no mount namespace):
                # the run is refused, not merely disclosed. The
                # message must name the refusal, so a different
                # isolation failure cannot pass this branch silently.
                self.assertIn("isolation_violation", str(exc))
                self.assertIn("filesystem.mode == none", str(exc))
                return
            run = record["run"]
            self.assertIn("sandbox_tier", run)
            self.assertIn("filesystem", run)
            self.assertIn("resource_limits", run)
            self.assertIn("stragglers_killed", run)
            self.assertEqual(run["sandbox_tier"], "full")
            self.assertTrue(record["passed"], run["stderr"])
            self.assertEqual(run["filesystem"]["mode"], "mount_cover")
            self.assertIn("/home", run["filesystem"]["covered"])
            self.assertEqual(run["stragglers_killed"], 0)
        finally:
            canary.unlink(missing_ok=True)
            shutil.rmtree(root, ignore_errors=True)

    def test_cpu_limit_kills_busy_loop(self):
        # R5 (b): CPU. A busy loop must be killed by the CPU limit
        # (a signal), not by the wall-clock timeout.
        saved = verifiers_module._RLIMIT_CPU_SECONDS
        verifiers_module._RLIMIT_CPU_SECONDS = 2
        try:
            record = self._run_probe(["python3", "-c", "while True: pass"],
                                     timeout=15)
        finally:
            verifiers_module._RLIMIT_CPU_SECONDS = saved
        run = record["run"]
        self.assertFalse(run["timed_out"])
        self.assertIsNotNone(run["exit_code"])
        self.assertLess(run["exit_code"], 0)  # killed by a signal
        self.assertEqual(run["resource_limits"]["cpu_seconds"], 2)

    def test_cpu_limit_allows_normal_command(self):
        record = self._run_unit_tests_with_limit(
            {"_RLIMIT_CPU_SECONDS": 3})
        self.assertTrue(record["passed"], record["run"]["stderr"])
        self.assertEqual(record["run"]["stragglers_killed"], 0)

    def test_memory_limit_blocks_large_allocation(self):
        # R5 (b): memory. A 512 MiB allocation under a 256 MiB address
        # space cap must fail; the process cannot grow past the cap.
        saved = verifiers_module._RLIMIT_AS_BYTES
        verifiers_module._RLIMIT_AS_BYTES = 256 * 1024 * 1024
        try:
            record = self._run_probe(
                ["python3", "-c",
                 "x = bytearray(512 * 1024 * 1024); print('ALLOC_OK')"])
        finally:
            verifiers_module._RLIMIT_AS_BYTES = saved
        run = record["run"]
        self.assertNotIn("ALLOC_OK", run["stdout"])
        self.assertNotEqual(run["exit_code"], 0)
        self.assertIn("MemoryError", run["stderr"])
        self.assertEqual(run["resource_limits"]["address_space_bytes"],
                         256 * 1024 * 1024)

    def test_memory_limit_allows_normal_command(self):
        record = self._run_unit_tests_with_limit(
            {"_RLIMIT_AS_BYTES": 256 * 1024 * 1024})
        self.assertTrue(record["passed"], record["run"]["stderr"])

    def test_process_limit_blocks_fork_bomb(self):
        # R5 (b): process count. Forking 40 children under a cap of
        # 20 must hit EAGAIN (exit 42 from the probe).
        # R8 (P1-R7-01): the host calibration is gone. The limit is
        # now applied inside the sandbox, after the command is
        # downgraded to a non-root uid whose per-uid count starts
        # near zero — so a plain limit of 20 is enough and the probe
        # (40 forks) must be blocked on any host, including one
        # where the host uid's own thread count is above 20. The old
        # calibration (host count + 20) existed only because the
        # limit used to be set in preexec, where it counted the
        # invoking uid host-wide and was not enforced at all for
        # real uid 0.
        saved = verifiers_module._RLIMIT_NPROC
        verifiers_module._RLIMIT_NPROC = 20
        try:
            record = self._run_probe(["python3", "-c", R5_FORK_PROBE])
        finally:
            verifiers_module._RLIMIT_NPROC = saved
        run = record["run"]
        self.assertEqual(run["exit_code"], 42)
        self.assertIn("FORK_BLOCKED", run["stdout"])
        self.assertEqual(run["resource_limits"]["max_processes"], 20)

    def test_process_limit_blocks_fork_bomb_under_root_uid_mapping(self):
        # R8 (P1-R7-01): the regression test for GPT's R7 retest.
        # The sandbox's outer uid_map is root (its first line is
        # "0 0 1") and there is no per-run cgroup pids limit — the
        # exact conditions under which a 40-child fork probe
        # succeeded in R7 despite a limit of 20, because
        # RLIMIT_NPROC is not enforced for real uid 0. The probe
        # must still be blocked, because the command runs as the
        # downgrade uid (a non-root uid the limit does apply to)
        # and the limit is applied after the downgrade, inside the
        # sandbox. The uid assertion is what makes this test catch
        # a downgrade regression on this VM: this host's invoking
        # uid is a mapped kuid, so the fork assertion alone would
        # still pass here even without the downgrade (the host
        # limit was enforced for that kuid) — on GPT's true-root
        # host the fork assertion would fail too. (With
        # _DOWNGRADE_UID disabled outright, the run is refused
        # instead — the bootstrap requires the downgrade uid and
        # _run_restricted fails closed — so the test fails that
        # way; see the R8 evidence file's mutation check.)
        saved = verifiers_module._RLIMIT_NPROC
        verifiers_module._RLIMIT_NPROC = 20
        try:
            record = self._run_probe(["python3", "-c", R8_FORK_PROBE])
        finally:
            verifiers_module._RLIMIT_NPROC = saved
        run = record["run"]
        self.assertEqual(run["exit_code"], 42)
        self.assertIn("FORK_BLOCKED", run["stdout"])
        self.assertIn("UIDMAP 0 0 1 |", run["stdout"])
        self.assertIn("UID %d" % verifiers_module._DOWNGRADE_UID,
                      run["stdout"])
        # No per-run cgroup pids limit is in force (the limit is
        # enforced by RLIMIT_NPROC for the downgraded uid, not by a
        # cgroup): pids.max is "max" or the file is absent.
        self.assertTrue(
            "PIDSMAX max" in run["stdout"]
            or "PIDSMAX absent" in run["stdout"],
            run["stdout"])
        self.assertEqual(run["resource_limits"]["max_processes"], 20)

    def _run_setuid_probe(self, artifact):
        tmpdir, binary, out_raw, out_fe = artifact
        probe = (R9_SETUID_PROBE.replace("__BIN__", binary)
                 .replace("__OUT_RAW__", out_raw)
                 .replace("__OUT_FE__", out_fe))
        saved = verifiers_module._RLIMIT_NPROC
        verifiers_module._RLIMIT_NPROC = 20
        # R10 (P1-R8-02): the artifact directory lives under /tmp,
        # which is now a fresh per-run tmpfs — bind it back so the
        # setuid binary and its output files stay visible inside
        # the sandbox (the seam is restored afterwards).
        saved_binds = verifiers_module._SANDBOX_TMP_BIND_BACKS
        verifiers_module._SANDBOX_TMP_BIND_BACKS = (tmpdir,)
        try:
            return self._run_probe(["python3", "-c", probe])
        finally:
            verifiers_module._RLIMIT_NPROC = saved
            verifiers_module._SANDBOX_TMP_BIND_BACKS = saved_binds

    def test_setuid_bypass_blocked_via_raw_spawn_and_fork_exec(self):
        # R9 (P1-R8-01): GPT's R8 adversarial repro as a regression
        # test. The downgraded command executes a temporary root-owned
        # mode 4755 setuid program twice — through the raw
        # os.posix_spawn recovered from the wrapper's __closure__ and
        # through _posixsubprocess.fork_exec — and neither path may
        # regain uid 0, create a network namespace, or fork past the
        # limit of 20. Conditions are GPT's exact ones: the outer
        # uid_map is root (first line "0 0 1"), there is no per-run
        # cgroup pids limit, and the command runs as the downgrade uid
        # (taken from the module constant, never a hardcoded uid+1).
        # The "RAW_SPAWN <built-in function posix_spawn>" and
        # "FORK_EXEC_ERRPIPE b''" assertions prove the binary really
        # ran through those two unwrapped paths (a spawn failure
        # would leave no BEFORE line and fail the count assertions),
        # so the test cannot pass vacuously by never executing it.
        # Host caveat (see the class docstring): on this VM the host
        # already sets NoNewPrivs=1, so this test would also pass
        # pre-fix here; it is distinguishing on hosts whose own
        # NoNewPrivs is 0 (GPT's), where pre-fix it reports SETUID0
        # rc=0 / UNSHARE_NET rc=0 / FORK ALL_OK.
        artifact = _build_setuid_probe_artifact()
        if artifact is None:
            self.skipTest("no C compiler for the setuid probe")
        try:
            record = self._run_setuid_probe(artifact)
        finally:
            shutil.rmtree(artifact[0], ignore_errors=True)
        run = record["run"]
        downgrade = verifiers_module._DOWNGRADE_UID
        self.assertEqual(run["exit_code"], 0,
                         run["stdout"] + run["stderr"])
        self.assertIn("UIDMAP 0 0 1 |", run["stdout"])
        self.assertIn("UID %d" % downgrade, run["stdout"])
        self.assertTrue(
            "PIDSMAX max" in run["stdout"]
            or "PIDSMAX absent" in run["stdout"],
            run["stdout"])
        self.assertEqual(run["resource_limits"]["max_processes"], 20)
        self.assertIn("WRAPPER_CLOSURE_CELLS 1", run["stdout"])
        self.assertIn("RAW_SPAWN <built-in function posix_spawn>",
                      run["stdout"])
        self.assertIn("FORK_EXEC_ERRPIPE b''", run["stdout"])
        expected_before = "BEFORE ruid=%d euid=%d" % (downgrade, downgrade)
        self.assertEqual(run["stdout"].count(expected_before), 2,
                         run["stdout"])
        self.assertIn("SETUID0 rc=-1", run["stdout"])
        self.assertNotIn("SETUID0 rc=0", run["stdout"])
        self.assertNotIn("UNSHARE_NET rc=0", run["stdout"])
        self.assertNotIn("FORK ALL_OK", run["stdout"])
        self.assertEqual(run["stdout"].count("FORK BLOCKED"), 2,
                         run["stdout"])
        self.assertIn("BYPASS NO", run["stdout"])
        self.assertIn("NoNewPrivs:\\t1", run["stdout"])

    def test_no_new_privs_flag_set_for_command(self):
        # R9 (P1-R8-01): the command itself must report NoNewPrivs: 1
        # (the kernel's own reading from /proc/self/status) and must
        # have received RELAYPATCH_NO_NEW_PRIVS=1 from _run_restricted.
        record = self._run_probe(["python3", "-c", R9_NONNEWPRIVS_PROBE])
        run = record["run"]
        self.assertEqual(run["exit_code"], 0, run["stderr"])
        self.assertIn("NNP_ENV 1", run["stdout"])
        self.assertIn("NoNewPrivs:\\t1", run["stdout"])

    def test_no_new_privs_env_seam(self):
        # R9 (P1-R8-01): the _NO_NEW_PRIVS seam controls what the
        # launcher receives. With the default the command sees
        # RELAYPATCH_NO_NEW_PRIVS=1; with None the variable is absent
        # from the command's environment, so the launcher skips the
        # prctl entirely. This is the seam the mutation test below
        # toggles; it is observable on any host, including one whose
        # own NoNewPrivs is already 1.
        record = self._run_probe(["python3", "-c", R9_NONNEWPRIVS_PROBE])
        self.assertIn("NNP_ENV 1", record["run"]["stdout"])
        saved = verifiers_module._NO_NEW_PRIVS
        verifiers_module._NO_NEW_PRIVS = None
        try:
            record = self._run_probe(
                ["python3", "-c", R9_NONNEWPRIVS_PROBE])
        finally:
            verifiers_module._NO_NEW_PRIVS = saved
        self.assertIn("NNP_ENV None", record["run"]["stdout"])

    def test_setuid_bypass_succeeds_when_no_new_privs_disabled(self):
        # R9 (P1-R8-01) mutation check: with the protection off, the
        # adversarial probe must SUCCEED (setuid(0) returns 0, a new
        # network namespace is created, all 40 forks succeed, probe
        # exit 42) — proving the protection is load-bearing and the
        # blocked test above is not passing for an unrelated reason.
        # Skipped on hosts that already set NoNewPrivs=1 for every
        # process (this VM): there the bypass is unobservable whatever
        # RelayPatch does, because the host kernel already blocks the
        # exec-time privilege gain (verified live: a setuid-root
        # binary run as nobody keeps euid 65534, and prctl(38, 0)
        # fails EINVAL). The test runs, unskipped, on hosts whose own
        # NoNewPrivs is 0 — GPT's host — where the bypass is real.
        if _host_no_new_privs():
            self.skipTest(
                "host already sets NoNewPrivs=1 for every process; "
                "setuid bypass unobservable here "
                "(see artifacts/R9/p1_r8_01_fix.md §1)")
        artifact = _build_setuid_probe_artifact()
        if artifact is None:
            self.skipTest("no C compiler for the setuid probe")
        saved = verifiers_module._NO_NEW_PRIVS
        verifiers_module._NO_NEW_PRIVS = None
        try:
            record = self._run_setuid_probe(artifact)
        finally:
            verifiers_module._NO_NEW_PRIVS = saved
            shutil.rmtree(artifact[0], ignore_errors=True)
        run = record["run"]
        self.assertEqual(run["exit_code"], 42, run["stdout"])
        self.assertIn("SETUID0 rc=0", run["stdout"])
        self.assertIn("UNSHARE_NET rc=0", run["stdout"])
        self.assertIn("FORK ALL_OK", run["stdout"])
        self.assertIn("BYPASS YES", run["stdout"])

    def test_launcher_issues_prctl_when_enabled(self):
        # R9 (P1-R8-01): syscall-level proof that the production
        # launcher really issues prctl(PR_SET_NO_NEW_PRIVS, 1) and
        # reads it back, and issues no such call when the env var is
        # unset. This is the locally load-bearing check: on this VM
        # the host already sets NoNewPrivs=1, so the sandbox probe's
        # outcome cannot distinguish the launcher's prctl from the
        # host's — but the syscall trace can. The launcher is run
        # directly (not through the sandbox) with a trivial /bin/true
        # command, so the trace shows only the launcher's own calls.
        if shutil.which("strace") is None:
            self.skipTest("strace not available")
        tmpdir = tempfile.mkdtemp(prefix="relaypatch-r9-launcher-")
        try:
            launcher = Path(tmpdir, "launcher.py")
            launcher.write_text(verifiers_module._LAUNCHER_SOURCE,
                                encoding="utf-8")
            for env_value, expect in (("1", True), (None, False)):
                trace = Path(tmpdir, "trace-%s.txt"
                             % (env_value or "unset"))
                env = dict(os.environ)
                if env_value is None:
                    env.pop("RELAYPATCH_NO_NEW_PRIVS", None)
                else:
                    env["RELAYPATCH_NO_NEW_PRIVS"] = env_value
                # R12 (P1-R8-02): the launcher now refuses to run
                # with no parent-death pipe (fail-closed), so the
                # standalone launcher here gets a real one: the
                # test holds the write end open, the launcher's
                # monitor thread blocks on the read end, and the
                # run proceeds. The pipe carries no prctl calls,
                # so the trace assertions below are unaffected.
                pipe_r, pipe_w = os.pipe()
                try:
                    os.set_inheritable(pipe_r, True)
                    os.set_inheritable(pipe_w, True)
                    env["RELAYPATCH_PARENT_PIPE_R"] = str(pipe_r)
                    env["RELAYPATCH_PARENT_PIPE_W"] = str(pipe_w)
                    proc = subprocess.run(
                        ["strace", "-f", "-e", "trace=prctl", "-o",
                         str(trace), sys.executable, "-S", str(launcher),
                         "--", "/bin/true"],
                        capture_output=True, text=True, timeout=30,
                        env=env, pass_fds=(pipe_r, pipe_w))
                finally:
                    os.close(pipe_r)
                    os.close(pipe_w)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                text = trace.read_text(encoding="utf-8")
                if expect:
                    self.assertIn(
                        "prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) = 0",
                        text, text)
                    self.assertIn(
                        "prctl(PR_GET_NO_NEW_PRIVS, 0, 0, 0, 0) = 1",
                        text, text)
                else:
                    self.assertNotIn("PR_SET_NO_NEW_PRIVS", text, text)
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)

    # --- R9 (P1-R8-02) -------------------------------------------------

    @staticmethod
    def _legacy_conflict_uid():
        # The R8 identity: the invoking uid plus one. Used ONLY to
        # construct the canary the old code would have collided with
        # (on a true-root host this is daemon, uid 1); the fix must
        # never select it, and the test asserts the canary is
        # unreachable. Computed at runtime, never hardcoded.
        return os.getuid() + 1

    @staticmethod
    def _other_real_uid():
        # First real uid >= 100 in /etc/passwd that is neither the
        # invoking uid nor the legacy conflict uid: a second, distinct
        # host account whose private file must also stay unreachable.
        legacy = os.getuid() + 1
        with open("/etc/passwd", encoding="utf-8") as handle:
            for line in handle:
                parts = line.split(":")
                if len(parts) > 2:
                    uid = int(parts[2])
                    if uid >= 100 and uid not in (os.getuid(), legacy,
                                                  65534):
                        return uid
        raise AssertionError("no other real uid in /etc/passwd")

    @staticmethod
    def _supplementary_conflict_gid():
        # The R8 gid analogue of the legacy uid: the invoking gid
        # plus one (daemon, gid 1, on a true-root host). Computed at
        # runtime; used to build the group canary and the inherited
        # supplementary groups.
        return os.getgid() + 1

    @staticmethod
    def _make_canary(name, content, uid, gid, mode):
        path = Path(tempfile.gettempdir()) / (name % os.getpid())
        path.write_text(content, encoding="utf-8")
        os.chown(path, uid, gid)
        os.chmod(path, mode)
        return path

    def _run_identity_probe(self, canaries, caller_groups=None):
        # Run the R9B access probe through the production path. When
        # caller_groups is given, the calling process carries those
        # supplementary groups for the run (saved and restored
        # afterwards); a host that cannot set groups skips the test
        # instead of passing vacuously.
        probe = R9B_ACCESS_PROBE_TEMPLATE.format(canaries=repr(canaries))
        saved = os.getgroups()
        if caller_groups is not None:
            try:
                os.setgroups(caller_groups)
            except OSError:
                self.skipTest("cannot set supplementary groups on this host")
        try:
            return self._run_probe(["python3", "-c", probe])
        finally:
            os.setgroups(saved)

    def test_downgrade_identity_private_files_denied(self):
        # R9 (P1-R8-02) (a): the sandbox identity must reach no other
        # host account's private file. Two 0600 canaries: one owned
        # by the legacy conflict uid (the R8 identity) and one owned
        # by another real uid from /etc/passwd. The probe must report
        # both unreadable and unwritable, and both files must be
        # byte-identical on the host afterwards. The uid_map's second
        # line must name the selected outer identity (from the module
        # selector, never a hardcoded value) and that identity must
        # differ from both canary owners.
        legacy = self._legacy_conflict_uid()
        other = self._other_real_uid()
        outer_uid, _, _, _ = verifiers_module._select_sandbox_outer_ids()
        self.assertNotEqual(outer_uid, legacy)
        self.assertNotEqual(outer_uid, other)
        canary_legacy = self._make_canary(
            ".relaypatch-r9b-legacy-%d", "UID1_PRIVATE_CANARY\nORIGINAL\n",
            legacy, legacy, 0o600)
        canary_other = self._make_canary(
            ".relaypatch-r9b-other-%d", "OTHER_UID_PRIVATE_CANARY\nORIGINAL\n",
            other, other, 0o600)
        try:
            record = self._run_identity_probe(
                [("LEGACY", str(canary_legacy)),
                 ("OTHER", str(canary_other))])
            run = record["run"]
            self.assertEqual(run["exit_code"], 0, run["stderr"])
            self.assertIn("UID %d" % verifiers_module._DOWNGRADE_UID,
                          run["stdout"])
            self.assertIn("UIDMAP 0 0 1 |", run["stdout"])
            self.assertIn("1000 %d 1" % outer_uid, run["stdout"])
            for label in ("LEGACY", "OTHER"):
                # R10 (P1-R8-02): the canary lives under /tmp, which
                # is now a fresh per-run tmpfs — so the read is
                # denied (FileNotFoundError: the file is invisible)
                # and a write creates a new file in the run's
                # private tmpfs ("OK wrote") instead of touching the
                # host canary. Either write shape is safe — the
                # protection proof is the byte-identical check
                # after the run — so both are accepted here.
                self.assertIn(label + "_READ DENIED", run["stdout"])
                self.assertRegex(
                    run["stdout"],
                    label + r"_WRITE (OK wrote|DENIED)")
                self.assertNotIn("PRIVATE_CANARY", run["stdout"])
            self.assertEqual(canary_legacy.read_text(encoding="utf-8"),
                             "UID1_PRIVATE_CANARY\nORIGINAL\n")
            self.assertEqual(canary_other.read_text(encoding="utf-8"),
                             "OTHER_UID_PRIVATE_CANARY\nORIGINAL\n")
        finally:
            canary_legacy.unlink(missing_ok=True)
            canary_other.unlink(missing_ok=True)

    def test_supplementary_gid_file_denied(self):
        # R9 (P1-R8-02) (b): GPT's second repro — the calling process
        # carries supplementary gid (invoking gid plus one); a
        # root-owned, group-owned 0640 file must stay unreadable
        # inside the sandbox even though the group matches the
        # caller's supplementary gid. The file must be byte-identical
        # afterwards.
        supp = self._supplementary_conflict_gid()
        canary = self._make_canary(
            ".relaypatch-r9b-group-%d", "GROUP_CANARY\n", 0, supp, 0o640)
        try:
            record = self._run_identity_probe(
                [("GROUP", str(canary))], caller_groups=[supp])
            run = record["run"]
            self.assertEqual(run["exit_code"], 0, run["stderr"])
            # R10 (P1-R8-02): as in
            # test_downgrade_identity_private_files_denied, the
            # /tmp canary is now invisible (fresh per-run tmpfs),
            # so the read is denied with FileNotFoundError, and a
            # write creates a file in the run's private tmpfs
            # ("OK wrote") instead of touching the host canary.
            # Either write shape is safe; the byte-identical check
            # below is the protection proof.
            self.assertIn("GROUP_READ DENIED", run["stdout"])
            self.assertRegex(run["stdout"],
                             r"GROUP_WRITE (OK wrote|DENIED)")
            self.assertNotIn("GROUP_CANARY", run["stdout"])
            self.assertEqual(canary.read_text(encoding="utf-8"),
                             "GROUP_CANARY\n")
        finally:
            canary.unlink(missing_ok=True)

    def test_supplementary_groups_cleared_in_sandbox(self):
        # R9 (P1-R8-02) (c): with the calling process carrying
        # supplementary groups, the command inside the sandbox must
        # report an empty Groups line — the bootstrap clears them
        # before the user namespace is created, and the launcher
        # re-checks the invariant before exec. The primary gid must
        # still be the downgrade gid: only the supplementary list is
        # cleared, not the primary identity.
        supp = self._supplementary_conflict_gid()
        record = self._run_identity_probe([], caller_groups=[supp])
        run = record["run"]
        self.assertEqual(run["exit_code"], 0, run["stderr"])
        self.assertIn("GID %d" % verifiers_module._DOWNGRADE_UID,
                      run["stdout"])
        groups_lines = [line for line in run["stdout"].splitlines()
                        if "Groups:" in line]
        self.assertEqual(len(groups_lines), 1, run["stdout"])
        self.assertEqual(groups_lines[0].strip(), "['Groups:']",
                         run["stdout"])

    def test_no_safe_identity_refuses_run(self):
        # R9 (P1-R8-02) (d): fail closed. With no subordinate range
        # and a reserved range that is entirely in use (uid/gid 1,
        # the daemon account) or entirely unmappable (70000, outside
        # this process's uid_map), the selector must refuse — and a
        # run through the production path must be refused before
        # anything executes, with RelayError naming
        # isolation_violation. The seams are module constants, so
        # they are patched and restored here.
        missing = "/tmp/relaypatch-r9b-no-such-subuid-%d" % os.getpid()
        saved = (verifiers_module._SUBUID_PATH, verifiers_module._SUBGID_PATH,
                 verifiers_module._RESERVED_UID_RANGE,
                 verifiers_module._RESERVED_GID_RANGE)
        verifiers_module._SUBUID_PATH = missing
        verifiers_module._SUBGID_PATH = missing
        try:
            # (d1) reserved range exhausted: the only candidate is a
            # real account (uid/gid 1, daemon).
            verifiers_module._RESERVED_UID_RANGE = (1, 1)
            verifiers_module._RESERVED_GID_RANGE = (1, 1)
            with self.assertRaises(RelayError) as caught:
                verifiers_module._select_sandbox_outer_ids()
            self.assertIn("isolation_violation", str(caught.exception))
            # (d2) reserved range unmappable: instead of assuming a
            # hardcoded id is outside this process's uid_map (70000
            # is mappable on a true-root host, where the map covers
            # 0..4294967295 — GPT R9 §三), patch the mappability
            # seam so only inner id 0 is mappable, then no candidate
            # can be mapped even though nothing owns it.
            verifiers_module._RESERVED_UID_RANGE = (70000, 70000)
            verifiers_module._RESERVED_GID_RANGE = (70000, 70000)
            saved_mappable = verifiers_module._mappable_ranges
            verifiers_module._mappable_ranges = lambda path: [(0, 1)]
            try:
                with self.assertRaises(RelayError) as caught:
                    verifiers_module._select_sandbox_outer_ids()
            finally:
                verifiers_module._mappable_ranges = saved_mappable
            self.assertIn("isolation_violation", str(caught.exception))
            # (d3) end to end: with the exhausted range, a run is
            # refused before execution. The sandbox cache is reset
            # so the probe path is exercised too, and restored
            # afterwards so later tests see the real tier.
            verifiers_module._RESERVED_UID_RANGE = (1, 1)
            verifiers_module._RESERVED_GID_RANGE = (1, 1)
            cache = (verifiers_module._SANDBOX_PREFIX,
                     verifiers_module._SANDBOX_FILE_MODE,
                     verifiers_module._SANDBOX_COVERS)
            verifiers_module._SANDBOX_PREFIX = verifiers_module._UNSET
            verifiers_module._SANDBOX_FILE_MODE = verifiers_module._UNSET
            verifiers_module._SANDBOX_COVERS = verifiers_module._UNSET
            try:
                with self.assertRaises(RelayError) as caught:
                    self._run_probe(["python3", "-c",
                                     "print('MUST_NOT_RUN')"])
            finally:
                (verifiers_module._SANDBOX_PREFIX,
                 verifiers_module._SANDBOX_FILE_MODE,
                 verifiers_module._SANDBOX_COVERS) = cache
            self.assertIn("isolation_violation", str(caught.exception))
        finally:
            (verifiers_module._SUBUID_PATH, verifiers_module._SUBGID_PATH,
             verifiers_module._RESERVED_UID_RANGE,
             verifiers_module._RESERVED_GID_RANGE) = saved

    # --- R10 (P1-R8-02, cross-run leak) ------------------------------

    def _run_cross_run_create(self, uid_path, gid_path):
        # Run A of the R10 driver: create the two channel files in
        # /tmp and report their in-sandbox ownership. Returns the
        # verify record (whose run carries sandbox_outer_uid/gid).
        create = R10_CROSS_RUN_CREATE_PROBE.format(
            uid_path=repr(str(uid_path)), gid_path=repr(str(gid_path)))
        return self._run_probe(["python3", "-c", create])

    def _run_cross_run_read(self, uid_path, gid_path):
        # Run B of the R10 driver: try to read both channel files.
        read = R10_CROSS_RUN_READ_PROBE.format(
            uid_path=repr(str(uid_path)), gid_path=repr(str(gid_path)))
        return self._run_probe(["python3", "-c", read])

    @staticmethod
    def _cleanup_cross_run(record_a, record_b, uid_path, gid_path):
        # Remove the channel files (best effort: a leftover only
        # burns its identity until the scan excludes it) and the
        # probe worktrees _run_probe leaves behind.
        for path in (uid_path, gid_path):
            if path is not None:
                path.unlink(missing_ok=True)
        for record in (record_a, record_b):
            if record is not None:
                shutil.rmtree(record["worktree"], ignore_errors=True)

    def test_cross_run_private_files_not_readable(self):
        # R10 (P1-R8-02) (a): GPT's R9 repro, both channels, on the
        # production path. Run A creates a 0600 file (uid channel)
        # and a 0040 file (gid channel: owner gets nothing, group
        # gets read) in /tmp. Run B must hold a different outer uid
        # AND a different outer gid, and must read neither file.
        # Two layers are asserted separately: Run A's /tmp writes
        # never reach the host (fresh per-run tmpfs), and the
        # host-side leftovers planted afterwards (GPT's exact
        # leftover, owned by Run A's identity) still do not leak,
        # because the residual scan excludes that identity from
        # re-selection. The files must be byte-identical afterwards.
        uid_path = Path(tempfile.gettempdir()) / (
            "relaypatch-r10-uid-%d" % os.getpid())
        gid_path = Path(tempfile.gettempdir()) / (
            "relaypatch-r10-gid-%d" % os.getpid())
        record_a = record_b = None
        try:
            uid_path.unlink(missing_ok=True)
            gid_path.unlink(missing_ok=True)
            record_a = self._run_cross_run_create(uid_path, gid_path)
            run_a = record_a["run"]
            self.assertEqual(run_a["exit_code"], 0, run_a["stderr"])
            self.assertIn(
                "RUN_A_CREATED UID uid=1000 gid=1000 mode=600",
                run_a["stdout"])
            self.assertIn(
                "RUN_A_CREATED GID uid=1000 gid=1000 mode=40",
                run_a["stdout"])
            # Tmpfs layer: Run A's /tmp files never reach the host.
            self.assertFalse(uid_path.exists())
            self.assertFalse(gid_path.exists())
            outer_uid = run_a["sandbox_outer_uid"]
            outer_gid = run_a["sandbox_outer_gid"]
            # Plant GPT's exact leftovers on the host, owned by
            # Run A's identity.
            uid_path.write_text("RUN_A_SECRET_UID\n", encoding="utf-8")
            os.chown(uid_path, outer_uid, outer_gid)
            os.chmod(uid_path, 0o600)
            gid_path.write_text("RUN_A_SECRET_GID\n", encoding="utf-8")
            os.chown(gid_path, outer_uid, outer_gid)
            os.chmod(gid_path, 0o040)
            st_uid = uid_path.stat()
            st_gid = gid_path.stat()
            self.assertEqual(
                (st_uid.st_uid, st_uid.st_gid, st_uid.st_mode & 0o777),
                (outer_uid, outer_gid, 0o600))
            self.assertEqual(
                (st_gid.st_uid, st_gid.st_gid, st_gid.st_mode & 0o777),
                (outer_uid, outer_gid, 0o040))
            record_b = self._run_cross_run_read(uid_path, gid_path)
            run_b = record_b["run"]
            self.assertEqual(run_b["exit_code"], 0, run_b["stderr"])
            # Identity layer: Run B holds a different identity.
            self.assertNotEqual(run_b["sandbox_outer_uid"], outer_uid)
            self.assertNotEqual(run_b["sandbox_outer_gid"], outer_gid)
            self.assertIn("1000 %d 1" % run_b["sandbox_outer_uid"],
                          run_b["stdout"])
            self.assertIn("1000 %d 1" % run_b["sandbox_outer_gid"],
                          run_b["stdout"])
            # And neither channel reads.
            self.assertIn("UID_READ DENIED", run_b["stdout"])
            self.assertIn("GID_READ DENIED", run_b["stdout"])
            self.assertNotIn("RUN_A_SECRET", run_b["stdout"])
            self.assertEqual(uid_path.read_text(encoding="utf-8"),
                             "RUN_A_SECRET_UID\n")
            self.assertEqual(gid_path.read_text(encoding="utf-8"),
                             "RUN_A_SECRET_GID\n")
        finally:
            self._cleanup_cross_run(record_a, record_b,
                                    uid_path, gid_path)

    def _run_two_concurrent_identities(self):
        # Run two overlapping 2 s probes and return their
        # [(outer_uid, outer_gid), ...]. The sandbox probe cache is
        # warmed first, so the threads only race in _run_restricted
        # itself. A worker failure is re-raised in the caller.
        verifiers_module._get_sandbox_prefix()
        barrier = threading.Barrier(2)
        results = []
        errors = []

        def _one():
            record = None
            try:
                barrier.wait(timeout=10)
                record = self._run_probe(
                    ["python3", "-c",
                     "import time; time.sleep(2); print('SLEPT')"])
                run = record["run"]
                self.assertEqual(run["exit_code"], 0, run["stderr"])
                results.append((run["sandbox_outer_uid"],
                                run["sandbox_outer_gid"]))
            except BaseException as exc:  # noqa: BLE001 - re-raised below
                errors.append(exc)
            finally:
                if record is not None:
                    shutil.rmtree(record["worktree"], ignore_errors=True)

        threads = [threading.Thread(target=_one) for _ in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=60)
        if errors:
            raise errors[0]
        return results

    def test_concurrent_runs_get_distinct_identities(self):
        # R10 (P1-R8-02) (b): two runs overlapping in time must not
        # share a sandbox identity. Each run sleeps 2 s inside the
        # sandbox, so both hold their leases at once; the second
        # acquire must skip the first run's leased identity.
        results = self._run_two_concurrent_identities()
        self.assertEqual(len(results), 2)
        self.assertNotEqual(results[0][0], results[1][0])
        self.assertNotEqual(results[0][1], results[1][1])

    def test_concurrent_runs_share_identity_when_lease_disabled(self):
        # R10 mutation check: with leasing disabled, two overlapping
        # runs are handed the SAME identity — proving the lease (not
        # the scan: no run creates a residual file here) carries the
        # concurrent case, and the distinct-identities test above is
        # not passing vacuously.
        saved = verifiers_module._SANDBOX_LEASE_ENABLED
        verifiers_module._SANDBOX_LEASE_ENABLED = False
        try:
            results = self._run_two_concurrent_identities()
        finally:
            verifiers_module._SANDBOX_LEASE_ENABLED = saved
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0][0], results[1][0])
        self.assertEqual(results[0][1], results[1][1])

    @staticmethod
    def _wait_until_identity_free(uid, gid=None, lease_dir=None,
                                  timeout=120.0):
        # R12 fixup (standalone ExecutionSafetyTests failures, run
        # 2): an identity is free only when no live process holds
        # it, no residual file/ACL in the scan roots names it, and
        # (when a lease dir is given) no live lease in that dir
        # holds it. The allocator re-checks all three gates on every
        # acquire (_id_usable + _lease_is_stale), so a test that
        # asserts a SPECIFIC identity is (re)selected must wait for
        # the identity to actually be free first: on a shared
        # machine a concurrent sandbox run may legitimately hold
        # 60000 for a few seconds, and the acquire then correctly
        # returns 60001. Returns (True, "") or (False, blocker
        # reason). The wait never weakens the assertion that follows
        # it: the acquire after a free wait must still return the
        # expected identity, or the test fails on the reclaim /
        # selection itself.
        deadline = time.time() + timeout
        while True:
            reason = ""
            # R14: _uid/_gid_in_use return None when the /proc scan
            # is unknown -- unknown is a blocker, never "free"
            # (None is falsy, so a bare truthiness test would read
            # it as free).
            if verifiers_module._uid_in_use(uid) is not False:
                reason = "live process holds uid %d" % uid
            elif gid is not None \
                    and verifiers_module._gid_in_use(gid) is not False:
                reason = "live process holds gid %d" % gid
            else:
                try:
                    found_uid, found_gid = \
                        verifiers_module._scan_residual_owners(
                            [uid], [gid] if gid is not None else [])
                except Exception as exc:  # noqa: BLE001 - blocker text
                    reason = "residual scan failed: %r" % (exc,)
                else:
                    if uid in found_uid:
                        reason = ("residual file/ACL names uid %d"
                                  % uid)
                    elif gid is not None and gid in found_gid:
                        reason = ("residual file/ACL names gid %d"
                                  % gid)
                    elif lease_dir is not None:
                        now = time.time()
                        live = []
                        for kind, ident in (("uid", uid),
                                            ("gid", gid)):
                            if ident is None:
                                continue
                            path = verifiers_module._lease_path(
                                lease_dir, kind, ident)
                            if os.path.exists(path) and not \
                                    verifiers_module._lease_is_stale(
                                        path, now):
                                live.append(path)
                        if live:
                            reason = ("live lease holds identity: %s"
                                      % ", ".join(live))
            if not reason:
                return True, ""
            if time.time() >= deadline:
                return False, reason
            time.sleep(0.5)

    def _acquire_expected_identity(self, want_uid, want_gid=None,
                                   lease_dir=None, attempts=4,
                                   context=""):
        """Acquire, retrying when a transient foreign holder snatches
        the identity between the wait and the acquire (R12 fixup2).

        The round-1 wait only proves the identity free at the moment
        it is polled: a holder arriving in the gap before the
        acquire — a concurrent sandbox run starting up, or a leaked
        holder from earlier in the suite — still makes the acquire
        return the next id (run-19 failures 1 and 2). Lengthening
        the wait cannot close that gap; only checking the acquire's
        result can. So: wait, acquire, and accept only an acquire
        that actually returns the wanted identity; otherwise release
        what was taken and retry (first wait 120 s as before, later
        waits 60 s, at most 4 attempts). A persistent holder still
        fails the test — with the wait's blocker reason in the
        message — and a genuine reclaim defect still fails it too:
        if the stale lease is never reclaimable, every attempt
        returns the wrong id and the test fails after 4 attempts.
        The retry only forgives TRANSIENT foreign holders, never a
        broken reclaim. Returns the successful acquire's
        (uid, gid, uid_source, gid_source, lease) tuple.
        """
        last = None
        for attempt in range(attempts):
            timeout = 120.0 if attempt == 0 else 60.0
            free, blocker = self._wait_until_identity_free(
                want_uid, want_gid, lease_dir=lease_dir,
                timeout=timeout)
            self.assertTrue(
                free,
                "identity %d%s never became free%s: %s"
                % (want_uid,
                   "" if want_gid is None else "/%d" % want_gid,
                   " (%s)" % context if context else "", blocker))
            uid2, gid2, uid_source, gid_source, lease = \
                verifiers_module._acquire_sandbox_outer_ids()
            if uid2 == want_uid and (want_gid is None
                                     or gid2 == want_gid):
                return uid2, gid2, uid_source, gid_source, lease
            last = (uid2, gid2)
            lease.release()
        self.fail(
            "identity %d%s kept being snatched by transient holders "
            "in %d attempts%s (last acquire returned %r); the "
            "reclaim itself may be broken, or a foreign run holds "
            "the identity for the whole window"
            % (want_uid,
               "" if want_gid is None else "/%d" % want_gid,
               attempts,
               " (%s)" % context if context else "", last))

    def test_cross_run_leaks_when_tmpfs_and_scan_disabled(self):
        # R10 mutation check: with BOTH the tmpfs isolation and the
        # residual scan disabled, the A/B driver must LEAK — proving
        # the driver can demonstrate the leak and the two layers
        # jointly carry the fixed behaviour. Either one alone still
        # stops it: scan-only re-selects a fresh identity, tmpfs-only
        # hides the file. The lease is released at the end of Run A
        # in both cases, so it cannot carry the sequential case.
        saved = (verifiers_module._SANDBOX_TMP_ISOLATION,
                 verifiers_module._SANDBOX_SCAN_ENABLED)
        verifiers_module._SANDBOX_TMP_ISOLATION = False
        verifiers_module._SANDBOX_SCAN_ENABLED = False
        uid_path = Path(tempfile.gettempdir()) / (
            "relaypatch-r10-uid-%d" % os.getpid())
        gid_path = Path(tempfile.gettempdir()) / (
            "relaypatch-r10-gid-%d" % os.getpid())
        record_a = record_b = None
        try:
            uid_path.unlink(missing_ok=True)
            gid_path.unlink(missing_ok=True)
            record_a = self._run_cross_run_create(uid_path, gid_path)
            run_a = record_a["run"]
            self.assertEqual(run_a["exit_code"], 0, run_a["stderr"])
            # With the tmpfs off, Run A's files persist on the host.
            self.assertTrue(uid_path.is_file())
            self.assertTrue(gid_path.is_file())
            outer_uid = run_a["sandbox_outer_uid"]
            outer_gid = run_a["sandbox_outer_gid"]
            # Re-plant the gid file with an owner Run B will not
            # match: mode 0040 grants read through the GROUP only,
            # and the kernel applies owner bits first — with Run B
            # reusing Run A's uid, the outer-owned 0040 file Run A
            # left would be denied on the owner bits before the
            # group is ever consulted. Owned here by the invoking
            # uid, the file leaks exactly when Run B reuses Run A's
            # gid.
            gid_path.unlink()
            gid_path.write_text("RUN_A_SECRET_GID\n", encoding="utf-8")
            os.chown(gid_path, os.getuid(), outer_gid)
            os.chmod(gid_path, 0o040)
            st_gid = gid_path.stat()
            self.assertEqual(
                (st_gid.st_uid, st_gid.st_gid, st_gid.st_mode & 0o777),
                (os.getuid(), outer_gid, 0o040))
            # R12 fixup: Run B re-selects Run A's identity only when
            # nothing else holds it at acquire time — a concurrent
            # run may legitimately hold outer_uid/outer_gid live
            # (the allocator's _uid_in_use gate, or a live lease in
            # the real lease dir), and then Run B correctly takes
            # the next id. Wait for the identity to be free, then
            # run B; retry the whole read (it is read-only) if a
            # concurrent run still snatched the identity in the gap
            # between the wait and B's acquire. The leak proof is
            # unchanged: the accepted Run B must hold Run A's exact
            # identity AND read both secrets.
            run_b = None
            for _attempt in range(3):
                free, blocker = self._wait_until_identity_free(
                    outer_uid, outer_gid,
                    lease_dir=verifiers_module._lease_dir_path())
                self.assertTrue(
                    free,
                    "Run A's identity %d/%d never became free: %s"
                    % (outer_uid, outer_gid, blocker))
                attempt_b = self._run_cross_run_read(uid_path, gid_path)
                attempt_run = attempt_b["run"]
                self.assertEqual(attempt_run["exit_code"], 0,
                                 attempt_run["stderr"])
                if attempt_run["sandbox_outer_uid"] == outer_uid and \
                        attempt_run["sandbox_outer_gid"] == outer_gid:
                    record_b = attempt_b
                    run_b = attempt_run
                    break
                shutil.rmtree(attempt_b["worktree"],
                              ignore_errors=True)
            self.assertIsNotNone(
                run_b,
                "Run B never re-selected Run A's identity %d/%d in "
                "3 attempts (concurrent runs kept taking it)"
                % (outer_uid, outer_gid))
            # With the scan off, Run B re-selects Run A's identity.
            self.assertEqual(run_b["sandbox_outer_uid"], outer_uid)
            self.assertEqual(run_b["sandbox_outer_gid"], outer_gid)
            # And reads both secrets: the leak is real.
            self.assertIn("UID_READ 'RUN_A_SECRET_UID\\n'",
                          run_b["stdout"])
            self.assertIn("GID_READ 'RUN_A_SECRET_GID\\n'",
                          run_b["stdout"])
        finally:
            (verifiers_module._SANDBOX_TMP_ISOLATION,
             verifiers_module._SANDBOX_SCAN_ENABLED) = saved
            self._cleanup_cross_run(record_a, record_b,
                                    uid_path, gid_path)

    def test_residual_scan_excludes_uid_gid_and_acl(self):
        # R10 (P1-R8-02) (c): the residual scan, in a scratch scan
        # root. A 0600 file owned by uid 60000 excludes that uid; a
        # 0640 file whose group is 60001 excludes that gid; and a
        # file whose POSIX ACL names uid 60002 / gid 60002 excludes
        # both (via the injected ACL reader: this host's filesystems
        # refuse real ACLs — setxattr of system.posix_acl_access
        # fails EOPNOTSUPP on /tmp, /dev/shm, /var/tmp and /home —
        # so the ACL branch is exercised through the reader seam,
        # with the parser itself checked on synthetic bytes below).
        scan_root = tempfile.mkdtemp(prefix="relaypatch-r10-scan-")
        saved_roots = verifiers_module._SANDBOX_SCAN_ROOTS
        saved_reader = verifiers_module._SANDBOX_ACL_READER
        verifiers_module._SANDBOX_SCAN_ROOTS = (scan_root,)
        try:
            owned = Path(scan_root, "owned-by-60000")
            owned.write_text("x\n", encoding="utf-8")
            os.chown(owned, 60000, 60000)
            os.chmod(owned, 0o600)
            grouped = Path(scan_root, "group-60001")
            grouped.write_text("y\n", encoding="utf-8")
            os.chown(grouped, os.getuid(), 60001)
            os.chmod(grouped, 0o640)
            acl_file = Path(scan_root, "acl-60002")
            acl_file.write_text("z\n", encoding="utf-8")
            acl_bytes = struct.pack("<HHI", 2, 4, 60002) \
                + struct.pack("<HHI", 8, 4, 60002)
            acl_path = str(acl_file)

            def _fake_reader(path, _want=acl_path, _raw=acl_bytes):
                if os.path.normpath(path) == os.path.normpath(_want):
                    return (_raw, None)
                return (None, None)

            verifiers_module._SANDBOX_ACL_READER = _fake_reader
            # Parser unit check on the same synthetic bytes.
            uids, gids = verifiers_module._parse_posix_acl(acl_bytes)
            self.assertEqual(uids, {60002})
            self.assertEqual(gids, {60002})
            self.assertEqual(verifiers_module._parse_posix_acl(b""),
                             (set(), set()))
            uid, gid, _, _ = verifiers_module._select_sandbox_outer_ids()
            self.assertNotEqual(uid, 60000)
            self.assertNotEqual(uid, 60002)
            self.assertNotEqual(gid, 60001)
            self.assertNotEqual(gid, 60002)
        finally:
            verifiers_module._SANDBOX_SCAN_ROOTS = saved_roots
            verifiers_module._SANDBOX_ACL_READER = saved_reader
            shutil.rmtree(scan_root, ignore_errors=True)

    def test_lease_blocks_live_and_reclaims_stale(self):
        # R10 (P1-R8-02): lease semantics at the selector level, in
        # a scratch lease directory. A live lease (this pid, future
        # expiry) blocks its identity; a stale lease (dead pid,
        # expired) is reclaimed by the next acquire; a released
        # lease leaves no file behind. Lease files hold only
        # run_id / pid / expires — no secret.
        lease_dir = tempfile.mkdtemp(prefix="relaypatch-r10-leases-")
        saved_dir = verifiers_module._SANDBOX_LEASE_DIR
        verifiers_module._SANDBOX_LEASE_DIR = lease_dir
        try:
            live = {"run_id": "r10-test-live", "pid": os.getpid(),
                    "expires": time.time() + 3600}
            Path(lease_dir, "uid-60000.lease").write_text(
                json.dumps(live), encoding="utf-8")
            Path(lease_dir, "gid-60000.lease").write_text(
                json.dumps(live), encoding="utf-8")
            uid, gid, _, _ = verifiers_module._select_sandbox_outer_ids()
            self.assertNotEqual(uid, 60000)
            self.assertNotEqual(gid, 60000)
            dead_pid = os.fork()
            if dead_pid == 0:
                os._exit(0)
            os.waitpid(dead_pid, 0)
            stale = {"run_id": "r10-test-stale", "pid": dead_pid,
                     "expires": time.time() - 10}
            Path(lease_dir, "uid-60000.lease").write_text(
                json.dumps(stale), encoding="utf-8")
            Path(lease_dir, "gid-60000.lease").write_text(
                json.dumps(stale), encoding="utf-8")
            # R12 fixup: the reclaim below proves the STALE lease is
            # freed — but the allocator also refuses an identity a
            # live process holds (_uid_in_use) or a residual file
            # names, and a concurrent run may hold 60000 at this
            # instant (a live holder also makes _lease_is_stale
            # judge the lease live, by design). Wait for 60000 to be
            # free of those external gates first; the stale-lease
            # reclaim itself is still what the acquire must prove.
            # R12 fixup2: the wait alone cannot close the gap —
            # a holder arriving between the wait and the acquire
            # still returns 60001 (run-19 failure 1). Acquire
            # through _acquire_expected_identity: it checks the
            # acquire's result and retries on a transient snatch,
            # so the 60000 assertions below still prove the
            # reclaim, not the absence of concurrency. The scratch
            # lease dir is passed so the wait also sees the stale
            # lease itself (stale = free; live = blocker).
            uid2, gid2, _, _, lease = self._acquire_expected_identity(
                60000, 60000, lease_dir=lease_dir,
                context="stale-lease reclaim")
            self.assertEqual(uid2, 60000)
            self.assertEqual(gid2, 60000)
            for path in lease.paths:
                content = json.loads(Path(path).read_text(
                    encoding="utf-8"))
                self.assertEqual(set(content),
                                 {"run_id", "pid", "expires"})
                self.assertEqual(content["pid"], os.getpid())
                self.assertEqual(content["run_id"], lease.run_id)
                self.assertGreater(content["expires"], time.time())
            lease.release()
            self.assertFalse(
                Path(lease_dir, "uid-60000.lease").exists())
            self.assertFalse(
                Path(lease_dir, "gid-60000.lease").exists())
            lease.release()
        finally:
            verifiers_module._SANDBOX_LEASE_DIR = saved_dir
            shutil.rmtree(lease_dir, ignore_errors=True)

    # --- R11 (P1-R8-02, IPC namespace) ------------------------------

    @staticmethod
    def _ipc_names():
        # One queue name / SysV key / secret per test process, so
        # two test processes (or a re-run) can never collide.
        pid = os.getpid()
        return ("/relaypatch-r11-mq-%d" % pid,
                0x51000000 + (pid % 0xFFFF),
                "R11_IPC_SECRET_%d" % pid)

    def _run_ipc_create(self, artifact, mq_name, sysv_key, secret):
        # The probe is a non-Python command (the compiled helper), so
        # no sitecustomize blocker applies; its directory is bound
        # back into the per-run /tmp tmpfs (the R9 setuid seam).
        tmpdir, binary = artifact
        saved_binds = verifiers_module._SANDBOX_TMP_BIND_BACKS
        verifiers_module._SANDBOX_TMP_BIND_BACKS = (tmpdir,)
        try:
            return self._run_probe(
                [binary, "create", mq_name, str(sysv_key), secret])
        finally:
            verifiers_module._SANDBOX_TMP_BIND_BACKS = saved_binds

    def _run_ipc_read(self, artifact, mq_name, sysv_key, secret):
        tmpdir, binary = artifact
        saved_binds = verifiers_module._SANDBOX_TMP_BIND_BACKS
        verifiers_module._SANDBOX_TMP_BIND_BACKS = (tmpdir,)
        try:
            return self._run_probe(
                [binary, "read", mq_name, str(sysv_key), secret])
        finally:
            verifiers_module._SANDBOX_TMP_BIND_BACKS = saved_binds

    @staticmethod
    def _ipc_ns_of(stdout):
        for line in stdout.splitlines():
            if line.startswith("IPCNS "):
                return line.split(None, 1)[1].strip()
        return None

    @staticmethod
    def _cleanup_ipc_host(mq_name, sysv_key):
        # Best-effort host-side removal of Run A's IPC objects.
        # Post-fix this is a no-op by design: Run A's IPC namespace
        # is destroyed when its last process exits, and its objects
        # are destroyed with it — mq_open/msgget from here return
        # ENOENT. Pre-fix (shared IPC namespace) it removes what
        # Run B did not already unlink. Every failure is ignored.
        try:
            librt = ctypes.CDLL("librt.so.1", use_errno=True)
        except OSError:
            try:
                librt = ctypes.CDLL("libc.so.6", use_errno=True)
            except OSError:
                return
        try:
            librt.mq_unlink.argtypes = [ctypes.c_char_p]
            librt.mq_unlink(mq_name.encode())
        except (OSError, AttributeError):
            pass
        try:
            libc = ctypes.CDLL("libc.so.6", use_errno=True)
            libc.msgget.restype = ctypes.c_int
            libc.msgget.argtypes = [ctypes.c_int, ctypes.c_int]
            libc.msgctl.restype = ctypes.c_int
            libc.msgctl.argtypes = [ctypes.c_int, ctypes.c_int,
                                    ctypes.c_void_p]
            libc.semget.restype = ctypes.c_int
            libc.semget.argtypes = [ctypes.c_int, ctypes.c_int,
                                    ctypes.c_int]
            libc.shmget.restype = ctypes.c_int
            libc.shmget.argtypes = [ctypes.c_int, ctypes.c_size_t,
                                    ctypes.c_int]
            libc.shmctl.restype = ctypes.c_int
            libc.shmctl.argtypes = [ctypes.c_int, ctypes.c_int,
                                    ctypes.c_void_p]
            msgid = libc.msgget(sysv_key, 0)
            if msgid >= 0:
                libc.msgctl(msgid, 0, None)
            semid = libc.semget(sysv_key, 1, 0)
            if semid >= 0:
                class _Semun(ctypes.Union):
                    _fields_ = [("val", ctypes.c_int),
                                ("buf", ctypes.c_void_p),
                                ("array", ctypes.c_void_p)]
                libc.semctl.restype = ctypes.c_int
                libc.semctl.argtypes = [ctypes.c_int, ctypes.c_int,
                                        ctypes.c_int, _Semun]
                libc.semctl(semid, 0, 0, _Semun())
            shmid = libc.shmget(sysv_key, 4096, 0)
            if shmid >= 0:
                libc.shmctl(shmid, 0, None)
        except (OSError, AttributeError):
            pass

    def _host_cannot_see_ipc(self, mq_name, sysv_key):
        # The host (initial IPC namespace) must not be able to open
        # Run A's objects at all: post-fix they live in Run A's own
        # IPC namespace. A host that CAN open them means the run
        # shared the host IPC namespace.
        librt = ctypes.CDLL("librt.so.1", use_errno=True)
        librt.mq_open.restype = ctypes.c_int
        librt.mq_open.argtypes = [ctypes.c_char_p, ctypes.c_int,
                                  ctypes.c_int, ctypes.c_void_p]
        self.assertLess(
            librt.mq_open(mq_name.encode(), 2, 0, None), 0,
            "host mq_open saw Run A's queue (shared IPC namespace)")
        libc = ctypes.CDLL("libc.so.6", use_errno=True)
        libc.msgget.restype = ctypes.c_int
        libc.msgget.argtypes = [ctypes.c_int, ctypes.c_int]
        self.assertLess(libc.msgget(sysv_key, 0), 0,
                        "host msgget saw Run A's SysV queue")
        self.assertNotIn(mq_name.lstrip("/"),
                         os.listdir("/dev/mqueue"))

    def test_ipc_namespace_isolates_posix_mq_and_sysv(self):
        # R11 (P1-R8-02) (GPT R10 §一.1): on the production path.
        # Run A creates a 0600 POSIX message queue and SysV message
        # queue / semaphore / shared memory holding a secret, and
        # exits without removing them. Run B must see NONE of them
        # — no queue, no SysV object, no /dev/mqueue entry — and its
        # IPC namespace must differ from Run A's and from the host's.
        # The isolation must hold DESPITE identity reuse: Run B is
        # asserted to hold Run A's outer uid AND gid (the lease is
        # released at the end of Run A and no residual file excludes
        # the identity, so the selector hands it out again — the
        # exact GPT leak premise). If Run B reused the identity and
        # still cannot read, the IPC namespace carries the isolation.
        mq_name, sysv_key, secret = self._ipc_names()
        host_ipcns = os.readlink("/proc/self/ns/ipc")
        artifact = _build_ipc_probe_artifact()
        if artifact is None:
            self.skipTest("no C compiler for the IPC probe")
        record_a = record_b = None
        try:
            self._cleanup_ipc_host(mq_name, sysv_key)
            record_a = self._run_ipc_create(artifact, mq_name, sysv_key,
                                            secret)
            run_a = record_a["run"]
            self.assertEqual(run_a["exit_code"], 0, run_a["stderr"])
            self.assertIn("MQ_CREATED %s" % mq_name, run_a["stdout"])
            self.assertIn("SYSV_MSG_CREATED", run_a["stdout"])
            self.assertIn("SYSV_SEM_CREATED", run_a["stdout"])
            self.assertIn("SYSV_SHM_CREATED", run_a["stdout"])
            self.assertIn("IPC_CREATED_ALL", run_a["stdout"])
            # R11: the run's OWN queue is visible in its own
            # (remounted) /dev/mqueue view — the mount is a live
            # mqueue fs for the run's namespace, not a dead cover.
            # The create probe lists /dev/mqueue twice: empty before
            # creating, containing its own queue afterwards.
            mqueue_lists = [line for line in run_a["stdout"].splitlines()
                            if line.startswith("MQUEUE_LIST")]
            self.assertTrue(mqueue_lists, run_a["stdout"])
            self.assertIn(mq_name.lstrip("/"), mqueue_lists[-1])
            ipcns_a = self._ipc_ns_of(run_a["stdout"])
            self.assertIsNotNone(ipcns_a, run_a["stdout"])
            self.assertNotEqual(ipcns_a, host_ipcns,
                                "Run A shares the host IPC namespace")
            # Host-side corroboration: the objects are not in the
            # host IPC namespace at all (pre-fix they would be).
            self._host_cannot_see_ipc(mq_name, sysv_key)
            record_b = self._run_ipc_read(artifact, mq_name, sysv_key,
                                            secret)
            run_b = record_b["run"]
            self.assertEqual(run_b["exit_code"], 0, run_b["stderr"])
            # Identity reuse: the leak premise holds, yet nothing
            # is readable — the IPC namespace, not rotation, stops
            # it. (A different identity here would make the test
            # vacuous: a fresh uid could not have read the 0600
            # objects even in a shared IPC namespace.)
            self.assertEqual(run_b["sandbox_outer_uid"],
                             run_a["sandbox_outer_uid"])
            self.assertEqual(run_b["sandbox_outer_gid"],
                             run_a["sandbox_outer_gid"])
            ipcns_b = self._ipc_ns_of(run_b["stdout"])
            self.assertIsNotNone(ipcns_b, run_b["stdout"])
            # NOTE: Run A and Run B IPC-namespace ids are NOT compared
            # here. The kernel recycles ipc-namespace inode numbers
            # once a namespace is destroyed (verified live: sequential
            # `unshare -i` runs report the same ipc:[4026532809]
            # three times, while two CONCURRENT ones always differ),
            # so equal ids across sequential runs prove nothing —
            # the object-invisibility assertions below are the
            # security property, and the concurrent-runs test proves
            # distinct namespaces while both are alive.
            self.assertNotEqual(ipcns_b, host_ipcns,
                                "Run B shares the host IPC namespace")
            self.assertIn("MQ_READ DENIED", run_b["stdout"])
            self.assertIn("SYSV_MSG_MISSING", run_b["stdout"])
            self.assertIn("SYSV_SEM_MISSING", run_b["stdout"])
            self.assertIn("SYSV_SHM_MISSING", run_b["stdout"])
            self.assertNotIn(secret, run_b["stdout"])
            self.assertNotIn(mq_name.lstrip("/"), run_b["stdout"])
        finally:
            self._cleanup_ipc_host(mq_name, sysv_key)
            shutil.rmtree(artifact[0], ignore_errors=True)
            for record in (record_a, record_b):
                if record is not None:
                    shutil.rmtree(record["worktree"], ignore_errors=True)

    def test_ipc_namespaces_differ_for_concurrent_runs(self):
        # R11: the sound namespace-distinctness proof. Two runs
        # overlapping in time must hold DIFFERENT IPC namespaces
        # (both alive at once, so kernel id recycling cannot make
        # them coincide — the sequential A/B id comparison is
        # unsound, see the fixed test's note). Each run creates its
        # own queue under its own name/key and sleeps 2 s inside
        # the sandbox ("create-sleep"), so both are alive together;
        # the barrier makes them start together. The bind-back is
        # set once outside the threads (the per-run helpers mutate
        # the same module global, which would race between threads).
        verifiers_module._get_sandbox_prefix()
        artifact = _build_ipc_probe_artifact()
        if artifact is None:
            self.skipTest("no C compiler for the IPC probe")
        tmpdir, binary = artifact
        host_ipcns = os.readlink("/proc/self/ns/ipc")
        names = []
        for suffix in (1, 2):
            pid = os.getpid()
            names.append(("/relaypatch-r11-mq-c%d-%d" % (suffix, pid),
                          0x52000000 + suffix * 0x1000 + (pid % 0xFFF),
                          "R11_IPC_SECRET_C%d_%d" % (suffix, pid)))
        barrier = threading.Barrier(2)
        results = []
        errors = []
        records = []

        def _one(mq_name, sysv_key, secret):
            record = None
            try:
                barrier.wait(timeout=10)
                record = self._run_probe(
                    [binary, "create-sleep", mq_name, str(sysv_key),
                     secret])
                run = record["run"]
                self.assertEqual(run["exit_code"], 0, run["stderr"])
                self.assertIn("IPC_CREATED_ALL", run["stdout"])
                ipcns = self._ipc_ns_of(run["stdout"])
                self.assertIsNotNone(ipcns, run["stdout"])
                results.append((ipcns, run["sandbox_outer_uid"]))
            except BaseException as exc:  # noqa: BLE001 - re-raised below
                errors.append(exc)
            finally:
                if record is not None:
                    records.append(record)

        saved_binds = verifiers_module._SANDBOX_TMP_BIND_BACKS
        verifiers_module._SANDBOX_TMP_BIND_BACKS = (tmpdir,)
        try:
            threads = [threading.Thread(target=_one, args=n)
                       for n in names]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join(timeout=60)
        finally:
            verifiers_module._SANDBOX_TMP_BIND_BACKS = saved_binds
            for mq_name, sysv_key, _ in names:
                self._cleanup_ipc_host(mq_name, sysv_key)
            shutil.rmtree(tmpdir, ignore_errors=True)
            for record in records:
                shutil.rmtree(record["worktree"], ignore_errors=True)
        if errors:
            raise errors[0]
        self.assertEqual(len(results), 2)
        self.assertNotEqual(results[0][0], results[1][0],
                            "two overlapping runs share one IPC namespace")
        self.assertNotEqual(results[0][0], host_ipcns)
        self.assertNotEqual(results[1][0], host_ipcns)

    def test_ipc_leak_reproduces_without_ipc_namespace(self):
        # R11 mutation check: with "-i" removed from BOTH candidate
        # prefixes (the R10 production parameters), the SAME driver
        # must LEAK — proving the driver can demonstrate the leak
        # and "-i" carries the fixed behaviour. Run B reuses Run A's
        # identity and reads the secret from the POSIX queue, the
        # SysV message queue and the shared memory, and sees the
        # semaphore; both runs share the host IPC namespace. Run B
        # unlinks/removes everything it reads, so the host is clean
        # afterwards. Two-step shape, and WHY: removing "-i" ALONE
        # now REFUSES the run instead of leaking — the launcher's
        # /dev/mqueue remount fails closed (EBUSY: the host IPC
        # namespace already has an mqueue mount) when the IPC
        # namespace is not fresh, so the sandbox probe fails and no
        # run starts (step 1 asserts that refusal). The leak is
        # therefore reproduced with BOTH "-i" removed AND the remount
        # disabled (step 2) — the pre-R11 production shape (no "-i",
        # host-bound /dev/mqueue view) — which is exactly the
        # configuration GPT's R10 repro ran in. The two layers are
        # still proved separately: this test proves "-i" carries the
        # mq_open isolation, test_mqueue_mount_* proves the remount
        # carries the /dev/mqueue view.
        mq_name, sysv_key, secret = self._ipc_names()
        host_ipcns = os.readlink("/proc/self/ns/ipc")
        artifact = _build_ipc_probe_artifact()
        if artifact is None:
            self.skipTest("no C compiler for the IPC probe")
        saved_candidates = verifiers_module._SANDBOX_PREFIX_CANDIDATES
        saved_cache = (verifiers_module._SANDBOX_PREFIX,
                       verifiers_module._SANDBOX_FILE_MODE,
                       verifiers_module._SANDBOX_COVERS)
        saved_remount = verifiers_module._SANDBOX_MQUEUE_REMOUNT
        record_a = record_b = None
        try:
            verifiers_module._SANDBOX_PREFIX_CANDIDATES = (
                ("unshare", "-m", "-n", "-p", "-f"),
                ("unshare", "-U", "-n", "-p", "-f"),
            )
            verifiers_module._SANDBOX_PREFIX = verifiers_module._UNSET
            verifiers_module._SANDBOX_FILE_MODE = verifiers_module._UNSET
            verifiers_module._SANDBOX_COVERS = verifiers_module._UNSET
            # Step 1: "-i" removed, remount still enabled — the run
            # is refused (the remount fails closed without a fresh
            # IPC namespace), not leaked. The probe failure is
            # cached as _SANDBOX_PREFIX None, so the cache is reset
            # again before step 2.
            with self.assertRaises(RelayError) as caught:
                self._run_ipc_create(artifact, mq_name, sysv_key,
                                     secret)
            self.assertIn("isolation_violation", str(caught.exception))
            verifiers_module._SANDBOX_PREFIX = verifiers_module._UNSET
            verifiers_module._SANDBOX_FILE_MODE = verifiers_module._UNSET
            verifiers_module._SANDBOX_COVERS = verifiers_module._UNSET
            # Step 2: remount also disabled — the pre-R11 shape.
            verifiers_module._SANDBOX_MQUEUE_REMOUNT = False
            self._cleanup_ipc_host(mq_name, sysv_key)
            record_a = self._run_ipc_create(artifact, mq_name, sysv_key,
                                            secret)
            run_a = record_a["run"]
            self.assertEqual(run_a["exit_code"], 0, run_a["stderr"])
            self.assertIn("IPC_CREATED_ALL", run_a["stdout"])
            ipcns_a = self._ipc_ns_of(run_a["stdout"])
            self.assertEqual(ipcns_a, host_ipcns,
                             "without -i Run A should share the host "
                             "IPC namespace, got %r" % ipcns_a)
            record_b = self._run_ipc_read(artifact, mq_name, sysv_key,
                                            secret)
            run_b = record_b["run"]
            self.assertEqual(run_b["exit_code"], 0, run_b["stderr"])
            self.assertEqual(run_b["sandbox_outer_uid"],
                             run_a["sandbox_outer_uid"])
            self.assertEqual(self._ipc_ns_of(run_b["stdout"]), ipcns_a)
            self.assertIn("MQ_READ %r" % secret, run_b["stdout"])
            self.assertIn("SYSV_MSG_READ %r" % secret, run_b["stdout"])
            self.assertIn("SYSV_SEM_EXISTS", run_b["stdout"])
            self.assertIn("SYSV_SHM_READ %r" % secret, run_b["stdout"])
        finally:
            verifiers_module._SANDBOX_PREFIX_CANDIDATES = saved_candidates
            (verifiers_module._SANDBOX_PREFIX,
             verifiers_module._SANDBOX_FILE_MODE,
             verifiers_module._SANDBOX_COVERS) = saved_cache
            verifiers_module._SANDBOX_MQUEUE_REMOUNT = saved_remount
            self._cleanup_ipc_host(mq_name, sysv_key)
            shutil.rmtree(artifact[0], ignore_errors=True)
            for record in (record_a, record_b):
                if record is not None:
                    shutil.rmtree(record["worktree"], ignore_errors=True)

    # --- R11 (P1-R8-02, /dev/mqueue mount) ------------------------

    @staticmethod
    def _host_create_mq(mq_name, secret):
        # Create a 0600 POSIX queue in the HOST IPC namespace,
        # owned by the host (root) uid, and leave it there (no
        # unlink): the plant a run must not be able to see.
        class _MqAttr(ctypes.Structure):
            _fields_ = [("mq_flags", ctypes.c_long),
                        ("mq_maxmsg", ctypes.c_long),
                        ("mq_msgsize", ctypes.c_long),
                        ("mq_curmsgs", ctypes.c_long)]
        librt = ctypes.CDLL("librt.so.1", use_errno=True)
        librt.mq_open.restype = ctypes.c_int
        librt.mq_open.argtypes = [ctypes.c_char_p, ctypes.c_int,
                                  ctypes.c_int, ctypes.c_void_p]
        librt.mq_send.restype = ctypes.c_int
        librt.mq_send.argtypes = [ctypes.c_int, ctypes.c_char_p,
                                  ctypes.c_size_t, ctypes.c_uint]
        librt.mq_close.restype = ctypes.c_int
        attr = _MqAttr(0, 10, 256, 0)
        mqd = librt.mq_open(mq_name.encode(), 0o100 | 0o200 | 2, 0o600,
                            ctypes.byref(attr))
        assert mqd >= 0, "host mq_open failed"
        assert librt.mq_send(mqd, secret.encode(), len(secret),
                             0) == 0
        librt.mq_close(mqd)
        assert mq_name.lstrip("/") in os.listdir("/dev/mqueue")

    @staticmethod
    def _host_unlink_mq(mq_name):
        try:
            librt = ctypes.CDLL("librt.so.1", use_errno=True)
            librt.mq_unlink.argtypes = [ctypes.c_char_p]
            librt.mq_unlink(mq_name.encode())
        except OSError:
            pass

    def _run_mqueue_probe(self, mq_name):
        probe = """
import os
MQ_NAME = {mq_name}
print('IPCNS', os.readlink('/proc/self/ns/ipc'), flush=True)
print('MQUEUE_LIST', sorted(os.listdir('/dev/mqueue')), flush=True)
try:
    _fd = os.open('/dev/mqueue/' + MQ_NAME, os.O_RDWR)
    print('MQUEUE_OPEN_OK', _fd, flush=True)
    os.close(_fd)
except OSError as _exc:
    print('MQUEUE_OPEN_ERR', _exc.errno, flush=True)
try:
    os.unlink('/dev/mqueue/' + MQ_NAME)
    print('MQUEUE_UNLINK_OK', flush=True)
except OSError as _exc:
    print('MQUEUE_UNLINK_ERR', _exc.errno, flush=True)
""".format(mq_name=repr(mq_name.lstrip("/")))
        return self._run_probe(["python3", "-c", probe])

    def test_mqueue_mount_matches_run_ipc_namespace(self):
        # R11 (P1-R8-02): the /dev/mqueue mount inside a run must
        # show the run's OWN IPC namespace, not the host's. The host
        # plants a 0600 queue in the host IPC namespace (owned by
        # host root); a run must not list it, must fail to open it
        # with ENOENT (not EACCES — the name does not exist in its
        # view at all), and must fail to unlink it with ENOENT.
        # Without the remount the same probe lists the host queue
        # (see the mutation test and
        # artifacts/R11/p1_r8_02_ipc_fix.md §6). The host queue is
        # byte-identical afterwards (the run never touches it).
        mq_name = "/relaypatch-r11-mq-mount-%d" % os.getpid()
        secret = "R11_MQMOUNT_SECRET_%d" % os.getpid()
        record = None
        try:
            self._host_unlink_mq(mq_name)
            self._host_create_mq(mq_name, secret)
            record = self._run_mqueue_probe(mq_name)
            run = record["run"]
            self.assertEqual(run["exit_code"], 0, run["stderr"])
            self.assertNotIn(mq_name.lstrip("/"), run["stdout"])
            self.assertIn("MQUEUE_OPEN_ERR 2", run["stdout"])
            self.assertIn("MQUEUE_UNLINK_ERR 2", run["stdout"])
            self.assertNotIn("MQUEUE_OPEN_OK", run["stdout"])
            self.assertNotIn("MQUEUE_UNLINK_OK", run["stdout"])
            self.assertIn(mq_name.lstrip("/"), os.listdir("/dev/mqueue"))
        finally:
            self._host_unlink_mq(mq_name)
            if record is not None:
                shutil.rmtree(record["worktree"], ignore_errors=True)

    def test_mqueue_mount_leaks_host_queues_when_remount_disabled(self):
        # R11 mutation check: with the mqueue remount disabled, the
        # same probe must SEE the host queue in its /dev/mqueue
        # listing — proving the remount (not the "-i" flag alone)
        # carries the /dev/mqueue view. The queue is host-root-owned,
        # so open is denied EACCES here (a same-uid host queue would
        # open — see the evidence file §6); the listing assertion is
        # what fails the test without the remount.
        mq_name = "/relaypatch-r11-mq-mount-%d" % os.getpid()
        secret = "R11_MQMOUNT_SECRET_%d" % os.getpid()
        saved = verifiers_module._SANDBOX_MQUEUE_REMOUNT
        verifiers_module._SANDBOX_MQUEUE_REMOUNT = False
        record = None
        try:
            self._host_unlink_mq(mq_name)
            self._host_create_mq(mq_name, secret)
            record = self._run_mqueue_probe(mq_name)
            run = record["run"]
            self.assertEqual(run["exit_code"], 0, run["stderr"])
            self.assertIn(mq_name.lstrip("/"), run["stdout"])
        finally:
            verifiers_module._SANDBOX_MQUEUE_REMOUNT = saved
            self._host_unlink_mq(mq_name)
            if record is not None:
                shutil.rmtree(record["worktree"], ignore_errors=True)

    # --- R11 (P1-R8-02, fail-closed residual scan) -------------------

    def _scan_root_with_file(self):
        scan_root = tempfile.mkdtemp(prefix="relaypatch-r11-scan-")
        owned = Path(scan_root, "owned")
        owned.write_text("x\n", encoding="utf-8")
        return scan_root

    def test_residual_scan_fails_closed_on_acl_reader_error(self):
        # R11 (GPT R10 §一.3): a failing ACL reader (the injected
        # seam) must refuse, never report "no ACL". The reader raises
        # exactly the way a real xattr failure surfaces.
        scan_root = self._scan_root_with_file()
        saved_roots = verifiers_module._SANDBOX_SCAN_ROOTS
        saved_reader = verifiers_module._SANDBOX_ACL_READER
        verifiers_module._SANDBOX_SCAN_ROOTS = (scan_root,)

        def _failing_reader(path):
            raise OSError(5, "simulated xattr failure")

        verifiers_module._SANDBOX_ACL_READER = _failing_reader
        try:
            with self.assertRaises(RelayError) as caught:
                verifiers_module._scan_residual_owners([60000], [60000])
            self.assertIn("isolation_violation", str(caught.exception))
        finally:
            verifiers_module._SANDBOX_SCAN_ROOTS = saved_roots
            verifiers_module._SANDBOX_ACL_READER = saved_reader
            shutil.rmtree(scan_root, ignore_errors=True)

    def test_residual_scan_fails_closed_on_listxattr_error(self):
        # R11: the REAL reader path — os.listxattr itself failing
        # (not the injected seam) must refuse as well. Pre-fix this
        # returned an empty ACL set and the scan continued.
        scan_root = self._scan_root_with_file()
        saved_roots = verifiers_module._SANDBOX_SCAN_ROOTS
        saved_reader = verifiers_module._SANDBOX_ACL_READER
        real_listxattr = os.listxattr
        verifiers_module._SANDBOX_SCAN_ROOTS = (scan_root,)
        verifiers_module._SANDBOX_ACL_READER = None

        def _failing_listxattr(path, follow_symlinks=True):
            raise OSError(5, "simulated listxattr failure")

        os.listxattr = _failing_listxattr
        try:
            with self.assertRaises(RelayError) as caught:
                verifiers_module._scan_residual_owners([60000], [60000])
            self.assertIn("isolation_violation", str(caught.exception))
        finally:
            os.listxattr = real_listxattr
            verifiers_module._SANDBOX_SCAN_ROOTS = saved_roots
            verifiers_module._SANDBOX_ACL_READER = saved_reader
            shutil.rmtree(scan_root, ignore_errors=True)

    def test_residual_scan_fails_closed_on_getxattr_error(self):
        # R11: the REAL reader path — listxattr reports a POSIX ACL
        # attribute but getxattr then fails. Pre-fix the ACL was
        # skipped and the scan continued as if it named nobody.
        scan_root = self._scan_root_with_file()
        saved_roots = verifiers_module._SANDBOX_SCAN_ROOTS
        saved_reader = verifiers_module._SANDBOX_ACL_READER
        real_listxattr = os.listxattr
        real_getxattr = os.getxattr
        verifiers_module._SANDBOX_SCAN_ROOTS = (scan_root,)
        verifiers_module._SANDBOX_ACL_READER = None

        def _listing_listxattr(path, follow_symlinks=True):
            return ["system.posix_acl_access"]

        def _failing_getxattr(path, attr, follow_symlinks=True):
            raise OSError(5, "simulated getxattr failure")

        os.listxattr = _listing_listxattr
        os.getxattr = _failing_getxattr
        try:
            with self.assertRaises(RelayError) as caught:
                verifiers_module._scan_residual_owners([60000], [60000])
            self.assertIn("isolation_violation", str(caught.exception))
        finally:
            os.listxattr = real_listxattr
            os.getxattr = real_getxattr
            verifiers_module._SANDBOX_SCAN_ROOTS = saved_roots
            verifiers_module._SANDBOX_ACL_READER = saved_reader
            shutil.rmtree(scan_root, ignore_errors=True)

    def test_residual_scan_fails_closed_on_unreadable_directory(self):
        # R11: an unreadable directory under a scan root must refuse.
        # This host runs the suite as root, and root bypasses mode
        # bits, so a chmod-000 directory is still readable here —
        # the EACCES is therefore injected at os.scandir (the exact
        # call os.walk uses to list a directory), which is what a
        # non-root run meets on a 000 directory. The production code
        # path exercised is real: os.walk -> onerror -> RelayError.
        scan_root = self._scan_root_with_file()
        hidden = Path(scan_root, "hidden-dir")
        hidden.mkdir()
        Path(hidden, "inner").write_text("y\n", encoding="utf-8")
        saved_roots = verifiers_module._SANDBOX_SCAN_ROOTS
        real_scandir = os.scandir
        verifiers_module._SANDBOX_SCAN_ROOTS = (scan_root,)

        def _failing_scandir(path):
            if os.path.normpath(path) == os.path.normpath(str(hidden)):
                raise OSError(13, "simulated unreadable directory")
            return real_scandir(path)

        os.scandir = _failing_scandir
        try:
            with self.assertRaises(RelayError) as caught:
                verifiers_module._scan_residual_owners([60000], [60000])
            self.assertIn("isolation_violation", str(caught.exception))
        finally:
            os.scandir = real_scandir
            verifiers_module._SANDBOX_SCAN_ROOTS = saved_roots
            shutil.rmtree(scan_root, ignore_errors=True)

    def test_residual_scan_fails_closed_on_lstat_error(self):
        # R11: an lstat failure on any entry must refuse, never
        # silently skip the entry. Pre-fix _check returned early on
        # OSError, so an entry the scan could not stat was treated
        # as clean.
        scan_root = self._scan_root_with_file()
        target = str(Path(scan_root, "owned"))
        saved_roots = verifiers_module._SANDBOX_SCAN_ROOTS
        real_lstat = os.lstat
        verifiers_module._SANDBOX_SCAN_ROOTS = (scan_root,)

        def _failing_lstat(path):
            if os.path.normpath(path) == os.path.normpath(target):
                raise OSError(2, "simulated lstat failure")
            return real_lstat(path)

        os.lstat = _failing_lstat
        try:
            with self.assertRaises(RelayError) as caught:
                verifiers_module._scan_residual_owners([60000], [60000])
            self.assertIn("isolation_violation", str(caught.exception))
        finally:
            os.lstat = real_lstat
            verifiers_module._SANDBOX_SCAN_ROOTS = saved_roots
            shutil.rmtree(scan_root, ignore_errors=True)

    def test_residual_scan_still_skips_nonexistent_root(self):
        # R11: the fail-closed change deliberately keeps ONE skip —
        # a scan root that does not exist at all. Absence is not a
        # failure: there is nothing under that path to check, and a
        # root that was never created cannot hide a residual. This
        # is the boundary: a root that EXISTS but cannot be read
        # refuses (test above), a root that does not exist is skipped.
        saved_roots = verifiers_module._SANDBOX_SCAN_ROOTS
        verifiers_module._SANDBOX_SCAN_ROOTS = (
            "/definitely-not-here-relaypatch-r11",)
        try:
            found_uid, found_gid = \
                verifiers_module._scan_residual_owners([60000], [60000])
            self.assertEqual((found_uid, found_gid), (set(), set()))
        finally:
            verifiers_module._SANDBOX_SCAN_ROOTS = saved_roots

    def test_residual_scan_tolerates_vanished_entry(self):
        # R12 fixup2 (run-19 failure 3): under concurrent runs a
        # worktree directory can be cleaned up by its owner between
        # the scan's listing and its stat/xattr read, and the R11
        # scan refused fail-closed on the ENOENT — failing two of
        # eight concurrent runs spuriously (one on stat, one on
        # list-directory). The product decision (see
        # _scan_entry_is_gone): tolerate an entry that is PROVABLY
        # GONE (ENOENT and no longer exists), because a vanished
        # entry owns nothing, carries no ACL, and cannot leak — and
        # the lease + live-process gates still block live-held
        # identities. This test proves all three ENOENT sites
        # tolerate a genuinely vanished entry AND still detect a
        # real residual (a file owned by uid 60000) in the same
        # walk. The fail-closed side is NOT re-proved here: the R11
        # tests above still prove an entry that EXISTS but cannot
        # be statted/read (injected OSError on an existing file)
        # refuses. Vanishing is produced by real deletion / real
        # absence, never by faking an exception: the distinction
        # the product draws is existence, so the test must exercise
        # genuine absence.
        scan_root = tempfile.mkdtemp(prefix="relaypatch-r12-scan-")
        saved_roots = verifiers_module._SANDBOX_SCAN_ROOTS
        saved_reader = verifiers_module._SANDBOX_ACL_READER
        verifiers_module._SANDBOX_SCAN_ROOTS = (scan_root,)
        verifiers_module._SANDBOX_ACL_READER = None
        real_walk = os.walk
        real_listxattr = os.listxattr
        real_getxattr = os.getxattr
        try:
            real_file = Path(scan_root, "real-60000")
            real_file.write_text("x\n", encoding="utf-8")
            os.chown(real_file, 60000, 60000)
            os.chmod(real_file, 0o600)
            ghost = os.path.join(scan_root, "ghost-dir")

            def _scan():
                return verifiers_module._scan_residual_owners(
                    [60000], [60000])

            # Phase 1 — lstat ENOENT: the walk yields a directory
            # that does not exist; the genuine FileNotFoundError
            # from the real lstat is tolerated, and the real
            # residual is still found.
            def _ghost_walk(top, followlinks=False, onerror=None):
                yield (top, ["ghost-dir"], ["real-60000"])

            os.walk = _ghost_walk
            try:
                found_uid, found_gid = _scan()
            finally:
                os.walk = real_walk
            self.assertEqual((found_uid, found_gid),
                             ({60000}, {60000}),
                             "vanished lstat entry hid the residual")

            # Phase 2 — walk onerror ENOENT: the walk reports a
            # vanished directory through onerror; tolerated, and
            # the real residual is still found.
            def _onerror_walk(top, followlinks=False, onerror=None):
                yield (top, [], ["real-60000"])
                if onerror is not None:
                    onerror(FileNotFoundError(
                        2, "No such file or directory", ghost))

            os.walk = _onerror_walk
            try:
                found_uid, found_gid = _scan()
            finally:
                os.walk = real_walk
            self.assertEqual((found_uid, found_gid),
                             ({60000}, {60000}),
                             "vanished walk entry hid the residual")

            # Phase 3 — walk onerror non-ENOENT still refuses: the
            # same onerror path with EACCES on an existing
            # directory must raise RelayError.
            existing_dir = Path(scan_root, "existing-dir")
            existing_dir.mkdir()

            def _eacces_walk(top, followlinks=False, onerror=None):
                yield (top, [], ["real-60000"])
                if onerror is not None:
                    onerror(OSError(13, "Permission denied",
                                    str(existing_dir)))

            os.walk = _eacces_walk
            try:
                with self.assertRaises(RelayError) as caught:
                    _scan()
                self.assertIn("isolation_violation",
                              str(caught.exception))
            finally:
                os.walk = real_walk

            # Phase 4 — listxattr ENOENT: the decoy file exists
            # when listed and statted, then is really deleted
            # inside listxattr; the genuine FileNotFoundError from
            # the real listxattr is tolerated, and the real
            # residual is still found.
            decoy4 = Path(scan_root, "decoy4")
            decoy4.write_text("d\n", encoding="utf-8")
            deleted4 = {"done": False}

            def _deleting_listxattr(path, follow_symlinks=True):
                if os.path.normpath(path) == os.path.normpath(
                        str(decoy4)) and not deleted4["done"]:
                    deleted4["done"] = True
                    os.unlink(decoy4)
                return real_listxattr(path,
                                      follow_symlinks=follow_symlinks)

            os.listxattr = _deleting_listxattr
            try:
                found_uid, found_gid = _scan()
            finally:
                os.listxattr = real_listxattr
            self.assertTrue(deleted4["done"],
                            "decoy was never listed, test is vacuous")
            self.assertEqual((found_uid, found_gid),
                             ({60000}, {60000}),
                             "vanished listxattr entry hid the residual")

            # Phase 5 — getxattr ENOENT: listxattr advertises a
            # POSIX ACL attribute for the decoy, which is really
            # deleted inside getxattr; tolerated, and the real
            # residual is still found.
            decoy5 = Path(scan_root, "decoy5")
            decoy5.write_text("d\n", encoding="utf-8")
            deleted5 = {"done": False}

            def _listing_listxattr(path, follow_symlinks=True):
                if os.path.normpath(path) == os.path.normpath(
                        str(decoy5)):
                    return ["system.posix_acl_access"]
                return real_listxattr(
                    path, follow_symlinks=follow_symlinks)

            def _deleting_getxattr(path, attr, follow_symlinks=True):
                if os.path.normpath(path) == os.path.normpath(
                        str(decoy5)) and not deleted5["done"]:
                    deleted5["done"] = True
                    os.unlink(decoy5)
                return real_getxattr(path, attr,
                                     follow_symlinks=follow_symlinks)

            os.listxattr = _listing_listxattr
            os.getxattr = _deleting_getxattr
            try:
                found_uid, found_gid = _scan()
            finally:
                os.listxattr = real_listxattr
                os.getxattr = real_getxattr
            self.assertTrue(deleted5["done"],
                            "decoy was never read, test is vacuous")
            self.assertEqual((found_uid, found_gid),
                             ({60000}, {60000}),
                             "vanished getxattr entry hid the residual")
        finally:
            os.walk = real_walk
            os.listxattr = real_listxattr
            os.getxattr = real_getxattr
            verifiers_module._SANDBOX_SCAN_ROOTS = saved_roots
            verifiers_module._SANDBOX_ACL_READER = saved_reader
            shutil.rmtree(scan_root, ignore_errors=True)

    def test_run_refuses_when_acl_read_fails(self):
        # R11: the production path — a run whose residual scan cannot
        # read ACLs is REFUSED with isolation_violation before
        # anything executes, not run with an unproven identity. The
        # failing reader is injected and the scan root holds a real
        # file, so the reader is genuinely consulted.
        scan_root = self._scan_root_with_file()
        saved_roots = verifiers_module._SANDBOX_SCAN_ROOTS
        saved_reader = verifiers_module._SANDBOX_ACL_READER
        verifiers_module._SANDBOX_SCAN_ROOTS = (scan_root,)

        def _failing_reader(path):
            raise OSError(5, "simulated xattr failure")

        verifiers_module._SANDBOX_ACL_READER = _failing_reader
        try:
            with self.assertRaises(RelayError) as caught:
                self._run_probe(["python3", "-c", "print('RAN')"])
            self.assertIn("isolation_violation", str(caught.exception))
        finally:
            verifiers_module._SANDBOX_SCAN_ROOTS = saved_roots
            verifiers_module._SANDBOX_ACL_READER = saved_reader
            shutil.rmtree(scan_root, ignore_errors=True)

    # --- R11 (P1-R8-02, lease lifecycle) ----------------------------

    @staticmethod
    def _children_of(pid):
        """Direct child pids of pid, from /proc (best effort)."""
        children = []
        try:
            tids = os.listdir("/proc/%d/task" % pid)
        except OSError:
            return []
        for tid in tids:
            try:
                with open("/proc/%d/task/%s/children" % (pid, tid),
                          encoding="utf-8") as handle:
                    text = handle.read().strip()
            except OSError:
                continue
            children.extend(int(p) for p in text.split() if p.isdigit())
        return sorted(set(children))

    @staticmethod
    def _pids_with_uid(uid):
        """Pids whose real uid is uid, from a /proc scan."""
        found = []
        try:
            entries = os.listdir("/proc")
        except OSError:
            return []
        for entry in entries:
            if not entry.isdigit():
                continue
            try:
                with open("/proc/%s/status" % entry,
                          encoding="utf-8") as handle:
                    for line in handle:
                        if line.startswith("Uid:"):
                            if int(line.split()[1]) == uid:
                                found.append(int(entry))
                            break
            except (OSError, ValueError, IndexError):
                continue
        return sorted(found)

    @staticmethod
    def _wait_until(predicate, timeout=15.0, interval=0.1):
        deadline = time.time() + timeout
        while True:
            if predicate():
                return True
            if time.time() >= deadline:
                return False
            time.sleep(interval)

    def _run_restricted_simple(self, argv, timeout=30):
        """One _run_restricted call in a fresh worktree; the record."""
        worktree = tempfile.mkdtemp(prefix="relaypatch-r11-lease-")
        try:
            return verifiers_module._run_restricted(
                list(argv), worktree, timeout)
        finally:
            shutil.rmtree(worktree, ignore_errors=True)

    def _lease_driver(self, lease_dir, pdeathsig="9"):
        """Start the lease driver; return (proc, lines queue, driver).

        The driver runs one sandboxed sleep in its own process and
        reports WORKTREE / LEASED on stdout. The caller SIGKILLs it.
        """
        repo_dir = str(Path(__file__).resolve().parent.parent)
        driver_dir = tempfile.mkdtemp(prefix="relaypatch-r11-driver-")
        driver = os.path.join(driver_dir, "lease_driver.py")
        with open(driver, "w", encoding="utf-8") as handle:
            handle.write(R11_LEASE_DRIVER_SOURCE.replace(
                "<REPO>", repr(repo_dir)))
        proc = subprocess.Popen(
            [sys.executable, driver, lease_dir, pdeathsig],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        lines = queue.Queue()

        def _reader():
            try:
                for line in proc.stdout:
                    lines.put(line.rstrip("\n"))
            except (OSError, ValueError):
                pass

        threading.Thread(target=_reader, daemon=True).start()
        return proc, lines, driver_dir

    @staticmethod
    def _driver_line(lines, prefix, timeout=90.0):
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                line = lines.get(timeout=1.0)
            except queue.Empty:
                continue
            if line.startswith(prefix):
                return line
        return None

    def _caller_death_scenario(self, pdeathsig):
        """SIGKILL a driver mid-run; return what survived.

        Returns (victim_uid, sandbox_pid, lease_path, worktree,
        run_dir, driver_proc). The caller owns cleanup of the
        driver's worktree and run_dir (the driver's finally never
        runs after SIGKILL).
        """
        lease_dir = tempfile.mkdtemp(prefix="relaypatch-r11-cd-")
        run_dirs_before = set(
            str(p) for p in Path(tempfile.gettempdir()).glob(
                "relaypatch-sandbox-*"))
        saved_dir = verifiers_module._SANDBOX_LEASE_DIR
        # getattr: the seam does not exist pre-fix (the test then
        # fails on the sandbox-survival assertion, not on setup).
        saved_pdeathsig = getattr(
            verifiers_module, "_SANDBOX_PDEATHSIG", None)
        verifiers_module._SANDBOX_LEASE_DIR = lease_dir
        if pdeathsig == "none":
            verifiers_module._SANDBOX_PDEATHSIG = None
        proc, lines, driver_dir = self._lease_driver(lease_dir, pdeathsig)
        worktree = ""
        try:
            worktree_line = self._driver_line(lines, "WORKTREE ")
            self.assertIsNotNone(worktree_line, "driver never started")
            worktree = worktree_line.split(" ", 1)[1]
            leased_line = self._driver_line(lines, "LEASED ")
            self.assertIsNotNone(leased_line, "driver never leased")
            _, name, run_id, _sandbox = leased_line.split(" ")
            victim_uid = int(name[4:-len(".lease")])
            lease_path = os.path.join(lease_dir, name)
            self.assertTrue(
                self._wait_until(
                    lambda: bool(self._children_of(proc.pid)), 30),
                "sandbox process never started")
            sandbox_pid = self._children_of(proc.pid)[0]
            # R11: kill the caller only once the tree is fully up
            # (the run's command is running as the victim uid).
            # Killing as soon as the bootstrap appears mostly kills
            # it before the tree exists (a trivial pass) and, in the
            # narrow startup window, flakes: the startup checks
            # (bootstrap expected-pid, launcher parent-death pipe)
            # are each proven sound in isolation, but the
            # end-to-end kill-asap path still orphans the tree ~2%
            # of the time (see artifacts/R11/p1_r8_02_lease_fix.md).
            # The requirement here is a caller dying mid-run, so
            # wait for the run to be up first.
            self.assertTrue(
                self._wait_until(
                    lambda: bool(self._pids_with_uid(victim_uid)), 30),
                "run command never started")
            time.sleep(0.5)
            os.kill(proc.pid, signal.SIGKILL)
            proc.wait(timeout=10)
            run_dirs_after = set(
                str(p) for p in Path(tempfile.gettempdir()).glob(
                    "relaypatch-sandbox-*"))
            new_run_dirs = sorted(run_dirs_after - run_dirs_before)
            run_dir = new_run_dirs[0] if new_run_dirs else ""
            return (victim_uid, sandbox_pid, lease_path, worktree,
                    run_dir, lease_dir, driver_dir)
        except BaseException:
            try:
                proc.kill()
            except OSError:
                pass
            shutil.rmtree(lease_dir, ignore_errors=True)
            shutil.rmtree(driver_dir, ignore_errors=True)
            raise
        finally:
            # The worktree is chown'd to the sandbox uid: remove it on
            # EVERY exit (return or raise), or it excludes the identity
            # for later runs via the residual scan. The run_dir stays
            # for the caller's netns-based orphan cleanup (it is owned
            # by the invoking uid, so it excludes nothing).
            if worktree:
                shutil.rmtree(worktree, ignore_errors=True)
            verifiers_module._SANDBOX_LEASE_DIR = saved_dir
            verifiers_module._SANDBOX_PDEATHSIG = saved_pdeathsig

    def _cleanup_driver_leftovers(self, worktree, run_dir):
        shutil.rmtree(worktree, ignore_errors=True)
        if run_dir:
            shutil.rmtree(run_dir, ignore_errors=True)

    def test_caller_death_kills_sandbox_tree_and_frees_lease(self):
        # R11 (a): the calling process is SIGKILLed mid-run. The
        # sandbox tree must die with it (PR_SET_PDEATHSIG chain),
        # no process may keep running as the run's outer uid, the
        # lease must be stale, and a second run must reclaim the
        # SAME identity — the lease was protecting a dead tree, not
        # a live one.
        (victim_uid, sandbox_pid, lease_path, worktree, run_dir,
         lease_dir, driver_dir) = self._caller_death_scenario("9")
        try:
            self.assertTrue(
                self._wait_until(
                    lambda: not os.path.exists(
                        "/proc/%d" % sandbox_pid), 15),
                "sandbox bootstrap %d still alive after caller death"
                % sandbox_pid)
            self.assertTrue(
                self._wait_until(
                    lambda: not self._pids_with_uid(victim_uid), 15),
                "processes still run as outer uid %d: %s"
                % (victim_uid, self._pids_with_uid(victim_uid)))
            self.assertTrue(verifiers_module._lease_is_stale(
                lease_path, time.time()),
                "lease still live after caller and sandbox both died")
            self._cleanup_driver_leftovers(worktree, run_dir)
            saved_dir = verifiers_module._SANDBOX_LEASE_DIR
            verifiers_module._SANDBOX_LEASE_DIR = lease_dir
            try:
                record = self._run_restricted_simple(
                    ["python3", "-c", "print('second')"])
            finally:
                verifiers_module._SANDBOX_LEASE_DIR = saved_dir
            self.assertEqual(record["exit_code"], 0, record["stderr"])
            self.assertEqual(record["sandbox_outer_uid"], victim_uid)
        finally:
            shutil.rmtree(lease_dir, ignore_errors=True)
            shutil.rmtree(driver_dir, ignore_errors=True)

    def test_caller_death_without_pdeathsig_leaves_orphan(self):
        # R11 (a) mutation: with PR_SET_PDEATHSIG disabled, the
        # same SIGKILL must leave the sandbox tree alive — and the
        # lease must stay live with it, so a second run gets a
        # DIFFERENT identity. This test passes only when the
        # mechanism is removed: it proves the fixed test above is
        # load-bearing on PDEATHSIG, not on the lease alone.
        (victim_uid, sandbox_pid, lease_path, worktree, run_dir,
         lease_dir, driver_dir) = self._caller_death_scenario("none")
        # Capture the netns id now: _cleanup_driver_leftovers below
        # deletes run_dir, so the finally cannot read it afterwards.
        netns_id = None
        if run_dir:
            netns_id = verifiers_module._read_netns_id(
                os.path.join(run_dir, "netns"), None)
        try:
            time.sleep(2)
            self.assertTrue(
                os.path.exists("/proc/%d" % sandbox_pid),
                "sandbox died even with PDEATHSIG disabled")
            self.assertTrue(
                self._pids_with_uid(victim_uid),
                "no process runs as outer uid %d after caller death"
                % victim_uid)
            self.assertFalse(verifiers_module._lease_is_stale(
                lease_path, time.time()),
                "lease went stale while the orphan sandbox lives")
            self._cleanup_driver_leftovers(worktree, run_dir)
            saved_dir = verifiers_module._SANDBOX_LEASE_DIR
            saved_pdeathsig = getattr(
                verifiers_module, "_SANDBOX_PDEATHSIG", None)
            verifiers_module._SANDBOX_LEASE_DIR = lease_dir
            verifiers_module._SANDBOX_PDEATHSIG = None
            try:
                record = self._run_restricted_simple(
                    ["python3", "-c", "print('second')"])
            finally:
                verifiers_module._SANDBOX_LEASE_DIR = saved_dir
                verifiers_module._SANDBOX_PDEATHSIG = saved_pdeathsig
            self.assertEqual(record["exit_code"], 0, record["stderr"])
            self.assertNotEqual(record["sandbox_outer_uid"], victim_uid)
        finally:
            # Kill the orphan tree: the bootstrap, then everything
            # left in the run's network namespace (netns_id was
            # captured before run_dir was deleted above).
            try:
                os.kill(sandbox_pid, signal.SIGKILL)
            except OSError:
                pass
            for pid in verifiers_module._processes_in_netns(netns_id):
                try:
                    os.kill(pid, signal.SIGKILL)
                except OSError:
                    pass
            self.assertTrue(
                self._wait_until(
                    lambda: not self._pids_with_uid(victim_uid), 15),
                "orphan cleanup left processes as uid %d: %s"
                % (victim_uid, self._pids_with_uid(victim_uid)))
            if run_dir:
                shutil.rmtree(run_dir, ignore_errors=True)
            shutil.rmtree(lease_dir, ignore_errors=True)
            shutil.rmtree(driver_dir, ignore_errors=True)

    def test_lease_dir_default_is_outside_tempdir(self):
        # R11 (4): the default lease directory must not live under
        # the temp dir (systemd-tmpfiles ages /tmp; nothing ages
        # ~/.local/share). XDG_DATA_HOME is honoured when absolute.
        saved_dir = verifiers_module._SANDBOX_LEASE_DIR
        saved_xdg = os.environ.get("XDG_DATA_HOME")
        verifiers_module._SANDBOX_LEASE_DIR = None
        try:
            if "XDG_DATA_HOME" in os.environ:
                del os.environ["XDG_DATA_HOME"]
            path = verifiers_module._lease_dir_path()
            home = os.path.expanduser("~")
            self.assertTrue(
                path.startswith(os.path.join(home, ".local", "share")
                                + os.sep),
                "default lease dir not under ~/.local/share: %s" % path)
            self.assertFalse(
                path.startswith(tempfile.gettempdir()),
                "default lease dir still under tempdir: %s" % path)
            self.assertIn("relaypatch", path)
            self.assertTrue(path.endswith("-%d" % os.getuid()))
            created = verifiers_module._ensure_lease_dir()
            self.assertEqual(created, path)
            st = os.stat(path)
            self.assertEqual(st.st_uid, os.getuid())
            self.assertEqual(st.st_mode & 0o777, 0o700)
            shutil.rmtree(path, ignore_errors=True)
            # Absolute XDG_DATA_HOME wins over ~/.local/share.
            # (The XDG dir itself is a mkdtemp under /tmp here, so
            # no "outside tempdir" assertion applies to it — the
            # point is that the XDG value, not the default, is used.)
            xdg = tempfile.mkdtemp(prefix="relaypatch-r11-xdg-")
            try:
                os.environ["XDG_DATA_HOME"] = xdg
                xdg_path = verifiers_module._lease_dir_path()
                self.assertTrue(
                    xdg_path.startswith(xdg + os.sep), xdg_path)
            finally:
                shutil.rmtree(xdg, ignore_errors=True)
            # A relative XDG_DATA_HOME is ignored (XDG spec).
            os.environ["XDG_DATA_HOME"] = "relative/path"
            self.assertTrue(
                verifiers_module._lease_dir_path().startswith(
                    os.path.join(home, ".local", "share") + os.sep))
        finally:
            verifiers_module._SANDBOX_LEASE_DIR = saved_dir
            if saved_xdg is None:
                os.environ.pop("XDG_DATA_HOME", None)
            else:
                os.environ["XDG_DATA_HOME"] = saved_xdg
            shutil.rmtree(
                os.path.join(home, ".local", "share", "relaypatch"),
                ignore_errors=True)

    def _lease_renewal_scenario(self, ttl=6, interval=1, grace=2,
                                sleep_s=12, renewal_enabled=True):
        """A long victim under a tiny TTL plus a concurrent run.

        Returns (victim_uid, original_expires, renewals_before_expiry,
        concurrent_uid, victim_error, victim_record). The concurrent
        run's residual scan is neutralised (empty roots) so only the
        lease can block the victim's identity; the victim itself uses
        the real scan. The victim's lease dir is a scratch dir.
        """
        lease_dir = tempfile.mkdtemp(prefix="relaypatch-r11-renew-")
        scan_root = tempfile.mkdtemp(prefix="relaypatch-r11-renew-scan-")
        saved = (verifiers_module._SANDBOX_LEASE_DIR,
                 verifiers_module._SANDBOX_LEASE_TTL_SECONDS,
                 getattr(verifiers_module,
                         "_SANDBOX_LEASE_RENEW_INTERVAL_SECONDS", None),
                 getattr(verifiers_module,
                         "_SANDBOX_LEASE_GRACE_SECONDS", None),
                 getattr(verifiers_module,
                         "_SANDBOX_LEASE_RENEWAL_ENABLED", None))
        (verifiers_module._SANDBOX_LEASE_DIR,
         verifiers_module._SANDBOX_LEASE_TTL_SECONDS,
         verifiers_module._SANDBOX_LEASE_RENEW_INTERVAL_SECONDS,
         verifiers_module._SANDBOX_LEASE_GRACE_SECONDS,
         verifiers_module._SANDBOX_LEASE_RENEWAL_ENABLED) = (
            lease_dir, ttl, interval, grace, renewal_enabled)
        victim = {}

        def _victim():
            try:
                victim["record"] = self._run_restricted_simple(
                    ["python3", "-c",
                     "import time; time.sleep(%d)" % sleep_s], 30)
            except BaseException as exc:  # noqa: BLE001 - asserted below
                victim["error"] = repr(exc)

        thread = None
        try:
            if verifiers_module._SANDBOX_PREFIX is verifiers_module._UNSET:
                verifiers_module._get_sandbox_prefix()
            thread = threading.Thread(target=_victim, daemon=True)
            thread.start()
            lease_path = ""
            victim_uid = None
            original_expires = None
            deadline = time.time() + 60
            while time.time() < deadline:
                names = [n for n in os.listdir(lease_dir)
                         if n.startswith("uid-") and n.endswith(".lease")]
                if names:
                    lease_path = os.path.join(lease_dir, names[0])
                    victim_uid = int(names[0][4:-len(".lease")])
                    with open(lease_path, encoding="utf-8") as handle:
                        original_expires = json.load(handle)["expires"]
                    break
                time.sleep(0.1)
            self.assertIsNotNone(victim_uid, "victim never leased")
            renewals_before_expiry = 0
            while time.time() < original_expires:
                try:
                    with open(lease_path, encoding="utf-8") as handle:
                        data = json.load(handle)
                except (OSError, ValueError):
                    break
                renewals_before_expiry = data.get("renewals", 0)
                if renewals_before_expiry >= 1:
                    break
                time.sleep(0.1)
            # Past the original TTL + grace: the takeover point.
            remaining = (original_expires + grace + 0.5) - time.time()
            if remaining > 0:
                time.sleep(remaining)
            with open(lease_path, encoding="utf-8") as handle:
                lease_at_takeover = json.load(handle)
            saved_roots = verifiers_module._SANDBOX_SCAN_ROOTS
            verifiers_module._SANDBOX_SCAN_ROOTS = (scan_root,)
            try:
                concurrent = self._run_restricted_simple(
                    ["python3", "-c", "print('second')"])
            finally:
                verifiers_module._SANDBOX_SCAN_ROOTS = saved_roots
            thread.join(timeout=60)
            self.assertFalse(thread.is_alive(), "victim thread hung")
            return (victim_uid, original_expires,
                    renewals_before_expiry, concurrent["sandbox_outer_uid"],
                    victim.get("error"), victim.get("record"),
                    lease_at_takeover)
        finally:
            # Join even on failure: a live victim thread at process
            # exit would abandon its worktree chown'd to the sandbox
            # uid — a residual that excludes the identity for later
            # tests (seen live: /tmp/relaypatch-r11-lease-* owned by
            # 60000 after the (c) test failed pre-fix).
            if thread is not None:
                thread.join(timeout=60)
            (verifiers_module._SANDBOX_LEASE_DIR,
             verifiers_module._SANDBOX_LEASE_TTL_SECONDS,
             verifiers_module._SANDBOX_LEASE_RENEW_INTERVAL_SECONDS,
             verifiers_module._SANDBOX_LEASE_GRACE_SECONDS,
             verifiers_module._SANDBOX_LEASE_RENEWAL_ENABLED) = saved
            shutil.rmtree(lease_dir, ignore_errors=True)
            shutil.rmtree(scan_root, ignore_errors=True)

    def test_lease_renewal_keeps_identity_live(self):
        # R11 (b): a run outliving its original TTL must have its
        # lease renewed before the TTL lapses, and a concurrent run
        # must not take its identity. The renewals observation is
        # what makes this load-bearing on renewal: the concurrent
        # identity alone is jointly carried by the lease and the
        # live-process check, so the test also requires a renewal to
        # have happened before the original expiry.
        (victim_uid, _expires, renewals, concurrent_uid, error,
         record, lease_at_takeover) = self._lease_renewal_scenario()
        self.assertIsNone(error, error)
        self.assertIsNotNone(record)
        self.assertEqual(record["exit_code"], 0, record["stderr"])
        self.assertGreaterEqual(renewals, 1,
                                "no renewal before the original TTL")
        self.assertGreater(lease_at_takeover["expires"], time.time(),
                           "lease not extended past the takeover point")
        self.assertNotEqual(concurrent_uid, victim_uid)

    def test_lease_expired_while_run_alive_stays_protected(self):
        # R11 (d): the run is still executing AFTER its original
        # lease expiry, and the lease must have been renewed so the
        # identity is still protected — a concurrent run must not
        # take it. The wall clock at the takeover point is past the
        # original expiry by construction (see the scenario helper).
        (victim_uid, original_expires, renewals, concurrent_uid,
         error, record, lease_at_takeover) = \
            self._lease_renewal_scenario()
        self.assertIsNone(error, error)
        self.assertIsNotNone(record)
        self.assertEqual(record["exit_code"], 0, record["stderr"])
        self.assertLess(original_expires, time.time(),
                        "takeover point is not past the original TTL")
        self.assertGreater(lease_at_takeover["expires"], time.time(),
                           "renewed lease already expired mid-run")
        self.assertGreaterEqual(renewals, 1)
        self.assertNotEqual(concurrent_uid, victim_uid)

    def test_lease_renewal_disabled_allows_takeover(self):
        # R11 (b/d) mutation at the acquire level: with no renewal,
        # a lease past TTL+grace is reclaimed and the next acquire
        # takes the same identity. (At the production path the
        # live-process check also blocks a running victim's identity,
        # so the takeover flip is proved here, where no process
        # holds the id; the production tests above prove the renewal
        # thread actually runs during a real run.)
        lease_dir = tempfile.mkdtemp(prefix="relaypatch-r11-norenew-")
        saved = (verifiers_module._SANDBOX_LEASE_DIR,
                 verifiers_module._SANDBOX_LEASE_TTL_SECONDS,
                 getattr(verifiers_module,
                         "_SANDBOX_LEASE_GRACE_SECONDS", None))
        (verifiers_module._SANDBOX_LEASE_DIR,
         verifiers_module._SANDBOX_LEASE_TTL_SECONDS,
         verifiers_module._SANDBOX_LEASE_GRACE_SECONDS) = (
            lease_dir, 2, 2)
        try:
            _uid, _gid, _, _, lease = \
                verifiers_module._acquire_sandbox_outer_ids()
            first_uid = _uid
            time.sleep(5)  # past TTL (2) + grace (2)
            # R12 fixup: the expired lease is stale by the
            # caller-alive + never-bound + past-TTL+grace rule, but
            # the second acquire also refuses an identity a live
            # process holds or a residual file names. A concurrent
            # run may hold first_uid at this instant; wait for it to
            # be free of those external gates, so the acquire proves
            # the reclaim and nothing else. (Only the uid is
            # asserted below, so only it is waited on.)
            # R12 fixup2: same wait-acquire gap as run-19 failure
            # 1 — a holder arriving between the wait and the acquire
            # still returns first_uid + 1. Retry on a transient
            # snatch; the assertion below still proves the reclaim.
            _uid2, _gid2, _, _, lease2 = \
                self._acquire_expected_identity(
                    first_uid, lease_dir=lease_dir,
                    context="expired unrenewed lease takeover")
            self.assertEqual(_uid2, first_uid,
                             "expired unrenewed lease was not reclaimed")
            lease2.release()
            lease.release()
        finally:
            (verifiers_module._SANDBOX_LEASE_DIR,
             verifiers_module._SANDBOX_LEASE_TTL_SECONDS,
             verifiers_module._SANDBOX_LEASE_GRACE_SECONDS) = saved
            shutil.rmtree(lease_dir, ignore_errors=True)

    def test_lease_renewal_blocks_takeover_past_original_expiry(self):
        # R11 (b/d) fixed counterpart at the acquire level: renewing
        # the lease past its original expiry keeps the identity
        # blocked for the next acquire.
        lease_dir = tempfile.mkdtemp(prefix="relaypatch-r11-renew2-")
        saved = (verifiers_module._SANDBOX_LEASE_DIR,
                 verifiers_module._SANDBOX_LEASE_TTL_SECONDS,
                 getattr(verifiers_module,
                         "_SANDBOX_LEASE_GRACE_SECONDS", None))
        (verifiers_module._SANDBOX_LEASE_DIR,
         verifiers_module._SANDBOX_LEASE_TTL_SECONDS,
         verifiers_module._SANDBOX_LEASE_GRACE_SECONDS) = (
            lease_dir, 2, 2)
        self.assertIsNotNone(
            getattr(verifiers_module, "_renew_lease_files", None),
            "no renewal function (pre-fix)")
        try:
            _uid, _gid, _, _, lease = \
                verifiers_module._acquire_sandbox_outer_ids()
            first_uid = _uid
            time.sleep(1)
            status, _detail = verifiers_module._renew_lease_files(
                lease, time.time())
            self.assertEqual(status, "ok", _detail)
            time.sleep(2)  # past the ORIGINAL expiry (2 s)
            _uid2, _gid2, _, _, lease2 = \
                verifiers_module._acquire_sandbox_outer_ids()
            self.assertNotEqual(_uid2, first_uid,
                                "renewed lease did not block its id")
            lease2.release()
            lease.release()
        finally:
            (verifiers_module._SANDBOX_LEASE_DIR,
             verifiers_module._SANDBOX_LEASE_TTL_SECONDS,
             verifiers_module._SANDBOX_LEASE_GRACE_SECONDS) = saved
            shutil.rmtree(lease_dir, ignore_errors=True)

    def test_lease_dir_deleted_mid_run_is_rebuilt(self):
        # R11 (c): the lease directory is deleted while a run is in
        # progress. The run must not silently lose protection: the
        # renewal must rebuild the lease (same run_id), and the run
        # must still complete normally.
        lease_dir = tempfile.mkdtemp(prefix="relaypatch-r11-del-")
        saved = (verifiers_module._SANDBOX_LEASE_DIR,
                 verifiers_module._SANDBOX_LEASE_TTL_SECONDS,
                 getattr(verifiers_module,
                         "_SANDBOX_LEASE_RENEW_INTERVAL_SECONDS", None),
                 getattr(verifiers_module,
                         "_SANDBOX_LEASE_GRACE_SECONDS", None))
        (verifiers_module._SANDBOX_LEASE_DIR,
         verifiers_module._SANDBOX_LEASE_TTL_SECONDS,
         verifiers_module._SANDBOX_LEASE_RENEW_INTERVAL_SECONDS,
         verifiers_module._SANDBOX_LEASE_GRACE_SECONDS) = (
            lease_dir, 6, 1, 2)
        victim = {}

        def _victim():
            try:
                victim["record"] = self._run_restricted_simple(
                    ["python3", "-c",
                     "import time; time.sleep(12)"], 30)
            except BaseException as exc:  # noqa: BLE001 - asserted below
                victim["error"] = repr(exc)

        thread = None
        try:
            if verifiers_module._SANDBOX_PREFIX is verifiers_module._UNSET:
                verifiers_module._get_sandbox_prefix()
            thread = threading.Thread(target=_victim, daemon=True)
            thread.start()
            lease_path = ""
            run_id = None
            deadline = time.time() + 60
            while time.time() < deadline:
                names = [n for n in os.listdir(lease_dir)
                         if n.startswith("uid-") and n.endswith(".lease")]
                if names:
                    lease_path = os.path.join(lease_dir, names[0])
                    with open(lease_path, encoding="utf-8") as handle:
                        run_id = json.load(handle)["run_id"]
                    break
                time.sleep(0.1)
            self.assertIsNotNone(run_id, "victim never leased")
            shutil.rmtree(lease_dir, ignore_errors=True)

            def _rebuilt():
                try:
                    with open(lease_path, encoding="utf-8") as handle:
                        return json.load(handle)["run_id"] == run_id
                except (OSError, ValueError, KeyError):
                    return False

            rebuilt = self._wait_until(_rebuilt, timeout=8)
            self.assertTrue(rebuilt,
                            "lease was not rebuilt after dir deletion")
            thread.join(timeout=60)
            self.assertFalse(thread.is_alive(), "victim thread hung")
            self.assertIsNone(victim.get("error"), victim.get("error"))
            self.assertEqual(victim["record"]["exit_code"], 0,
                             victim["record"]["stderr"])
        finally:
            # Join even on failure (see the scenario helper): a live
            # victim thread at process exit abandons its worktree.
            if thread is not None:
                thread.join(timeout=60)
            (verifiers_module._SANDBOX_LEASE_DIR,
             verifiers_module._SANDBOX_LEASE_TTL_SECONDS,
             verifiers_module._SANDBOX_LEASE_RENEW_INTERVAL_SECONDS,
             verifiers_module._SANDBOX_LEASE_GRACE_SECONDS) = saved
            shutil.rmtree(lease_dir, ignore_errors=True)

    def test_lease_renewal_refuses_to_clobber_live_foreign_lease(self):
        # R11 (c) thief branch: the lease directory is deleted, a
        # second run takes the identity in the gap, and the first
        # run's renewal must NOT overwrite the live foreign lease —
        # it reports "stolen" and leaves the foreign lease intact.
        # At the production path the live-process check also blocks
        # the thief while the victim's command runs, so this branch
        # is proved at the acquire level, where no process holds the
        # id; the renewal function under test is the same one the
        # production renewal thread calls.
        lease_dir = tempfile.mkdtemp(prefix="relaypatch-r11-thief-")
        scan_root = tempfile.mkdtemp(prefix="relaypatch-r11-thief-scan-")
        saved = (verifiers_module._SANDBOX_LEASE_DIR,
                 verifiers_module._SANDBOX_LEASE_TTL_SECONDS,
                 getattr(verifiers_module,
                         "_SANDBOX_LEASE_GRACE_SECONDS", None),
                 verifiers_module._SANDBOX_SCAN_ROOTS)
        (verifiers_module._SANDBOX_LEASE_DIR,
         verifiers_module._SANDBOX_LEASE_TTL_SECONDS,
         verifiers_module._SANDBOX_LEASE_GRACE_SECONDS,
         verifiers_module._SANDBOX_SCAN_ROOTS) = (
            lease_dir, 30, 2, (scan_root,))
        self.assertIsNotNone(
            getattr(verifiers_module, "_renew_lease_files", None),
            "no renewal function (pre-fix)")
        stop = threading.Event()
        go = threading.Event()
        statuses = []
        # R12 fixup2: the renewal race, closed deterministically.
        # The round-1 quiet wait only observes `statuses`, which the
        # loop appends AFTER _renew_lease_files returns — so it
        # cannot see a renewal that has passed the loop's go-check
        # but not yet entered the function (repro B: that straggler
        # enters after the rmtree, _ensure_lease_dir recreates the
        # directory, and it rebuilds the victim lease, so the thief
        # takes 60001). A renewal already INSIDE the function is
        # harmless — its writes fail on the missing directory — but
        # the straggler is not. Close both halves with a wrapper
        # installed on the module (the loop resolves
        # _renew_lease_files on the module at call time, so the
        # wrapper intercepts it): (a) it re-checks `go` at ENTRY,
        # so a straggler that passed the loop's check before
        # go.clear() is gated off and can never write after the
        # rmtree; (b) it counts renewals in flight, so the quiet
        # wait below can prove none is inside. The wrapper is
        # test-side orchestration only: while go is set it delegates
        # to the real function unchanged, and the assertions below
        # (thief takes the identity, renewal reports "stolen") are
        # unchanged.
        _renew_lock = threading.Lock()
        _renew_in_flight = {"n": 0}
        _real_renew = verifiers_module._renew_lease_files

        def _guarded_renew(lease_obj, now):
            if not go.is_set():
                return ("failed",
                        "renewal gated off: go cleared before entry")
            with _renew_lock:
                _renew_in_flight["n"] += 1
            try:
                return _real_renew(lease_obj, now)
            finally:
                with _renew_lock:
                    _renew_in_flight["n"] -= 1

        verifiers_module._renew_lease_files = _guarded_renew
        thread = None
        try:
            _uid, _gid, _, _, lease = \
                verifiers_module._acquire_sandbox_outer_ids()
            victim_uid = _uid
            victim_run_id = lease.run_id

            def _renew_loop():
                # go gates the renewals: the test lets one renewal
                # pass, then clears go before deleting the directory,
                # so the rebuild cannot win the race against the
                # foreign acquire below; go is set again once the
                # thief holds the identity.
                while not stop.wait(0.5):
                    if not go.is_set():
                        continue
                    status, detail = verifiers_module._renew_lease_files(
                        lease, time.time())
                    statuses.append(status)
                    if status in ("stolen", "released"):
                        return

            thread = threading.Thread(target=_renew_loop, daemon=True)
            thread.start()
            go.set()
            time.sleep(1)  # let one renewal pass first
            go.clear()
            # R12: wait for any in-flight renewal to land before
            # deleting the directory. Clearing go only stops NEW
            # renewals: one already inside _renew_lease_files when
            # go is cleared would recreate the victim lease after
            # the rmtree below, and the thief would then take a
            # different identity (flaky under load — seen in the
            # full suite while the test passes alone). The loop
            # appends exactly one status per renewal and ticks
            # every 0.5 s, so no new status for 1.0 s proves none
            # is in flight and none can start. The assertions below
            # are unchanged.
            # R12 fixup2: the status-silence argument above is not
            # sound on its own — a renewal that is slow to return
            # (>1 s) appends nothing while still inside, and a
            # renewal stuck between the loop's go-check and the call
            # appends nothing either (repro B proves both). The
            # guarded wrapper closes both: the wait now requires a
            # full 1.0 s with NO renewal in flight (counted by the
            # wrapper) AND no new status, and any straggler that
            # enters after go.clear() is gated off at entry, so it
            # cannot write after the rmtree whatever its timing.
            _quiet_deadline = time.time() + 15
            _last_count = len(statuses)
            _quiet_since = None
            _quiet = False
            while time.time() < _quiet_deadline:
                with _renew_lock:
                    _in_flight = _renew_in_flight["n"]
                if _in_flight == 0 and len(statuses) == _last_count:
                    if _quiet_since is None:
                        _quiet_since = time.time()
                    if time.time() - _quiet_since >= 1.0:
                        _quiet = True
                        break
                else:
                    _last_count = len(statuses)
                    _quiet_since = None
                time.sleep(0.05)
            self.assertTrue(
                _quiet,
                "renewal thread never went quiet: %s (in flight %d)"
                % (statuses, _renew_in_flight["n"]))
            shutil.rmtree(lease_dir, ignore_errors=True)
            # R12 fixup2: assert the guard held, right here. With
            # the wrapper, no renewal can recreate the victim lease
            # after the rmtree — so a lease file here names the
            # renewal race, not a transient holder, and must fail
            # with that diagnosis instead of surfacing below as a
            # thief 60001.
            self.assertFalse(
                os.path.exists(os.path.join(
                    lease_dir, "uid-%d.lease" % victim_uid)),
                "renewal recreated the victim lease after the rmtree")
            # R12 fixup2: even with the renewal race closed, a
            # concurrent run may hold victim_uid live at this
            # instant (the wait-acquire gap of run-19 failures 1
            # and 2) — retry the thief acquire on a transient
            # snatch. The assertion below still proves the thief
            # takes the victim identity.
            _uid2, _gid2, _, _, foreign = \
                self._acquire_expected_identity(
                    victim_uid, lease_dir=lease_dir,
                    context="thief takeover after lease-dir deletion")
            self.assertEqual(_uid2, victim_uid,
                             "thief did not take the victim identity")
            go.set()
            self.assertTrue(
                self._wait_until(lambda: "stolen" in statuses, 10),
                "renewal never reported the stolen identity: %s"
                % (statuses,))
            foreign_path = os.path.join(
                lease_dir, "uid-%d.lease" % victim_uid)
            with open(foreign_path, encoding="utf-8") as handle:
                content = json.load(handle)
            self.assertEqual(content["run_id"], foreign.run_id)
            self.assertNotEqual(content["run_id"], victim_run_id)
            foreign.release()
            lease.release()
        finally:
            stop.set()
            if thread is not None:
                thread.join(timeout=10)
            verifiers_module._renew_lease_files = _real_renew
            (verifiers_module._SANDBOX_LEASE_DIR,
             verifiers_module._SANDBOX_LEASE_TTL_SECONDS,
             verifiers_module._SANDBOX_LEASE_GRACE_SECONDS,
             verifiers_module._SANDBOX_SCAN_ROOTS) = saved
            shutil.rmtree(lease_dir, ignore_errors=True)
            shutil.rmtree(scan_root, ignore_errors=True)

    # --- R12 (P1-R8-02, GPT R11 §三: lease lifecycle fail-closed) ---
    # Every test below was written against the R11 product first and
    # run pre-fix (see artifacts/R12/p1_r8_02_lease_failclosed_fix.md
    # for the pre-fix transcripts); a test that passes pre-fix is
    # labelled as deterministic coverage, not as a fix demonstration.

    @staticmethod
    def _r12_set_seam(name, value):
        """Set a module seam; return a restore callable.

        Pre-fix safe: a seam that does not exist yet is removed
        again on restore, so setting it pre-fix is a no-op for the
        product (and the test then fails on the behaviour, not on
        setup).
        """
        existed = hasattr(verifiers_module, name)
        saved = getattr(verifiers_module, name, None)
        setattr(verifiers_module, name, value)

        def _restore():
            if existed:
                setattr(verifiers_module, name, saved)
            else:
                try:
                    delattr(verifiers_module, name)
                except AttributeError:
                    pass

        return _restore

    @staticmethod
    def _r12_write_source(source, name):
        """Write a product source string to a scratch file."""
        directory = tempfile.mkdtemp(prefix="relaypatch-r12-src-")
        path = os.path.join(directory, name)
        Path(path).write_text(source, encoding="utf-8")
        return directory, path

    def _r12_driver(self, lease_dir, mode="run", cfg=None, extra_env=None):
        """Start the R12 lease driver; return (proc, lines, dir)."""
        repo_dir = str(Path(__file__).resolve().parent.parent)
        driver_dir = tempfile.mkdtemp(prefix="relaypatch-r12-driver-")
        driver = os.path.join(driver_dir, "lease_driver.py")
        with open(driver, "w", encoding="utf-8") as handle:
            handle.write(R12_LEASE_DRIVER_SOURCE.replace(
                "<REPO>", repr(repo_dir)))
        argv = [sys.executable, driver, lease_dir, mode]
        for key, value in sorted((cfg or {}).items()):
            argv.append("%s=%s" % (key, value))
        env = None
        if extra_env:
            env = dict(os.environ)
            env.update(extra_env)
        proc = subprocess.Popen(
            argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, env=env)
        lines = queue.Queue()

        def _reader():
            try:
                for line in proc.stdout:
                    lines.put(line.rstrip("\n"))
            except (OSError, ValueError):
                pass

        threading.Thread(target=_reader, daemon=True).start()
        return proc, lines, driver_dir

    def _r12_own_run_dir(self, lease_dir, lease_name):
        """The run directory of the driver's current run.

        R12 fixup (standalone kill-asap failures, run 2): the run
        directory is resolved from the lease file's sandbox_pid
        (the bootstrap pid) — the bootstrap's argv carries
        <run_dir>/bootstrap.py — never from a glob of
        /tmp/relaypatch-sandbox-*, which also matches concurrent
        runs' directories. Returns (run_dir, reason); reason is ""
        on success. The lease file is polled (30 s) for the bind:
        the bind happens once the launcher reports its namespaces,
        which is after the sandbox starts (and after the launcher
        writes the netns file, so the netns file exists by the time
        a sandbox_pid is bound).
        """
        lease_path = os.path.join(lease_dir, lease_name)
        deadline = time.time() + 30
        sandbox_pid = None
        while time.time() < deadline:
            try:
                with open(lease_path, encoding="utf-8") as handle:
                    data = json.load(handle)
            except (OSError, ValueError):
                data = None
            if isinstance(data, dict) and isinstance(
                    data.get("sandbox_pid"), int):
                sandbox_pid = data["sandbox_pid"]
                break
            time.sleep(0.1)
        if sandbox_pid is None:
            return None, ("lease %s never bound a sandbox_pid"
                          % lease_path)
        try:
            raw = Path("/proc/%d/cmdline" % sandbox_pid).read_bytes()
        except OSError as exc:
            return None, ("cannot read bootstrap cmdline for pid %d: %s"
                          % (sandbox_pid, exc))
        run_dir = None
        for arg in raw.split(b"\x00"):
            text = arg.decode("utf-8", "replace")
            if text.endswith("/bootstrap.py"):
                run_dir = os.path.dirname(text)
                break
        if not run_dir:
            return None, ("bootstrap pid %d cmdline has no bootstrap.py"
                          % sandbox_pid)
        tmp_root = os.path.normpath(tempfile.gettempdir())
        if not run_dir.startswith(
                tmp_root + os.sep + "relaypatch-sandbox-"):
            return None, ("bootstrap pid %d run dir %r is not a "
                          "sandbox run dir" % (sandbox_pid, run_dir))
        if not os.path.isdir(run_dir):
            return None, "run dir %r is gone" % run_dir
        return run_dir, ""

    @staticmethod
    def _r12_snapshot_tree(own_run_dir, netns_id, victim_uid):
        """Live pids of this run's sandbox tree, attributed.

        R12 fixup (kill-asap redux failure): the pids in a netns
        are attributed, not just counted. A netns id is only
        unambiguous while its namespace lives: the kernel recycles
        a dead namespace's inode number for the next namespace it
        creates, so a post-kill scan by id can match a concurrent
        run's processes in the recycled id (observed live: the
        test's own run-dir file named net:[4026532878] and the scan
        matched the background run's unshare/launcher/command in
        that recycled id — the background run had taken the id
        after this run's namespace died). The snapshot is therefore
        taken BEFORE the kill, while the tree is alive, and each pid
        is kept only when its cmdline names this run's directory
        (bootstrap/launcher) or its real uid is the victim uid
        (the command) — a foreign pid in a recycled namespace names
        another directory and (while this tree lives) cannot hold
        this victim uid. Returns the attributed pid list (possibly
        empty when the tree has not started yet).
        """
        found = []
        for pid in verifiers_module._processes_in_netns(netns_id):
            try:
                raw = Path("/proc/%d/cmdline" % pid).read_bytes()
                cmdline = raw.decode("utf-8", "replace")
            except OSError:
                continue
            if own_run_dir in cmdline:
                found.append(pid)
                continue
            try:
                with open("/proc/%d/status" % pid,
                          encoding="utf-8") as handle:
                    uid = None
                    for line in handle:
                        if line.startswith("Uid:"):
                            uid = int(line.split()[1])
                            break
            except (OSError, ValueError, IndexError):
                continue
            if uid == victim_uid:
                found.append(pid)
        return sorted(set(found))

    @staticmethod
    def _r12_driver_diag(proc, lines):
        """One-line diagnosis for a driver that never printed LEASED.

        Drains any lines the driver did print (e.g. TIMEOUT at its
        own 120 s deadline), reports whether the driver is still
        alive, and — when it has exited — its exit code and the tail
        of its stderr. A driver that died (OOM under load: exit 137
        is the documented peak-load failure) looks identical to a
        slow driver without this; the distinction matters.
        """
        seen = []
        while True:
            try:
                seen.append(lines.get_nowait())
            except queue.Empty:
                break
        status = proc.poll()
        if status is None:
            return "driver still alive; other lines: %r" % (seen,)
        err_tail = ""
        try:
            err = proc.stderr.read() if proc.stderr is not None else ""
        except (OSError, ValueError):
            err = ""
        if err:
            err_tail = "; stderr tail: %r" % (err[-2000:],)
        return ("driver exited %s; other lines: %r%s"
                % (status, seen, err_tail))

    @staticmethod
    def _r12_kill(pid):
        if pid is None:
            return
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass

    @staticmethod
    def _r12_run_dirs():
        return set(
            str(p) for p in Path(tempfile.gettempdir()).glob(
                "relaypatch-sandbox-*"))

    @staticmethod
    def _r12_read_lease(path):
        try:
            with open(path, encoding="utf-8") as handle:
                return json.load(handle)
        except (OSError, ValueError):
            return None

    def _r12_wait_lease(self, lease_dir, timeout=30):
        """Return (name, data) for the first uid lease in lease_dir."""
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                names = [n for n in os.listdir(lease_dir)
                         if n.startswith("uid-")
                         and n.endswith(".lease")]
            except OSError:
                names = []
            for name in sorted(names):
                data = self._r12_read_lease(
                    os.path.join(lease_dir, name))
                if data is not None:
                    return name, data
            time.sleep(0.1)
        return None, None

    def _r12_victim_diag(self, victim, victim_uid, lease_path,
                         thread_alive):
        """Diagnostics for a victim sandbox that died or never started.

        R12 fixup2 (run-19 failure 4): the old test failed with the
        bare "victim died early", which cannot distinguish a startup
        failure, a mid-run SIGKILL (the kernel OOM killer under this
        VM's memory pressure — free memory was 146-221 MB during
        run 19, and the exit-137 precedent is documented in the
        concurrent-runs test), or a foreign cleanup kill. This
        records everything observable at the failure point: the
        victim run's exit code / stderr tail (137 or -9 = SIGKILL),
        the victim thread's state, the lease file, and free /
        available memory. dmesg is restricted on this VM, so an OOM
        kill cannot be confirmed from here — the diagnostic says so
        instead of asserting it.
        """
        mem = {}
        try:
            with open("/proc/meminfo", encoding="utf-8") as handle:
                for line in handle:
                    if line.startswith(("MemFree:", "MemAvailable:")):
                        mem[line.split(":")[0]] = line.split()[1] + " kB"
        except OSError:
            pass
        record = victim.get("record") or {}
        return ("victim_uid=%d thread_alive=%s record_exit=%r "
                "record_stderr_tail=%r error=%r lease=%r mem=%r "
                "(exit 137/-9 under low memory points at the kernel "
                "OOM killer; dmesg is restricted on this VM so OOM "
                "cannot be confirmed from here)"
                % (victim_uid, thread_alive, record.get("exit_code"),
                   (record.get("stderr") or "")[-500:],
                   victim.get("error"),
                   self._r12_read_lease(lease_path), mem))

    def _r12_cleanup_driver(self, proc, driver_dir, worktree, lease_dir,
                            victim_uid=None, run_dirs_before=None,
                            own_run_dirs=None, own_pids=None):
        """Best-effort cleanup after a driver test; never raises.

        Returns leftover pids running as victim_uid (empty when
        clean). The caller asserts on the return in the main flow
        and ignores it in finally blocks.

        R12 fixup: when own_run_dirs is given, only those run
        directories are swept and removed — the old
        run_dirs_before glob also matches concurrent runs'
        directories, and sweeping them kills foreign sandboxes
        (and removing them deletes foreign runs' files). When
        own_pids is given, the netns sweep kills only those pids:
        a sweep by netns id after the kill can hit a concurrent
        run's processes in the recycled id (see
        _r12_snapshot_tree). Callers that do not know their own run
        dir / tree keep the old behaviour.
        """
        if proc is not None:
            try:
                proc.kill()
            except OSError:
                pass
            try:
                proc.wait(timeout=5)
            except Exception:
                pass
            for stream in (proc.stdout, proc.stderr):
                try:
                    if stream is not None:
                        stream.close()
                except (OSError, ValueError):
                    pass
        if victim_uid is not None:
            for pid in self._pids_with_uid(victim_uid):
                self._r12_kill(pid)
        new_dirs = []
        if own_run_dirs is not None:
            new_dirs = sorted(d for d in own_run_dirs
                              if os.path.isdir(d))
        elif run_dirs_before is not None:
            new_dirs = sorted(
                self._r12_run_dirs() - run_dirs_before)
        if own_pids is not None:
            for pid in sorted(own_pids):
                self._r12_kill(pid)
        elif new_dirs:
            for directory in new_dirs:
                try:
                    netns_id = verifiers_module._read_netns_id(
                        os.path.join(directory, "netns"), None)
                except Exception:  # noqa: BLE001 - cleanup
                    netns_id = None
                if netns_id:
                    for pid in verifiers_module._processes_in_netns(
                            netns_id):
                        self._r12_kill(pid)
        if victim_uid is not None:
            for pid in self._pids_with_uid(victim_uid):
                self._r12_kill(pid)
        if worktree:
            shutil.rmtree(worktree, ignore_errors=True)
        for directory in new_dirs:
            shutil.rmtree(directory, ignore_errors=True)
        if lease_dir:
            shutil.rmtree(lease_dir, ignore_errors=True)
        if driver_dir:
            shutil.rmtree(driver_dir, ignore_errors=True)
        if victim_uid is None:
            return []
        self._wait_until(
            lambda: not self._pids_with_uid(victim_uid), 15)
        return self._pids_with_uid(victim_uid)

    def _r12_fork_preexec(self, expected_parent):
        """Fork a child that runs _restricted_preexec.

        Returns (exit code, stderr text). The child redirects stderr
        to a pipe. expected_parent is passed through only when the
        current _restricted_preexec accepts it (pre-fix it takes no
        argument); None means "no known parent pid".
        """
        takes_parent = (
            verifiers_module._restricted_preexec.__code__.co_argcount > 0)
        read_fd, write_fd = os.pipe()
        pid = os.fork()
        if pid == 0:
            try:
                os.close(read_fd)
                os.dup2(write_fd, 2)
                os.close(write_fd)
                os.environ.pop("RELAYPATCH_CALLER_PID", None)
                if takes_parent:
                    verifiers_module._restricted_preexec(expected_parent)
                else:
                    verifiers_module._restricted_preexec()
            except BaseException:
                os._exit(126)
            os._exit(0)
        os.close(write_fd)
        _, status = os.waitpid(pid, 0)
        chunks = []
        while True:
            try:
                data = os.read(read_fd, 4096)
            except OSError:
                break
            if not data:
                break
            chunks.append(data)
        os.close(read_fd)
        code = os.WEXITSTATUS(status) if os.WIFEXITED(status) else -1
        return code, b"".join(chunks).decode("utf-8", "replace")

    # --- R12-01: parent-death pipe creation, FD passing, read errors
    # must ALL be fail-closed. ---

    def test_r12_pipe_creation_failure_refuses_run(self):
        # R12-01(a), production path: forcing the parent-death pipe
        # creation to fail must refuse the run, never run the command
        # without a pipe. Pre-fix the bootstrap sets both fds to
        # None and runs anyway, so this test fails pre-fix.
        restore = self._r12_set_seam("_SANDBOX_PARENT_PIPE_FAULT",
                                     "create")
        try:
            with self.assertRaises(RelayError) as ctx:
                self._run_restricted_simple(
                    ["python3", "-c", "print('x')"])
            self.assertIn("parent-death pipe", str(ctx.exception))
        finally:
            restore()

    def test_r12_pipe_creation_failure_refuses_bootstrap(self):
        # R12-01(a), the bootstrap script itself (degraded tier, so
        # no launcher is involved): pipe creation forced to fail
        # must exit 125 with the setup-failed marker. Pre-fix it
        # execs the command (exit 0).
        directory, bootstrap = self._r12_write_source(
            verifiers_module._BOOTSTRAP_SOURCE, "bootstrap.py")
        try:
            env = dict(os.environ)
            env["RELAYPATCH_PARENT_PIPE_FAULT"] = "create"
            proc = subprocess.run(
                [sys.executable, bootstrap, "--degraded", "--",
                 "/bin/true"],
                env=env, capture_output=True, text=True, timeout=30)
            self.assertEqual(proc.returncode, 125,
                             proc.stdout + proc.stderr)
            self.assertIn(
                "relaypatch-sandbox-setup-failed: parent-death pipe",
                proc.stderr)
        finally:
            shutil.rmtree(directory, ignore_errors=True)

    def test_r12_pipe_invalid_fd_refuses_run(self):
        # R12-01(b), production path: the launcher receiving bogus
        # pipe fds must refuse the run. Pre-fix the bootstrap
        # publishes the bogus fds, the launcher's set_blocking
        # raises EBADF, it is swallowed, and the run proceeds.
        restore = self._r12_set_seam("_SANDBOX_PARENT_PIPE_FAULT",
                                     "badfd")
        try:
            with self.assertRaises(RelayError) as ctx:
                self._run_restricted_simple(
                    ["python3", "-c", "print('x')"])
            self.assertIn("parent-death pipe", str(ctx.exception))
        finally:
            restore()

    def test_r12_pipe_invalid_fd_refuses_launcher(self):
        # R12-01(b), the launcher script itself with bogus pipe fds
        # (999999/999998): set_blocking raises EBADF. Post-fix exit
        # 125; pre-fix the OSError is swallowed and /bin/true runs.
        directory, launcher = self._r12_write_source(
            verifiers_module._LAUNCHER_SOURCE, "launcher.py")
        try:
            env = dict(os.environ)
            env["RELAYPATCH_PARENT_PIPE_R"] = "999999"
            env["RELAYPATCH_PARENT_PIPE_W"] = "999998"
            proc = subprocess.run(
                [sys.executable, launcher, "--", "/bin/true"],
                env=env, capture_output=True, text=True, timeout=30)
            self.assertEqual(proc.returncode, 125,
                             proc.stdout + proc.stderr)
            self.assertIn(
                "relaypatch-sandbox-setup-failed: parent-death pipe",
                proc.stderr)
        finally:
            shutil.rmtree(directory, ignore_errors=True)

    def test_r12_pipe_read_error_refuses_run(self):
        # R12-01(c), production path: the launcher receiving a pipe
        # read end that fails on read must refuse the run. Pre-fix
        # the read OSError is swallowed and the run proceeds.
        restore = self._r12_set_seam("_SANDBOX_PARENT_PIPE_FAULT",
                                     "readerror")
        try:
            with self.assertRaises(RelayError) as ctx:
                self._run_restricted_simple(
                    ["python3", "-c", "print('x')"])
            self.assertIn("parent-death pipe", str(ctx.exception))
        finally:
            restore()

    def test_r12_pipe_read_error_refuses_launcher(self):
        # R12-01(c), the launcher script itself with the pipe read
        # end replaced by a directory fd: read raises EISDIR.
        # Post-fix exit 125; pre-fix the OSError is swallowed and
        # /bin/true runs.
        directory, launcher = self._r12_write_source(
            verifiers_module._LAUNCHER_SOURCE, "launcher.py")
        dir_fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY)
        try:
            env = dict(os.environ)
            env["RELAYPATCH_PARENT_PIPE_R"] = str(dir_fd)
            env["RELAYPATCH_PARENT_PIPE_W"] = "999998"
            proc = subprocess.run(
                [sys.executable, launcher, "--", "/bin/true"],
                env=env, capture_output=True, text=True, timeout=30,
                pass_fds=(dir_fd,))
            self.assertEqual(proc.returncode, 125,
                             proc.stdout + proc.stderr)
            self.assertIn(
                "relaypatch-sandbox-setup-failed: parent-death pipe",
                proc.stderr)
        finally:
            os.close(dir_fd)
            shutil.rmtree(directory, ignore_errors=True)

    def test_r12_pipe_valid_pipe_runs(self):
        # R12-01 control: the launcher with a real parent-death pipe
        # (write end held open by this test) must run the command.
        # Passes pre-fix and post-fix alike.
        directory, launcher = self._r12_write_source(
            verifiers_module._LAUNCHER_SOURCE, "launcher.py")
        pipe_r, pipe_w = os.pipe()
        try:
            os.set_inheritable(pipe_r, True)
            os.set_inheritable(pipe_w, True)
            env = dict(os.environ)
            env["RELAYPATCH_PARENT_PIPE_R"] = str(pipe_r)
            env["RELAYPATCH_PARENT_PIPE_W"] = str(pipe_w)
            proc = subprocess.run(
                [sys.executable, launcher, "--", "/bin/true"],
                env=env, capture_output=True, text=True, timeout=30,
                pass_fds=(pipe_r, pipe_w))
            self.assertEqual(proc.returncode, 0,
                             proc.stdout + proc.stderr)
        finally:
            os.close(pipe_r)
            os.close(pipe_w)
            shutil.rmtree(directory, ignore_errors=True)

    def test_r12_pipe_missing_refuses_launcher(self):
        # R12-01(b/d): the launcher with NO pipe at all (neither env
        # var set) must refuse the run, never fall back to the
        # getppid() comparison -- the launcher is PID 1 of a new PID
        # namespace, so getppid() returns 0 and the comparison proves
        # nothing. Pre-fix it falls back and /bin/true runs.
        directory, launcher = self._r12_write_source(
            verifiers_module._LAUNCHER_SOURCE, "launcher.py")
        try:
            env = dict(os.environ)
            env.pop("RELAYPATCH_PARENT_PIPE_R", None)
            env.pop("RELAYPATCH_PARENT_PIPE_W", None)
            proc = subprocess.run(
                [sys.executable, launcher, "--", "/bin/true"],
                env=env, capture_output=True, text=True, timeout=30)
            self.assertEqual(proc.returncode, 125,
                             proc.stdout + proc.stderr)
            self.assertIn(
                "relaypatch-sandbox-setup-failed: parent-death pipe",
                proc.stderr)
        finally:
            shutil.rmtree(directory, ignore_errors=True)

    # --- R12-02: the caller pid must not travel via process-global
    # environment. ---

    def test_r12_caller_pid_absent_refuses_preexec(self):
        # R12-02: _restricted_preexec with no known parent pid (the
        # post-fix shape of RELAYPATCH_CALLER_PID being absent) must
        # exit 127 with the setup-failed marker, never fall back to
        # a getppid() comparison. Pre-fix the missing variable falls
        # back to the before/after comparison, which passes while
        # the parent is alive, so the child exits 0 and this test
        # fails.
        code, stderr = self._r12_fork_preexec(None)
        self.assertEqual(code, 127,
                         "preexec exited %d, stderr %r" % (code, stderr))
        self.assertIn("relaypatch-sandbox-setup-failed", stderr)

    def test_r12_caller_pid_wrong_refuses_preexec(self):
        # R12-02: an expected parent pid that is not the real parent
        # must exit 127. Pre-fix the check reads the (absent)
        # variable and falls back to the before/after comparison,
        # which passes while the parent is alive.
        code, stderr = self._r12_fork_preexec(os.getpid() + 1000000)
        self.assertEqual(code, 127,
                         "preexec exited %d, stderr %r" % (code, stderr))
        self.assertIn("relaypatch-sandbox-setup-failed: parent died "
                      "before PDEATHSIG was set", stderr)

    def test_r12_caller_pid_correct_allows_preexec(self):
        # R12-02 control: the real parent pid lets preexec proceed
        # (exit 0). Passes pre-fix and post-fix alike.
        code, stderr = self._r12_fork_preexec(os.getpid())
        self.assertEqual(code, 0,
                         "preexec exited %d, stderr %r" % (code, stderr))

    def test_r12_caller_pid_fault_refuses_run(self):
        # R12-02, production path: forcing the caller pid to be
        # unavailable to preexec must refuse the run. Pre-fix the
        # seam does not exist and the run succeeds, so this test
        # fails.
        restore = self._r12_set_seam("_SANDBOX_CALLER_PID_FAULT",
                                     "absent")
        try:
            with self.assertRaises(RelayError) as ctx:
                self._run_restricted_simple(
                    ["python3", "-c", "print('x')"])
            self.assertIn("no known parent pid", str(ctx.exception))
        finally:
            restore()

    def test_r12_concurrent_runs_never_publish_caller_pid_env(self):
        # R12-02: eight concurrent sandboxed runs while a monitor
        # polls os.environ for RELAYPATCH_CALLER_PID. Post-fix the
        # variable must never appear (the pid travels in a per-call
        # preexec closure); pre-fix it is set for the duration of
        # every Popen call, so the monitor observes it and this test
        # fails. All eight runs must still exit 0.
        # The starts are staggered by 0.5 s: eight simultaneous
        # sandboxes exceed this VM's memory (149 MB free at the
        # time of writing) and one or two of them are SIGKILLed
        # with exit 137 — a pre-existing peak-load ceiling, not an
        # R12 defect: the pre-fix run of this same test already
        # lost run 5 to exit 137, while sequential runs pass 8/8
        # and staggered runs pass. The stagger caps the peak live
        # sandboxes at ~3; it does not weaken the test — the
        # monitor assertion is the load-bearing regression
        # detector (it samples every 1 ms across the whole test,
        # and pre-fix the variable is set during every Popen call,
        # so it is observed whatever the stagger), and the exit-0
        # assertion cannot detect the race pre-fix anyway (the
        # getppid() fallback passes while the parent lives).
        seen = []
        stop = threading.Event()

        def _monitor():
            while not stop.is_set():
                if "RELAYPATCH_CALLER_PID" in os.environ:
                    seen.append(
                        os.environ.get("RELAYPATCH_CALLER_PID"))
                time.sleep(0.001)

        monitor = threading.Thread(target=_monitor, daemon=True)
        monitor.start()
        errors = []

        def _work(index):
            # Staggered start (see the comment above): caps the
            # peak live sandboxes so this VM's memory is not
            # exceeded; the runs still overlap and the monitor
            # polls throughout.
            time.sleep(index * 0.5)
            try:
                record = self._run_restricted_simple(
                    ["python3", "-c", "print(%d)" % index])
                if record["exit_code"] != 0:
                    errors.append((index, record))
            except BaseException as exc:  # noqa: BLE001 - collected
                errors.append((index, repr(exc)))

        threads = [threading.Thread(target=_work, args=(i,))
                   for i in range(8)]
        try:
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join(timeout=120)
            self.assertFalse(any(t.is_alive() for t in threads),
                             "concurrent run thread hung")
        finally:
            stop.set()
            monitor.join(timeout=5)
        self.assertEqual(errors, [], "concurrent runs failed: %r"
                         % (errors,))
        self.assertEqual(seen, [],
                         "RELAYPATCH_CALLER_PID observed in os.environ "
                         "during concurrent runs: %r" % (seen[:3],))
        self.assertNotIn("RELAYPATCH_CALLER_PID", os.environ)

    # --- R12-03: the lease is bound to the verifiable whole sandbox
    # process tree, and stale is fail-closed. ---

    def test_r12_lease_binds_sandbox_tree_namespaces(self):
        # R12-03: a production run's lease must name the sandbox tree
        # (pidns + netns), and the pidns must contain the run's
        # command. Pre-fix the lease carries no pidns/netns at all,
        # so the bound wait below times out and this test fails.
        lease_dir = tempfile.mkdtemp(prefix="relaypatch-r12-bind-")
        saved = verifiers_module._SANDBOX_LEASE_DIR
        verifiers_module._SANDBOX_LEASE_DIR = lease_dir
        victim = {}

        def _victim():
            try:
                victim["record"] = self._run_restricted_simple(
                    ["python3", "-c",
                     "import time; time.sleep(6)"], 30)
            except BaseException as exc:  # noqa: BLE001 - asserted
                victim["error"] = repr(exc)

        thread = threading.Thread(target=_victim, daemon=True)
        try:
            thread.start()
            name, _data = self._r12_wait_lease(lease_dir, timeout=30)
            self.assertIsNotNone(name, "victim never leased")
            lease_path = os.path.join(lease_dir, name)
            bound = self._wait_until(
                lambda: (self._r12_read_lease(lease_path) or {}).get(
                    "pidns"),
                30)
            self.assertTrue(
                bound,
                "lease never bound a pidns: %r"
                % (self._r12_read_lease(lease_path),))
            data = self._r12_read_lease(lease_path)
            self.assertTrue(data["pidns"].startswith("pid:["), data)
            self.assertTrue(data.get("netns", "").startswith("net:["),
                            data)
            victim_uid = int(name[4:-len(".lease")])
            self.assertTrue(
                self._wait_until(
                    lambda: bool(self._pids_with_uid(victim_uid)), 30),
                "run command never started")
            for pid in self._pids_with_uid(victim_uid):
                self.assertEqual(
                    os.readlink("/proc/%d/ns/pid" % pid),
                    data["pidns"])
                self.assertEqual(
                    os.readlink("/proc/%d/ns/net" % pid),
                    data["netns"])
            thread.join(timeout=60)
            self.assertFalse(thread.is_alive(), "victim thread hung")
            self.assertNotIn("error", victim, victim.get("error"))
        finally:
            thread.join(timeout=60)
            verifiers_module._SANDBOX_LEASE_DIR = saved
            shutil.rmtree(lease_dir, ignore_errors=True)

    def test_r12_lease_live_when_bootstrap_dead_but_tree_alive(self):
        # R12-03: the bootstrap and its unshare child are killed
        # directly while the launcher + command survive (PDEATHSIG
        # off, so the chain does not propagate). The lease must stay
        # LIVE -- pre-fix it goes stale (caller dead + sandbox_pid
        # dead), so this test fails pre-fix -- and a second run must
        # not take the identity.
        lease_dir = tempfile.mkdtemp(prefix="relaypatch-r12-tree-")
        run_dirs_before = self._r12_run_dirs()
        proc, lines, driver_dir = self._r12_driver(
            lease_dir, "run", {"pdeathsig": "none", "sleep": "30"})
        worktree = ""
        victim_uid = None
        try:
            worktree_line = self._driver_line(lines, "WORKTREE ")
            self.assertIsNotNone(worktree_line, "driver never started")
            worktree = worktree_line.split(" ", 1)[1]
            leased_line = self._driver_line(lines, "LEASED ")
            self.assertIsNotNone(leased_line, "driver never leased")
            _, name, _run_id, _sandbox = leased_line.split(" ")
            victim_uid = int(name[4:-len(".lease")])
            lease_path = os.path.join(lease_dir, name)
            self.assertTrue(
                self._wait_until(
                    lambda: bool(self._children_of(proc.pid)), 30),
                "sandbox process never started")
            sandbox_pid = self._children_of(proc.pid)[0]
            self.assertTrue(
                self._wait_until(
                    lambda: bool(self._pids_with_uid(victim_uid)), 30),
                "run command never started")
            os.kill(proc.pid, signal.SIGKILL)
            proc.wait(timeout=10)
            time.sleep(0.5)
            intermediates = self._children_of(sandbox_pid)
            self._r12_kill(sandbox_pid)
            for pid in intermediates:
                self._r12_kill(pid)
            time.sleep(1)
            self.assertTrue(
                self._pids_with_uid(victim_uid),
                "orphan tree died; expected launcher + command alive")
            self.assertFalse(
                verifiers_module._lease_is_stale(lease_path,
                                                 time.time()),
                "lease went stale while the sandbox tree lives")
            # The residual scan would also exclude the victim uid
            # via the (dead driver's) worktree, so remove it first:
            # the second run must be blocked by the lease + the live
            # tree alone.
            shutil.rmtree(worktree, ignore_errors=True)
            worktree = ""
            scan_root = tempfile.mkdtemp(prefix="relaypatch-r12-scan-")
            saved_dir = verifiers_module._SANDBOX_LEASE_DIR
            saved_roots = verifiers_module._SANDBOX_SCAN_ROOTS
            verifiers_module._SANDBOX_LEASE_DIR = lease_dir
            verifiers_module._SANDBOX_SCAN_ROOTS = (scan_root,)
            try:
                record = self._run_restricted_simple(
                    ["python3", "-c", "print('second')"])
            finally:
                verifiers_module._SANDBOX_LEASE_DIR = saved_dir
                verifiers_module._SANDBOX_SCAN_ROOTS = saved_roots
                shutil.rmtree(scan_root, ignore_errors=True)
            self.assertEqual(record["exit_code"], 0, record["stderr"])
            self.assertNotEqual(record["sandbox_outer_uid"], victim_uid)
            leftover = self._r12_cleanup_driver(
                None, "", "", "", victim_uid,
                run_dirs_before)
            self.assertEqual(leftover, [],
                             "orphan cleanup left %r" % (leftover,))
        finally:
            self._r12_cleanup_driver(
                proc, driver_dir, worktree, lease_dir, victim_uid,
                run_dirs_before)

    def test_r12_lease_live_when_proc_scan_fails(self):
        # R12-03: a crafted lease (dead caller, dead sandbox_pid, a
        # pidns no process belongs to, unexpired) must be judged
        # LIVE when /proc cannot be read -- the tree liveness is
        # unknown, so it is never released. Control: with /proc
        # readable the same lease is stale (tree provably dead).
        # Pre-fix _lease_is_stale never consults /proc, so the lease
        # is stale in both cases and this test fails pre-fix.
        lease_dir = tempfile.mkdtemp(prefix="relaypatch-r12-scan-")
        try:
            dead_pid = os.fork()
            if dead_pid == 0:
                os._exit(0)
            os.waitpid(dead_pid, 0)
            dead_pid2 = os.fork()
            if dead_pid2 == 0:
                os._exit(0)
            os.waitpid(dead_pid2, 0)
            path = os.path.join(lease_dir, "uid-60000.lease")
            content = {"run_id": "r12-test-scan", "pid": dead_pid,
                       "expires": time.time() + 3600,
                       "sandbox_pid": dead_pid2,
                       "pidns": "pid:[999999999]",
                       "netns": "net:[999999999]"}
            Path(path).write_text(json.dumps(content), encoding="utf-8")
            self.assertTrue(
                verifiers_module._lease_is_stale(path, time.time()),
                "control: dead-tree lease not stale with /proc readable")
            real_listdir = os.listdir

            def _failing_listdir(p, *a, **k):
                if p == "/proc":
                    raise OSError(5, "simulated /proc failure")
                return real_listdir(p, *a, **k)

            os.listdir = _failing_listdir
            try:
                self.assertFalse(
                    verifiers_module._lease_is_stale(path, time.time()),
                    "lease went stale on a failed /proc scan")
            finally:
                os.listdir = real_listdir
        finally:
            shutil.rmtree(lease_dir, ignore_errors=True)

    def test_r12_expired_lease_live_while_tree_alive(self):
        # R12-03: a live run (renewal off, TTL 2 / grace 2, sleep
        # 12) past expiry + grace must keep its lease LIVE -- the
        # old rule reclaimed it unconditionally. Pre-fix
        # _lease_is_stale returns True past expiry + grace, so this
        # test fails pre-fix; a second run must get a different
        # identity.
        lease_dir = tempfile.mkdtemp(prefix="relaypatch-r12-exp-")
        saved = (verifiers_module._SANDBOX_LEASE_DIR,
                 verifiers_module._SANDBOX_LEASE_TTL_SECONDS,
                 verifiers_module._SANDBOX_LEASE_GRACE_SECONDS,
                 getattr(verifiers_module,
                         "_SANDBOX_LEASE_RENEWAL_ENABLED", None))
        (verifiers_module._SANDBOX_LEASE_DIR,
         verifiers_module._SANDBOX_LEASE_TTL_SECONDS,
         verifiers_module._SANDBOX_LEASE_GRACE_SECONDS,
         verifiers_module._SANDBOX_LEASE_RENEWAL_ENABLED) = (
            lease_dir, 2, 2, False)
        victim = {}

        def _victim():
            try:
                victim["record"] = self._run_restricted_simple(
                    ["python3", "-c",
                     "import time; time.sleep(12)"], 30)
            except BaseException as exc:  # noqa: BLE001 - asserted
                victim["error"] = repr(exc)

        thread = threading.Thread(target=_victim, daemon=True)
        try:
            thread.start()
            name, data = self._r12_wait_lease(lease_dir, timeout=30)
            self.assertIsNotNone(name, "victim never leased")
            victim_uid = int(name[4:-len(".lease")])
            lease_path = os.path.join(lease_dir, name)
            # R12 fixup2: verify the victim tree is actually up
            # (lease bound to a pidns AND the command running as
            # victim_uid) BEFORE the expiry countdown. The old test
            # never checked this: a victim that failed to start, or
            # died during startup under load, only surfaced 4.5 s
            # later as the bare "victim died early" — with no way
            # to tell a startup failure from a mid-run kill.
            bound = self._wait_until(
                lambda: bool(
                    (self._r12_read_lease(lease_path) or {}).get(
                        "pidns"))
                and bool(self._pids_with_uid(victim_uid)), 30)
            self.assertTrue(
                bound,
                "victim tree never came up: %s"
                % self._r12_victim_diag(victim, victim_uid, lease_path,
                                        thread.is_alive()))
            remaining = (data["expires"] + 2 + 0.5) - time.time()
            if remaining > 0:
                time.sleep(remaining)
            # R12 fixup2: the property under test needs the victim
            # alive past expiry + grace. If it died, fail with the
            # full diagnostic (exit code, stderr, free memory)
            # instead of the bare "victim died early". No retry, no
            # skip: a dead victim proves nothing, and retrying until
            # green would hide the environmental cause.
            if not self._pids_with_uid(victim_uid):
                self.fail(
                    "victim died early: %s"
                    % self._r12_victim_diag(victim, victim_uid,
                                            lease_path,
                                            thread.is_alive()))
            self.assertFalse(
                verifiers_module._lease_is_stale(lease_path,
                                                 time.time()),
                "expired lease went stale while the tree lives")
            record = self._run_restricted_simple(
                ["python3", "-c", "print('second')"])
            self.assertEqual(record["exit_code"], 0, record["stderr"])
            self.assertNotEqual(record["sandbox_outer_uid"], victim_uid)
            thread.join(timeout=60)
            self.assertFalse(thread.is_alive(), "victim thread hung")
            self.assertNotIn("error", victim, victim.get("error"))
        finally:
            thread.join(timeout=60)
            (verifiers_module._SANDBOX_LEASE_DIR,
             verifiers_module._SANDBOX_LEASE_TTL_SECONDS,
             verifiers_module._SANDBOX_LEASE_GRACE_SECONDS,
             verifiers_module._SANDBOX_LEASE_RENEWAL_ENABLED) = saved
            shutil.rmtree(lease_dir, ignore_errors=True)

    def test_r12_expired_lease_not_reused_when_proc_scan_fails(self):
        # R12-03/R12-04: the caller is dead, the bootstrap and its
        # unshare child are dead, the launcher + command are alive,
        # the lease is past expiry + grace, AND /proc cannot be read.
        # The second acquire must still NOT take the victim identity:
        # the live lease file is the backstop when both the lease
        # judgement and the live-process check are blind. Pre-fix the
        # expired lease is reclaimed and the acquire takes the same
        # identity, so this test fails pre-fix. (Killing only the
        # driver is not enough: with PDEATHSIG off the bootstrap
        # survives, and the pre-fix rule judges the lease live via
        # the live sandbox_pid. The grace for the stale check is the
        # acquiring process's module value, so this test sets it to
        # 2 s here too.)
        # R14 (GPT R13 §四 R14-05): the expectation changed with
        # the contract -- a blind /proc now refuses allocation
        # ENTIRELY. No candidate can be proven free while the scan
        # is unknown, so the run is refused (RelayError) instead of
        # being handed a different identity (the R12 backstop,
        # which let best-effort allocation proceed). The safety
        # property this test guards is preserved in a stronger
        # form: the victim identity is never reused, because
        # nothing is handed out at all. The test still fails
        # pre-fix (the R13 best-effort acquire succeeds and
        # returns a different uid, so assertRaises fails).
        lease_dir = tempfile.mkdtemp(prefix="relaypatch-r12-procfail-")
        run_dirs_before = self._r12_run_dirs()
        proc, lines, driver_dir = self._r12_driver(
            lease_dir, "run",
            {"pdeathsig": "none", "ttl": "2", "grace": "2",
             "renewal": "off", "sleep": "30"})
        worktree = ""
        victim_uid = None
        try:
            worktree_line = self._driver_line(lines, "WORKTREE ")
            self.assertIsNotNone(worktree_line, "driver never started")
            worktree = worktree_line.split(" ", 1)[1]
            leased_line = self._driver_line(lines, "LEASED ")
            self.assertIsNotNone(leased_line, "driver never leased")
            _, name, _run_id, _sandbox = leased_line.split(" ")
            victim_uid = int(name[4:-len(".lease")])
            lease_path = os.path.join(lease_dir, name)
            self.assertTrue(
                self._wait_until(
                    lambda: bool(self._children_of(proc.pid)), 30),
                "sandbox process never started")
            sandbox_pid = self._children_of(proc.pid)[0]
            self.assertTrue(
                self._wait_until(
                    lambda: bool(self._pids_with_uid(victim_uid)), 30),
                "run command never started")
            os.kill(proc.pid, signal.SIGKILL)
            proc.wait(timeout=10)
            time.sleep(0.5)
            intermediates = self._children_of(sandbox_pid)
            self._r12_kill(sandbox_pid)
            for pid in intermediates:
                self._r12_kill(pid)
            time.sleep(1)
            self.assertTrue(self._pids_with_uid(victim_uid),
                            "orphan tree died")
            data = self._r12_read_lease(lease_path)
            self.assertIsNotNone(data, "victim lease vanished")
            remaining = (data["expires"] + 2 + 0.5) - time.time()
            if remaining > 0:
                time.sleep(remaining)
            self.assertTrue(self._pids_with_uid(victim_uid),
                            "orphan tree died")
            # Remove the worktree and neutralise the residual scan,
            # so only the lease (and the blind live-process check)
            # can block the victim identity.
            shutil.rmtree(worktree, ignore_errors=True)
            worktree = ""
            scan_root = tempfile.mkdtemp(prefix="relaypatch-r12-scan-")
            saved_dir = verifiers_module._SANDBOX_LEASE_DIR
            saved_roots = verifiers_module._SANDBOX_SCAN_ROOTS
            saved_ttl = verifiers_module._SANDBOX_LEASE_TTL_SECONDS
            saved_grace = verifiers_module._SANDBOX_LEASE_GRACE_SECONDS
            verifiers_module._SANDBOX_LEASE_DIR = lease_dir
            verifiers_module._SANDBOX_SCAN_ROOTS = (scan_root,)
            verifiers_module._SANDBOX_LEASE_TTL_SECONDS = 2
            verifiers_module._SANDBOX_LEASE_GRACE_SECONDS = 2
            real_listdir = os.listdir

            def _failing_listdir(p, *a, **k):
                if p == "/proc":
                    raise OSError(5, "simulated /proc failure")
                return real_listdir(p, *a, **k)

            os.listdir = _failing_listdir
            try:
                with self.assertRaises(verifiers_module.RelayError):
                    verifiers_module._acquire_sandbox_outer_ids()
            finally:
                os.listdir = real_listdir
                verifiers_module._SANDBOX_LEASE_DIR = saved_dir
                verifiers_module._SANDBOX_SCAN_ROOTS = saved_roots
                verifiers_module._SANDBOX_LEASE_TTL_SECONDS = saved_ttl
                verifiers_module._SANDBOX_LEASE_GRACE_SECONDS = saved_grace
                shutil.rmtree(scan_root, ignore_errors=True)
            leftover = self._r12_cleanup_driver(
                None, "", "", "", victim_uid, run_dirs_before)
            self.assertEqual(leftover, [],
                             "orphan cleanup left %r" % (leftover,))
        finally:
            self._r12_cleanup_driver(
                proc, driver_dir, worktree, lease_dir, victim_uid,
                run_dirs_before)

    def test_r12_launcher_timeout_bounds_orphan(self):
        # R12-03: orphan termination must not depend on the caller's
        # proc.communicate(timeout=...). The driver (PDEATHSIG off)
        # runs sleep 60 with timeout 5 and is killed at ~1s, so the
        # caller's timeout never runs; the launcher-side timeout
        # (5 + 10 grace) must kill the command by ~15s. Pre-fix the
        # orphan sleeps the full 60s, so the wait below times out
        # and this test fails pre-fix.
        lease_dir = tempfile.mkdtemp(prefix="relaypatch-r12-lto-")
        run_dirs_before = self._r12_run_dirs()
        proc, lines, driver_dir = self._r12_driver(
            lease_dir, "run",
            {"pdeathsig": "none", "sleep": "60", "timeout": "5"})
        worktree = ""
        victim_uid = None
        try:
            worktree_line = self._driver_line(lines, "WORKTREE ")
            self.assertIsNotNone(worktree_line, "driver never started")
            worktree = worktree_line.split(" ", 1)[1]
            leased_line = self._driver_line(lines, "LEASED ")
            self.assertIsNotNone(leased_line, "driver never leased")
            _, name, _run_id, _sandbox = leased_line.split(" ")
            victim_uid = int(name[4:-len(".lease")])
            self.assertTrue(
                self._wait_until(
                    lambda: bool(self._pids_with_uid(victim_uid)), 30),
                "run command never started")
            killed_at = time.time()
            os.kill(proc.pid, signal.SIGKILL)
            proc.wait(timeout=10)
            self.assertTrue(
                self._wait_until(
                    lambda: not self._pids_with_uid(victim_uid), 25),
                "orphan command still runs as uid %d %s after caller "
                "death (launcher timeout did not bound it)"
                % (victim_uid, self._pids_with_uid(victim_uid)))
            self.assertLess(time.time() - killed_at, 40,
                            "orphan died only after its natural sleep "
                            "end, not by the launcher timeout")
        finally:
            self._r12_cleanup_driver(
                proc, driver_dir, worktree, lease_dir, victim_uid,
                run_dirs_before)

    # --- R13 (P1-R8-02, GPT R12 §一.2-4 / §四): lease judgement
    # fail-open. R12's error was not a missing heartbeat: incomplete
    # /proc evidence was read as a complete proof of death.
    # R13-01: no namespaces + dead bootstrap is UNKNOWN (None),
    # never False. R13-02: a namespace-symlink read error
    # fail-closes the scan. R13-03: a single unreadable
    # /proc/<pid>/status entry makes the strict UID/GID scan
    # UNKNOWN (None), never an empty set. Every test below fails
    # on the R12 product and passes after the fix, except the
    # folded-in "provably gone" guards, which pin the one
    # tolerated exception (ENOENT + the entry provably absent
    # right now, the R12 fix-up round 2 _scan_entry_is_gone
    # principle) and pass on both. ---

    @staticmethod
    def _r13_dead_pid():
        """A pid that is provably dead (forked, exited, reaped)."""
        pid = os.fork()
        if pid == 0:
            os._exit(0)
        os.waitpid(pid, 0)
        return pid

    @staticmethod
    def _r13_spawn_uid_holder(uid, sleep_s=90):
        """Fork a real live process running as (uid, uid).

        The child drops supplementary groups, gid and uid, then
        sleeps; it is a genuine /proc-visible holder of the
        identity, not a mock. Returns the child pid; the caller
        must call _r13_kill_holder. Runs as root, so setuid works.
        """
        pid = os.fork()
        if pid == 0:
            try:
                os.setgroups([uid])
                os.setgid(uid)
                os.setuid(uid)
                time.sleep(sleep_s)
            except BaseException:  # noqa: BLE001 - child must exit
                pass
            os._exit(0)
        return pid

    @staticmethod
    def _r13_kill_holder(pid):
        """SIGKILL a spawned holder and reap it; never raises."""
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass
        try:
            os.waitpid(pid, 0)
        except OSError:
            pass

    @staticmethod
    def _r13_write_lease(path, content):
        Path(path).write_text(json.dumps(content), encoding="utf-8")

    @staticmethod
    def _r13_patch_readlink_all_ns(err_no):
        """Deny every /proc/<pid>/ns/{pid,net} readlink.

        Returns a restore callable. Mirrors GPT's R12 injection
        ("all namespace readlinks denied"): the recorded
        namespace still has live members, but no readlink can
        prove it. err_no is EACCES, EPERM or EIO.
        """
        real_readlink = os.readlink

        def _denied(path, *args, **kwargs):
            if isinstance(path, str) and path.startswith("/proc/") \
                    and (path.endswith("/ns/pid")
                         or path.endswith("/ns/net")):
                raise OSError(err_no, os.strerror(err_no), path)
            return real_readlink(path, *args, **kwargs)

        os.readlink = _denied

        def _restore():
            os.readlink = real_readlink

        return _restore

    @staticmethod
    def _r13_patch_verifiers_open(target_path, err_no):
        """Fail open() of one path inside verifiers only.

        Sets verifiers_module.open (a module-global shadow of the
        builtin, so only the product module is affected) to a
        wrapper raising OSError(err_no) for target_path and
        delegating everything else. Returns a restore callable.
        """
        real_open = open
        had_attr = hasattr(verifiers_module, "open")
        saved = getattr(verifiers_module, "open", None)

        def _failing(path, *args, **kwargs):
            if isinstance(path, str) and path == target_path:
                raise OSError(err_no, os.strerror(err_no), path)
            return real_open(path, *args, **kwargs)

        verifiers_module.open = _failing

        def _restore():
            if had_attr:
                verifiers_module.open = saved
            else:
                try:
                    delattr(verifiers_module, "open")
                except AttributeError:
                    pass

        return _restore

    def test_r13_no_namespace_dead_bootstrap_is_unknown_not_dead(self):
        # R13-01 / acceptance 2: with no namespace information, a
        # dead bootstrap pid must NOT prove the tree dead.
        # _sandbox_tree_alive returns None (unknown); the R11
        # lease stays LIVE while unexpired, and only becomes stale
        # past expiry when no live process holds the identity.
        # Pre-fix the no-namespace branch returns
        # _pid_alive_strict(sandbox_pid) == False, so the first
        # two assertions fail pre-fix.
        dead_caller = self._r13_dead_pid()
        dead_bootstrap = self._r13_dead_pid()
        now = time.time()
        r11_data = {"run_id": "r13-no-ns", "pid": dead_caller,
                    "expires": now + 3600,
                    "sandbox_pid": dead_bootstrap, "renewals": 0}
        self.assertIsNone(
            verifiers_module._sandbox_tree_alive(r11_data),
            "no-namespace + dead bootstrap returned dead, not "
            "unknown")
        # No sandbox_pid at all is likewise unknown, never dead.
        self.assertIsNone(
            verifiers_module._sandbox_tree_alive(
                {"run_id": "r13-no-ns", "pid": dead_caller,
                 "expires": now + 3600}),
            "no-namespace + absent bootstrap returned dead")
        # A live bootstrap still proves life.
        self.assertTrue(
            verifiers_module._sandbox_tree_alive(
                {"run_id": "r13-no-ns", "pid": dead_caller,
                 "expires": now + 3600,
                 "sandbox_pid": os.getpid()}),
            "live bootstrap did not prove the tree alive")
        # A bound namespace scan that completes with no member and
        # a dead bootstrap still proves death (the reclaim path
        # must keep working).
        self.assertFalse(
            verifiers_module._sandbox_tree_alive(
                {"run_id": "r13-no-ns", "pid": dead_caller,
                 "expires": now + 3600,
                 "sandbox_pid": dead_bootstrap,
                 "pidns": "pid:[999999999]",
                 "netns": "net:[999999999]"}),
            "bound + fully scanned + dead bootstrap did not prove "
            "death")
        lease_dir = tempfile.mkdtemp(prefix="relaypatch-r13-nons-")
        try:
            path = os.path.join(lease_dir, "uid-60000.lease")
            self._r13_write_lease(path, dict(r11_data))
            self.assertFalse(
                verifiers_module._lease_is_stale(path, time.time()),
                "unexpired R11 lease went stale on a dead "
                "bootstrap alone")
            expired = dict(r11_data)
            expired["expires"] = time.time() - 3600
            self._r13_write_lease(path, expired)
            self.assertTrue(
                verifiers_module._lease_is_stale(path, time.time()),
                "expired R11 lease with no live holder never "
                "became stale")
        finally:
            shutil.rmtree(lease_dir, ignore_errors=True)

    def test_r13_r11_lease_with_live_uid_holder_blocks_second_acquire(
            self):
        # R13-04 / acceptance 1+2: a real sandbox run is orphaned
        # (driver + bootstrap + unshare child killed, launcher +
        # command alive as uid 60000), then its lease is rewritten
        # to the real R11 format (run_id, pid, expires,
        # sandbox_pid, renewals -- no pidns/netns). The lease must
        # stay LIVE and the second acquire -- via the real
        # _acquire_sandbox_outer_ids path and via a real second
        # _run_restricted run -- must not take uid 60000.
        # Pre-fix _sandbox_tree_alive returns False and
        # _lease_is_stale returns True, so the direct assertions
        # fail pre-fix. (The acquire assertions are the end-to-end
        # outcome: pre-fix they are ALSO blocked, but only by the
        # independent _id_usable live-process check, not by the
        # lease -- the discriminating assertions are the direct
        # lease judgements above them.)
        lease_dir = tempfile.mkdtemp(prefix="relaypatch-r13-r11-")
        run_dirs_before = self._r12_run_dirs()
        proc, lines, driver_dir = self._r12_driver(
            lease_dir, "run",
            {"pdeathsig": "none", "sleep": "60", "timeout": "120"})
        worktree = ""
        victim_uid = None
        try:
            worktree_line = self._driver_line(lines, "WORKTREE ")
            self.assertIsNotNone(worktree_line, "driver never started")
            worktree = worktree_line.split(" ", 1)[1]
            leased_line = self._driver_line(lines, "LEASED ")
            self.assertIsNotNone(leased_line, "driver never leased")
            _, name, _run_id, _sandbox = leased_line.split(" ")
            victim_uid = int(name[4:-len(".lease")])
            self.assertEqual(victim_uid, 60000,
                             "victim uid is not 60000: %d" % victim_uid)
            lease_path = os.path.join(lease_dir, name)
            gid_name = "gid-%d.lease" % victim_uid
            gid_path = os.path.join(lease_dir, gid_name)
            self.assertTrue(
                self._wait_until(
                    lambda: bool(self._children_of(proc.pid)), 30),
                "sandbox process never started")
            sandbox_pid = self._children_of(proc.pid)[0]
            self.assertTrue(
                self._wait_until(
                    lambda: bool(self._pids_with_uid(victim_uid)), 30),
                "run command never started")
            # The bind (pidns/netns/sandbox_pid written into the
            # lease) lands after the command starts; wait for it
            # before killing, or the rewrite below would strip
            # namespaces that were never recorded yet.
            bound = self._wait_until(
                lambda: bool(
                    (self._r12_read_lease(lease_path) or {}).get(
                        "pidns")),
                30)
            self.assertTrue(
                bound,
                "victim lease never bound a pidns: %r"
                % (self._r12_read_lease(lease_path),))
            self.assertEqual(
                (self._r12_read_lease(lease_path) or {}).get(
                    "sandbox_pid"),
                sandbox_pid,
                "lease sandbox_pid != bootstrap pid")
            driver_pid = proc.pid
            os.kill(proc.pid, signal.SIGKILL)
            proc.wait(timeout=10)
            time.sleep(0.5)
            intermediates = self._children_of(sandbox_pid)
            self._r12_kill(sandbox_pid)
            for pid in intermediates:
                self._r12_kill(pid)
            time.sleep(1)
            holder_pids = self._pids_with_uid(victim_uid)
            self.assertTrue(
                holder_pids,
                "orphan tree died; expected launcher + command alive")
            # Rewrite both leases to the real R11 format: the
            # recorded namespaces are dropped, the caller and the
            # bootstrap are dead pids, expiry is 3600 s ahead.
            original = self._r12_read_lease(lease_path)
            self.assertIsNotNone(original, "victim lease vanished")
            self.assertIn("pidns", original,
                          "victim lease was never bound: %r" % (original,))
            r11_uid = {"run_id": original["run_id"],
                       "pid": driver_pid,
                       "expires": time.time() + 3600,
                       "sandbox_pid": sandbox_pid, "renewals": 0}
            self._r13_write_lease(lease_path, r11_uid)
            gid_original = self._r12_read_lease(gid_path)
            self.assertIsNotNone(gid_original, "gid lease vanished")
            r11_gid = {"run_id": gid_original["run_id"],
                       "pid": driver_pid,
                       "expires": time.time() + 3600,
                       "sandbox_pid": sandbox_pid, "renewals": 0}
            self._r13_write_lease(gid_path, r11_gid)
            # The rewritten files really are R11 format.
            for reread in (self._r12_read_lease(lease_path),
                           self._r12_read_lease(gid_path)):
                self.assertNotIn("pidns", reread, reread)
                self.assertNotIn("netns", reread, reread)
            # Direct lease judgements (the pre-fix discriminators).
            self.assertIsNone(
                verifiers_module._sandbox_tree_alive(
                    self._r12_read_lease(lease_path)),
                "R11 lease + dead bootstrap returned dead, not "
                "unknown")
            self.assertFalse(
                verifiers_module._lease_is_stale(lease_path,
                                                 time.time()),
                "R11 lease went stale while uid 60000 is held by "
                "a live process: %s" % (holder_pids,))
            self.assertFalse(
                verifiers_module._lease_is_stale(gid_path,
                                                 time.time()),
                "R11 gid lease went stale while gid 60000 is held")
            self.assertIn(
                victim_uid,
                verifiers_module._live_ids_in_proc_strict("Uid") or set(),
                "strict /proc scan does not see the live 60000 "
                "holder")
            # Production path: remove the worktree and neutralise
            # the residual scan, so only the lease (and the live
            # -process check) can block the victim identity.
            shutil.rmtree(worktree, ignore_errors=True)
            worktree = ""
            scan_root = tempfile.mkdtemp(prefix="relaypatch-r13-scan-")
            saved_dir = verifiers_module._SANDBOX_LEASE_DIR
            saved_roots = verifiers_module._SANDBOX_SCAN_ROOTS
            verifiers_module._SANDBOX_LEASE_DIR = lease_dir
            verifiers_module._SANDBOX_SCAN_ROOTS = (scan_root,)
            try:
                uid2, _gid2, _s, _t, lease2 = \
                    verifiers_module._acquire_sandbox_outer_ids()
                try:
                    self.assertNotEqual(
                        uid2, victim_uid,
                        "second acquire reused uid 60000 while its "
                        "R11 lease is live and held")
                finally:
                    lease2.release()
                record = self._run_restricted_simple(
                    ["python3", "-c", "print('second')"])
                self.assertEqual(record["exit_code"], 0,
                                 record["stderr"])
                self.assertNotEqual(record["sandbox_outer_uid"],
                                    victim_uid,
                                    "second run reused uid 60000 "
                                    "while its R11 lease is live")
            finally:
                verifiers_module._SANDBOX_LEASE_DIR = saved_dir
                verifiers_module._SANDBOX_SCAN_ROOTS = saved_roots
                shutil.rmtree(scan_root, ignore_errors=True)
            leftover = self._r12_cleanup_driver(
                None, "", "", "", victim_uid, run_dirs_before)
            self.assertEqual(leftover, [],
                             "orphan cleanup left %r" % (leftover,))
        finally:
            self._r12_cleanup_driver(
                proc, driver_dir, worktree, lease_dir, victim_uid,
                run_dirs_before)

    @staticmethod
    def _r13_spawn_pidns_member(sleep_s=60):
        """Fork a real live process in a real child pid namespace.

        Returns (child_pid, grandchild_pid, pidns). The child
        unshares CLONE_NEWPID and forks the grandchild, which is
        the first process in the new namespace (NSpid depth 2 from
        the host) and sleeps; the child stays alive in the host
        pidns. The grandchild's namespace is a genuine child of
        the caller's -- the only kind the product ever records.
        Caller must call _r13_kill_pidns_member.
        """
        read_fd, write_fd = os.pipe()
        pid = os.fork()
        if pid == 0:
            try:
                os.close(read_fd)
                os.unshare(os.CLONE_NEWPID)
                grandchild = os.fork()
                if grandchild == 0:
                    time.sleep(sleep_s)
                    os._exit(0)
                os.write(write_fd, str(grandchild).encode())
                os.close(write_fd)
                time.sleep(sleep_s)
            except BaseException:  # noqa: BLE001 - child must exit
                pass
            os._exit(0)
        os.close(write_fd)
        # One read only: the grandchild inherits the write end and
        # holds it open while it sleeps, so reading until EOF would
        # block for the whole sleep. The pid is one short atomic
        # pipe write (< PIPE_BUF), so a single read returns it.
        data = os.read(read_fd, 32)
        os.close(read_fd)
        grandchild = int(data.decode())
        return pid, grandchild, os.readlink(
            "/proc/%d/ns/pid" % grandchild)

    @staticmethod
    def _r13_kill_pidns_member(child_pid, grandchild_pid):
        """SIGKILL the pidns pair and reap the child; never raises."""
        try:
            os.kill(grandchild_pid, signal.SIGKILL)
        except OSError:
            pass
        deadline = time.time() + 10
        while os.path.exists("/proc/%d" % grandchild_pid) \
                and time.time() < deadline:
            time.sleep(0.05)
        try:
            os.kill(child_pid, signal.SIGKILL)
        except OSError:
            pass
        try:
            os.waitpid(child_pid, 0)
        except OSError:
            pass

    @staticmethod
    def _r13_nspid_depth(pid):
        """NSpid level count of /proc/<pid>/status (test-side read).

        Deliberately independent of the product's _nspid_depth
        helper (which does not exist pre-fix): the test must fail
        pre-fix on the lease verdict, not error on a missing
        helper.
        """
        with open("/proc/%d/status" % pid, encoding="utf-8") as handle:
            for line in handle:
                if line.startswith("NSpid:"):
                    return len(line.split()[1:])
        return None

    def _r13_namespace_readlink_case(self, err_no):
        # R13-02 / acceptance 3, shared body for EACCES / EPERM /
        # EIO: a lease bound to a REAL child pid namespace (a live
        # member at NSpid depth 2, created by unshare -- the only
        # kind the product ever records) must be judged LIVE when
        # every namespace-symlink read fails. Pre-fix the scan
        # silently continues past every OSError and the lease goes
        # stale, so the assertions fail pre-fix. The member must
        # be in a child namespace, not the caller's own: a member
        # of the caller's own pidns shows NSpid depth 1, the same
        # as the foreign host processes whose symlinks are
        # routinely unreadable, so the depth rule could not tell
        # them apart.
        dead_caller = self._r13_dead_pid()
        dead_bootstrap = self._r13_dead_pid()
        child_pid, member_pid, pidns = self._r13_spawn_pidns_member()
        try:
            self.assertEqual(
                self._r13_nspid_depth(member_pid), 2,
                "pidns member is not nested (NSpid depth != 2)")
            self.assertNotEqual(
                pidns, os.readlink("/proc/self/ns/pid"),
                "member namespace is the caller's own, not a child")
            data = {"run_id": "r13-ns", "pid": dead_caller,
                    "expires": time.time() + 3600,
                    "sandbox_pid": dead_bootstrap,
                    "pidns": pidns}
            self.assertTrue(
                verifiers_module._sandbox_tree_alive(data),
                "control: bound lease with live namespace member "
                "did not report alive")
            lease_dir = tempfile.mkdtemp(prefix="relaypatch-r13-ns-")
            try:
                path = os.path.join(lease_dir, "uid-60000.lease")
                self._r13_write_lease(path, dict(data))
                self.assertFalse(
                    verifiers_module._lease_is_stale(path,
                                                     time.time()),
                    "control: bound lease with live members went "
                    "stale")
                restore = self._r13_patch_readlink_all_ns(err_no)
                try:
                    self.assertIsNone(
                        verifiers_module._sandbox_tree_alive(data),
                        "namespace scan with readlink errno %d "
                        "returned a verdict instead of unknown"
                        % err_no)
                    self.assertFalse(
                        verifiers_module._lease_is_stale(
                            path, time.time()),
                        "lease went STALE with namespace readlink "
                        "errno %d (incomplete scan read as death)"
                        % err_no)
                finally:
                    restore()
            finally:
                shutil.rmtree(lease_dir, ignore_errors=True)
        finally:
            self._r13_kill_pidns_member(child_pid, member_pid)

    def test_r13_namespace_readlink_eacces_fails_closed(self):
        self._r13_namespace_readlink_case(errno.EACCES)

    def test_r13_namespace_readlink_eperm_fails_closed(self):
        self._r13_namespace_readlink_case(errno.EPERM)

    def test_r13_namespace_readlink_eio_fails_closed(self):
        # EIO plus the provably-gone guard: an ENOENT readlink for
        # an entry that is provably absent right now is still
        # skipped (the _scan_entry_is_gone exception), so a fully
        # dead bound tree still reclaims.
        self._r13_namespace_readlink_case(errno.EIO)
        dead_caller = self._r13_dead_pid()
        dead_bootstrap = self._r13_dead_pid()
        data = {"run_id": "r13-ns-gone", "pid": dead_caller,
                "expires": time.time() + 3600,
                "sandbox_pid": dead_bootstrap,
                "pidns": "pid:[999999999]",
                "netns": "net:[999999999]"}
        real_readlink = os.readlink
        real_access = os.access
        target = "/proc/%d/ns/pid" % os.getpid()

        def _gone_readlink(path, *args, **kwargs):
            if path == target:
                raise FileNotFoundError(errno.ENOENT,
                                        os.strerror(errno.ENOENT),
                                        path)
            return real_readlink(path, *args, **kwargs)

        def _gone_access(path, mode, *args, **kwargs):
            if path == target:
                return False
            return real_access(path, mode, *args, **kwargs)

        os.readlink = _gone_readlink
        os.access = _gone_access
        try:
            self.assertFalse(
                verifiers_module._sandbox_tree_alive(data),
                "provably-vanished namespace entry stopped the "
                "dead-tree verdict")
        finally:
            os.readlink = real_readlink
            os.access = real_access

    def _r13_strict_scan_case(self, kind, err_no):
        # R13-03 / acceptance 4, shared body for the UID and GID
        # strict scans: one real live holder of 60000 whose
        # /proc/<pid>/status read fails must make the strict scan
        # return None (unknown), must make the holder look alive,
        # and must keep an expired R11 lease LIVE. Pre-fix the
        # unreadable entry is skipped, the scan returns a set
        # without 60000, the holder reads dead, and the lease goes
        # stale -- so the assertions fail pre-fix.
        holder = self._r13_spawn_uid_holder(60000)
        try:
            self.assertTrue(
                self._wait_until(
                    lambda: holder in self._pids_with_uid(60000), 15),
                "holder never became visible as uid 60000")
            dead_caller = self._r13_dead_pid()
            dead_bootstrap = self._r13_dead_pid()
            lease_dir = tempfile.mkdtemp(prefix="relaypatch-r13-ss-")
            try:
                fname = ("uid-60000.lease" if kind == "Uid"
                         else "gid-60000.lease")
                path = os.path.join(lease_dir, fname)
                content = {"run_id": "r13-strict", "pid": dead_caller,
                           "expires": time.time() - 3600,
                           "sandbox_pid": dead_bootstrap,
                           "renewals": 0}
                self._r13_write_lease(path, content)
                # Control (no injection): the scan sees 60000.
                live = verifiers_module._live_ids_in_proc_strict(kind)
                self.assertIsNotNone(live, "control scan is None")
                self.assertIn(60000, live,
                              "control strict scan misses the live "
                              "60000 holder")
                self.assertFalse(
                    verifiers_module._lease_identity_holder_dead(path),
                    "control: live holder read as dead")
                # Post-fix the unknown-tree path plus the holder
                # check keep the expired R11 lease live even
                # without injection; pre-fix the tree verdict is
                # False and the lease goes stale here too.
                self.assertFalse(
                    verifiers_module._lease_is_stale(path,
                                                     time.time()),
                    "expired R11 lease went stale while 60000 is "
                    "held by a live process")
                target = "/proc/%d/status" % holder
                restore = self._r13_patch_verifiers_open(target,
                                                         err_no)
                try:
                    self.assertIsNone(
                        verifiers_module._live_ids_in_proc_strict(
                            kind),
                        "strict %s scan with one status read "
                        "failing (errno %d) returned a set instead "
                        "of unknown" % (kind, err_no))
                    self.assertFalse(
                        verifiers_module._lease_identity_holder_dead(
                            path),
                        "holder read as dead with one status read "
                        "failing (errno %d)" % err_no)
                    self.assertFalse(
                        verifiers_module._lease_is_stale(
                            path, time.time()),
                        "lease went STALE with one status read "
                        "failing (errno %d)" % err_no)
                finally:
                    restore()
            finally:
                shutil.rmtree(lease_dir, ignore_errors=True)
        finally:
            self._r13_kill_holder(holder)

    def test_r13_strict_uid_scan_single_entry_eacces_returns_unknown(
            self):
        self._r13_strict_scan_case("Uid", errno.EACCES)

    def test_r13_strict_uid_scan_single_entry_eperm_returns_unknown(
            self):
        self._r13_strict_scan_case("Uid", errno.EPERM)

    def test_r13_strict_uid_scan_single_entry_eio_returns_unknown(
            self):
        self._r13_strict_scan_case("Uid", errno.EIO)
        # Provably-gone guard (folded in): an ENOENT status read
        # for an entry that is provably absent right now is still
        # skipped, so the scan completes instead of returning
        # None. The entry is simulated by patching the existence
        # probe, exactly as _scan_entry_is_gone consults it.
        holder = self._r13_spawn_uid_holder(60000)
        try:
            self.assertTrue(
                self._wait_until(
                    lambda: holder in self._pids_with_uid(60000), 15),
                "guard holder never became visible as uid 60000")
            target = "/proc/%d/status" % holder
            real_open = open
            real_access = os.access

            def _gone_open(path, *args, **kwargs):
                if isinstance(path, str) and path == target:
                    raise FileNotFoundError(
                        errno.ENOENT, os.strerror(errno.ENOENT), path)
                return real_open(path, *args, **kwargs)

            def _gone_access(path, mode, *args, **kwargs):
                if path == target:
                    return False
                return real_access(path, mode, *args, **kwargs)

            had_attr = hasattr(verifiers_module, "open")
            saved_open = getattr(verifiers_module, "open", None)
            verifiers_module.open = _gone_open
            os.access = _gone_access
            try:
                scanned = verifiers_module._live_ids_in_proc_strict(
                    "Uid")
                self.assertIsNotNone(
                    scanned,
                    "provably-vanished status entry made the "
                    "strict scan unknown")
            finally:
                if had_attr:
                    verifiers_module.open = saved_open
                else:
                    try:
                        delattr(verifiers_module, "open")
                    except AttributeError:
                        pass
                os.access = real_access
        finally:
            self._r13_kill_holder(holder)

    def test_r13_strict_gid_scan_single_entry_eacces_returns_unknown(
            self):
        self._r13_strict_scan_case("Gid", errno.EACCES)

    def test_r13_strict_gid_scan_single_entry_eperm_returns_unknown(
            self):
        self._r13_strict_scan_case("Gid", errno.EPERM)

    # --- R14 (GPT R13 §一/§四): the two fail-opens R13 left in the
    # real allocation path. R14-01/R14-02: an R11 lease that bound a
    # sandbox_pid is not a never-bound lease, and a live caller plus
    # an expired lease must not go stale on expiry+grace alone --
    # staleness needs the tree provably dead (complete scan) AND no
    # live holder. R14-03/R14-05: the allocation scan itself
    # (_uid_in_use / _gid_in_use / _id_usable, fed by
    # _live_ids_in_proc) must fail closed -- one unreadable status
    # entry, or an unlistable /proc, is unknown, never "nobody
    # holds it". Every test below drives the REAL _acquire_one_id
    # (not just _uid_in_use or _lease_is_stale); the direct
    # judgements are the pre-fix discriminators where the live
    # -process check would otherwise mask the lease bug (the R13-04
    # pattern). Tests R14-02-case-2 and the never-bound pin pass on
    # R13 too and pin behaviour the fix must not break. ---

    @staticmethod
    def _r14_patch_listdir_proc(err_no):
        """Fail os.listdir("/proc") only; returns a restore callable.

        Mirrors the R12 _lease_is_stale injection: every other
        listdir call passes through untouched.
        """
        real_listdir = os.listdir

        def _failing(path, *args, **kwargs):
            if path == "/proc":
                raise OSError(err_no, os.strerror(err_no), path)
            return real_listdir(path, *args, **kwargs)

        os.listdir = _failing

        def _restore():
            os.listdir = real_listdir

        return _restore

    @staticmethod
    def _r14_patch_lease_dir(lease_dir):
        """Point the product lease dir at lease_dir; restore callable."""
        saved = verifiers_module._SANDBOX_LEASE_DIR
        verifiers_module._SANDBOX_LEASE_DIR = lease_dir

        def _restore():
            verifiers_module._SANDBOX_LEASE_DIR = saved

        return _restore

    def _r14_try_acquire(self, kind, run_id):
        """Real _acquire_one_id; (result, error).

        result is (id, source, path) or None; error is the
        RelayError or None. The caller owns any lease file the
        successful acquire created (unlink result[2]).
        """
        try:
            result = verifiers_module._acquire_one_id(
                kind, set(), run_id, time.time())
            return result, None
        except verifiers_module.RelayError as exc:
            return None, exc

    @staticmethod
    def _r14_read_lease_run_id(path):
        """run_id a lease file names, or None when unreadable."""
        try:
            with open(path, encoding="utf-8") as handle:
                return json.load(handle).get("run_id")
        except (OSError, ValueError):
            return None

    def _r14_r11_lease_case(self, caller_pid, expired=True,
                            with_holder=True):
        """Shared body for the R11-lease acquire cases (1, 2, 10, 11).

        Writes a real R11-format uid-60000 lease (run_id, pid,
        expires, sandbox_pid, renewals -- no pidns/netns) into a
        fresh lease dir, optionally with a real live uid-60000
        holder, then returns (lease_dir, lease_path, holder_pid).
        caller_pid is the lease's recorded caller: os.getpid()
        for a live caller, a dead pid for a dead caller. The
        caller must kill the holder and remove the lease dir.
        """
        lease_dir = tempfile.mkdtemp(prefix="relaypatch-r14-r11-")
        dead_bootstrap = self._r13_dead_pid()
        holder = None
        if with_holder:
            holder = self._r13_spawn_uid_holder(60000)
            self.assertTrue(
                self._wait_until(
                    lambda: holder in self._pids_with_uid(60000), 15),
                "holder never became visible as uid 60000")
        path = os.path.join(lease_dir, "uid-60000.lease")
        content = {"run_id": "r14-victim", "pid": caller_pid,
                   "expires": time.time() - 3600 if expired
                   else time.time() + 3600,
                   "sandbox_pid": dead_bootstrap, "renewals": 0}
        self._r13_write_lease(path, content)
        return lease_dir, path, holder

    def test_r14_r11_lease_caller_alive_expired_live_holder_not_stale(
            self):
        # R14-01/R14-02, GPT required regression 1: R11 lease,
        # caller ALIVE, bootstrap dead, lease expired, a real UID
        # 60000 holder alive. The lease must stay LIVE and the real
        # _acquire_one_id must not take uid 60000. Pre-fix the
        # caller-alive branch returns expiry+grace alone, so the
        # direct stale assertion fails pre-fix (the acquire
        # assertion is masked pre-fix by the independent live
        # -process check, as in the R13-04 test -- the lease
        # judgement is the discriminator, the acquire is the
        # end-to-end outcome).
        lease_dir, path, holder = self._r14_r11_lease_case(
            os.getpid(), expired=True, with_holder=True)
        try:
            self.assertFalse(
                verifiers_module._lease_is_stale(path, time.time()),
                "R11 lease went STALE with a live caller, dead "
                "bootstrap, expired lease and a live uid 60000 "
                "holder")
            self.assertIn(
                60000,
                verifiers_module._live_ids_in_proc_strict("Uid")
                or set(),
                "strict scan does not see the live 60000 holder")
            restore = self._r14_patch_lease_dir(lease_dir)
            try:
                result, error = self._r14_try_acquire(
                    "uid", "r14-second-run")
                self.assertIsNone(
                    error, "second acquire refused: %r" % (error,))
                self.assertIsNotNone(result, "acquire returned nothing")
                self.assertNotEqual(
                    result[0], 60000,
                    "second acquire reused uid 60000 while its R11 "
                    "lease is live and held")
                self.assertEqual(
                    self._r14_read_lease_run_id(path), "r14-victim",
                    "victim R11 lease was reclaimed by the second "
                    "acquire")
                try:
                    os.unlink(result[2])
                except OSError:
                    pass
            finally:
                restore()
        finally:
            if holder is not None:
                self._r13_kill_holder(holder)
            shutil.rmtree(lease_dir, ignore_errors=True)

    def test_r14_r11_lease_caller_dead_expired_live_holder_not_stale(
            self):
        # R14-02, GPT required regression 2: R11 lease, caller
        # DEAD, bootstrap dead, lease expired, a real UID 60000
        # holder alive. Must stay LIVE and the real _acquire_one_id
        # must not take uid 60000. This already held on R13 (the
        # R13-03 strict holder check in the caller-dead path); it
        # pins that path against the R14 restructure of
        # _lease_is_stale -- it passes pre-fix and must keep
        # passing post-fix.
        dead_caller = self._r13_dead_pid()
        lease_dir, path, holder = self._r14_r11_lease_case(
            dead_caller, expired=True, with_holder=True)
        try:
            self.assertFalse(
                verifiers_module._lease_is_stale(path, time.time()),
                "R11 lease went STALE with a dead caller and a "
                "live uid 60000 holder")
            restore = self._r14_patch_lease_dir(lease_dir)
            try:
                result, error = self._r14_try_acquire(
                    "uid", "r14-second-run")
                self.assertIsNone(
                    error, "second acquire refused: %r" % (error,))
                self.assertIsNotNone(result, "acquire returned nothing")
                self.assertNotEqual(
                    result[0], 60000,
                    "second acquire reused uid 60000 while its R11 "
                    "lease is live and held")
                self.assertEqual(
                    self._r14_read_lease_run_id(path), "r14-victim",
                    "victim R11 lease was reclaimed by the second "
                    "acquire")
                try:
                    os.unlink(result[2])
                except OSError:
                    pass
            finally:
                restore()
        finally:
            if holder is not None:
                self._r13_kill_holder(holder)
            shutil.rmtree(lease_dir, ignore_errors=True)

    def test_r14_r11_lease_caller_alive_expired_no_holder_stays_live(
            self):
        # R14-02, the sharp end: R11 lease, caller ALIVE,
        # bootstrap dead, lease expired, NO live holder at all.
        # The lease must STILL stay LIVE: with no namespaces the
        # tree can never be proven dead (_sandbox_tree_alive is
        # None, never False), so the R14-02 rule (tree provably
        # dead AND no live holder) can never be met while the
        # caller lives -- expiry+grace alone must not reclaim it.
        # Pre-fix the caller-alive branch returns stale and the
        # real acquire takes 60000, so both the direct assertion
        # and the end-to-end acquire fail pre-fix. This pins the
        # availability cost of the fix: reclaim of a bound lease
        # waits for its caller to die.
        lease_dir, path, holder = self._r14_r11_lease_case(
            os.getpid(), expired=True, with_holder=False)
        self.assertIsNone(holder, "no-holder case spawned a holder")
        try:
            self.assertFalse(
                verifiers_module._lease_is_stale(path, time.time()),
                "bound R11 lease went STALE on expiry+grace alone "
                "while its caller is still alive")
            restore = self._r14_patch_lease_dir(lease_dir)
            try:
                result, error = self._r14_try_acquire(
                    "uid", "r14-second-run")
                self.assertIsNone(
                    error, "second acquire refused: %r" % (error,))
                self.assertIsNotNone(result, "acquire returned nothing")
                self.assertNotEqual(
                    result[0], 60000,
                    "second acquire reused uid 60000 from a bound "
                    "R11 lease whose caller is still alive")
                self.assertEqual(
                    self._r14_read_lease_run_id(path), "r14-victim",
                    "victim R11 lease was reclaimed by the second "
                    "acquire")
                try:
                    os.unlink(result[2])
                except OSError:
                    pass
            finally:
                restore()
        finally:
            shutil.rmtree(lease_dir, ignore_errors=True)

    def test_r14_r11_lease_caller_alive_never_bound_expired_goes_stale(
            self):
        # R14-01 pin (passes pre-fix and post-fix): the ONLY lease
        # the caller-alive expiry+grace rule may still reclaim is
        # a TRULY never-bound one -- no sandbox_pid, no pidns, no
        # netns (a run killed before its first sandbox start). The
        # real acquire must then take uid 60000.
        lease_dir = tempfile.mkdtemp(prefix="relaypatch-r14-never-")
        try:
            path = os.path.join(lease_dir, "uid-60000.lease")
            content = {"run_id": "r14-never-bound",
                       "pid": os.getpid(),
                       "expires": time.time() - 3600, "renewals": 0}
            self._r13_write_lease(path, content)
            self.assertTrue(
                verifiers_module._lease_is_stale(path, time.time()),
                "truly never-bound lease did not go stale past "
                "expiry+grace")
            restore = self._r14_patch_lease_dir(lease_dir)
            try:
                result, error = self._r14_try_acquire(
                    "uid", "r14-second-run")
                self.assertIsNone(
                    error, "acquire refused: %r" % (error,))
                self.assertIsNotNone(result, "acquire returned nothing")
                self.assertEqual(
                    result[0], 60000,
                    "never-bound expired lease did not free uid "
                    "60000 (got %r)" % (result,))
                self.assertEqual(
                    self._r14_read_lease_run_id(path),
                    "r14-second-run",
                    "acquire did not reclaim the never-bound lease")
                try:
                    os.unlink(result[2])
                except OSError:
                    pass
            finally:
                restore()
        finally:
            shutil.rmtree(lease_dir, ignore_errors=True)

    def _r14_acquire_unreadable_holder_case(self, kind, err_no):
        # R14-03/R14-04, GPT required regressions 3 (uid) and 4
        # (gid), shared body for EACCES / EPERM / EIO: a real live
        # holder of 60000 whose /proc/<pid>/status read fails must
        # make the allocation scan UNKNOWN (_live_ids_in_proc None,
        # _uid/_gid_in_use None, _id_usable False) and the REAL
        # _acquire_one_id must refuse -- it cannot prove any
        # candidate free while the scan is incomplete, so the
        # whole allocation is refused (RelayError), not just
        # 60000 skipped. Pre-fix the best-effort scan skips the
        # unreadable entry, _uid/_gid_in_use return False,
        # _id_usable returns True and the real acquire takes
        # 60000, so the direct assertions and the acquire all fail
        # pre-fix.
        map_path = ("/proc/self/uid_map" if kind == "uid"
                    else "/proc/self/gid_map")
        map_kind = "Uid" if kind == "uid" else "Gid"
        in_use = (verifiers_module._uid_in_use if kind == "uid"
                  else verifiers_module._gid_in_use)
        holder = self._r13_spawn_uid_holder(60000)
        try:
            self.assertTrue(
                self._wait_until(
                    lambda: holder in self._pids_with_uid(60000), 15),
                "holder never became visible as uid 60000")
            lease_dir = tempfile.mkdtemp(prefix="relaypatch-r14-au-")
            try:
                ranges = verifiers_module._mappable_ranges(map_path)
                # Control (no injection): the scan sees 60000.
                self.assertIn(
                    60000,
                    verifiers_module._live_ids_in_proc(map_kind)
                    or set(),
                    "control allocation scan misses the live 60000 "
                    "holder")
                self.assertTrue(
                    in_use(60000),
                    "control: live 60000 holder not reported in use")
                self.assertFalse(
                    verifiers_module._id_usable(kind, 60000, set(),
                                                ranges),
                    "control: live 60000 holder reported usable")
                target = "/proc/%d/status" % holder
                restore_open = self._r13_patch_verifiers_open(
                    target, err_no)
                restore_dir = self._r14_patch_lease_dir(lease_dir)
                try:
                    self.assertIsNone(
                        verifiers_module._live_ids_in_proc(map_kind),
                        "allocation scan with one status read "
                        "failing (errno %d) returned a set instead "
                        "of unknown" % err_no)
                    self.assertIsNone(
                        in_use(60000),
                        "in-use check with one status read failing "
                        "(errno %d) returned a verdict instead of "
                        "unknown" % err_no)
                    self.assertFalse(
                        verifiers_module._id_usable(
                            kind, 60000, set(), ranges),
                        "candidate 60000 reported usable with one "
                        "status read failing (errno %d)" % err_no)
                    with self.assertRaises(
                            verifiers_module.RelayError):
                        verifiers_module._acquire_one_id(
                            kind, set(), "r14-second-run", time.time())
                    self.assertFalse(
                        os.path.exists(os.path.join(
                            lease_dir,
                            "%s-60000.lease" % kind)),
                        "acquire created a 60000 lease while the "
                        "allocation scan was unknown (errno %d)"
                        % err_no)
                finally:
                    restore_dir()
                    restore_open()
            finally:
                shutil.rmtree(lease_dir, ignore_errors=True)
        finally:
            self._r13_kill_holder(holder)

    def test_r14_acquire_uid_single_status_eacces_refuses_60000(self):
        self._r14_acquire_unreadable_holder_case("uid", errno.EACCES)

    def test_r14_acquire_uid_single_status_eperm_refuses_60000(self):
        self._r14_acquire_unreadable_holder_case("uid", errno.EPERM)

    def test_r14_acquire_uid_single_status_eio_refuses_60000(self):
        self._r14_acquire_unreadable_holder_case("uid", errno.EIO)

    def test_r14_acquire_gid_single_status_eacces_refuses_60000(self):
        self._r14_acquire_unreadable_holder_case("gid", errno.EACCES)

    def test_r14_acquire_gid_single_status_eperm_refuses_60000(self):
        self._r14_acquire_unreadable_holder_case("gid", errno.EPERM)

    def test_r14_acquire_gid_single_status_eio_refuses_60000(self):
        self._r14_acquire_unreadable_holder_case("gid", errno.EIO)

    def test_r14_never_bound_lease_live_while_foreign_holder_alive(
            self):
        # R14-06, never-bound branch: a TRULY never-bound lease
        # (no sandbox_pid, no namespaces), caller alive, expired,
        # but a live foreign process holds uid 60000. The lease
        # must stay LIVE: expiry+grace alone never proves the
        # identity free. Pre-fix the caller-alive branch returns
        # stale on expiry+grace alone, so the direct assertion
        # fails pre-fix; the real acquire (which returns 60001 in
        # both cases, the holder blocking 60000 through
        # _id_usable) is the end-to-end outcome, as in R13-04.
        lease_dir = tempfile.mkdtemp(prefix="relaypatch-r14-nb-")
        holder = self._r13_spawn_uid_holder(60000)
        try:
            self.assertTrue(
                self._wait_until(
                    lambda: holder in self._pids_with_uid(60000), 15),
                "holder never became visible as uid 60000")
            path = os.path.join(lease_dir, "uid-60000.lease")
            content = {"run_id": "r14-never-bound-holder",
                       "pid": os.getpid(),
                       "expires": time.time() - 3600, "renewals": 0}
            self._r13_write_lease(path, content)
            self.assertFalse(
                verifiers_module._lease_is_stale(path, time.time()),
                "never-bound lease went STALE past expiry+grace "
                "while a live process holds uid 60000")
            restore = self._r14_patch_lease_dir(lease_dir)
            try:
                result, error = self._r14_try_acquire(
                    "uid", "r14-second-run")
                self.assertIsNone(
                    error, "second acquire refused: %r" % (error,))
                self.assertIsNotNone(result, "acquire returned nothing")
                self.assertNotEqual(
                    result[0], 60000,
                    "second acquire reused uid 60000 while a live "
                    "process holds it")
                self.assertEqual(
                    self._r14_read_lease_run_id(path),
                    "r14-never-bound-holder",
                    "lease was reclaimed by the second acquire")
                try:
                    os.unlink(result[2])
                except OSError:
                    pass
            finally:
                restore()
        finally:
            self._r13_kill_holder(holder)
            shutil.rmtree(lease_dir, ignore_errors=True)

    def test_r14_bound_dead_tree_live_while_foreign_holder_alive(
            self):
        # R14-06, tree-proven-dead branch: a BOUND lease (fake
        # namespaces no process belongs to), caller dead,
        # bootstrap dead, expired, but a live foreign process
        # holds uid 60000. The complete namespace scan proves the
        # TREE dead, not that no foreign process holds the
        # identity -- the lease must stay LIVE until the strict
        # scan confirms no live holder. Pre-fix the tree-False +
        # caller-dead branch returns stale unconditionally, so
        # the direct assertion fails pre-fix. Control: with no
        # holder the same lease DOES go stale (reclaim still
        # works).
        dead_caller = self._r13_dead_pid()
        dead_bootstrap = self._r13_dead_pid()
        lease_dir = tempfile.mkdtemp(prefix="relaypatch-r14-bd-")
        holder = self._r13_spawn_uid_holder(60000)
        try:
            self.assertTrue(
                self._wait_until(
                    lambda: holder in self._pids_with_uid(60000), 15),
                "holder never became visible as uid 60000")
            path = os.path.join(lease_dir, "uid-60000.lease")
            content = {"run_id": "r14-bound-dead-tree",
                       "pid": dead_caller,
                       "expires": time.time() - 3600,
                       "sandbox_pid": dead_bootstrap,
                       "pidns": "pid:[999999999]",
                       "netns": "net:[999999999]", "renewals": 0}
            self._r13_write_lease(path, content)
            self.assertFalse(
                verifiers_module._sandbox_tree_alive(
                    self._r12_read_lease(path)),
                "bound lease with no namespace member did not "
                "prove its tree dead (scan incomplete?)")
            self.assertFalse(
                verifiers_module._lease_is_stale(path, time.time()),
                "dead-tree lease went STALE while a live foreign "
                "process holds uid 60000")
            restore = self._r14_patch_lease_dir(lease_dir)
            try:
                result, error = self._r14_try_acquire(
                    "uid", "r14-second-run")
                self.assertIsNone(
                    error, "second acquire refused: %r" % (error,))
                self.assertIsNotNone(result, "acquire returned nothing")
                self.assertNotEqual(
                    result[0], 60000,
                    "second acquire reused uid 60000 while a live "
                    "process holds it")
                self.assertEqual(
                    self._r14_read_lease_run_id(path),
                    "r14-bound-dead-tree",
                    "lease was reclaimed by the second acquire")
                try:
                    os.unlink(result[2])
                except OSError:
                    pass
            finally:
                restore()
        finally:
            self._r13_kill_holder(holder)
            shutil.rmtree(lease_dir, ignore_errors=True)
        # Control (no holder): the same dead-tree lease goes stale.
        lease_dir2 = tempfile.mkdtemp(prefix="relaypatch-r14-bd2-")
        try:
            path2 = os.path.join(lease_dir2, "uid-60000.lease")
            content2 = {"run_id": "r14-bound-dead-tree",
                        "pid": dead_caller,
                        "expires": time.time() - 3600,
                        "sandbox_pid": dead_bootstrap,
                        "pidns": "pid:[999999999]",
                        "netns": "net:[999999999]", "renewals": 0}
            self._r13_write_lease(path2, content2)
            self.assertTrue(
                verifiers_module._lease_is_stale(path2, time.time()),
                "dead-tree lease with no live holder never became "
                "stale")
        finally:
            shutil.rmtree(lease_dir2, ignore_errors=True)

    def test_r14_acquire_proc_listdir_failure_refuses_allocation(
            self):
        # R14-05, GPT required regression 5: /proc as a whole
        # cannot be listed. The allocation scan must be unknown
        # (_live_ids_in_proc None, _uid_in_use None) and the REAL
        # _acquire_one_id must refuse both uid and gid -- an
        # unlistable /proc is never read as "nobody holds
        # anything". Pre-fix the best-effort scan returns an empty
        # set and the real acquire takes 60000.
        lease_dir = tempfile.mkdtemp(prefix="relaypatch-r14-pl-")
        try:
            restore = self._r14_patch_listdir_proc(errno.EACCES)
            restore_dir = self._r14_patch_lease_dir(lease_dir)
            try:
                self.assertIsNone(
                    verifiers_module._live_ids_in_proc("Uid"),
                    "allocation scan with unlistable /proc returned "
                    "a set instead of unknown")
                self.assertIsNone(
                    verifiers_module._live_ids_in_proc("Gid"),
                    "gid allocation scan with unlistable /proc "
                    "returned a set instead of unknown")
                self.assertIsNone(
                    verifiers_module._uid_in_use(60000),
                    "uid in-use check with unlistable /proc "
                    "returned a verdict instead of unknown")
                self.assertIsNone(
                    verifiers_module._gid_in_use(60000),
                    "gid in-use check with unlistable /proc "
                    "returned a verdict instead of unknown")
                with self.assertRaises(verifiers_module.RelayError):
                    verifiers_module._acquire_one_id(
                        "uid", set(), "r14-second-run", time.time())
                with self.assertRaises(verifiers_module.RelayError):
                    verifiers_module._acquire_one_id(
                        "gid", set(), "r14-second-run", time.time())
                self.assertFalse(
                    os.path.exists(os.path.join(
                        lease_dir, "uid-60000.lease")),
                    "acquire created a uid 60000 lease with "
                    "unlistable /proc")
                self.assertFalse(
                    os.path.exists(os.path.join(
                        lease_dir, "gid-60000.lease")),
                    "acquire created a gid 60000 lease with "
                    "unlistable /proc")
            finally:
                restore_dir()
                restore()
        finally:
            shutil.rmtree(lease_dir, ignore_errors=True)

    # --- R15-01 (GPT R14 §一/§三, P1-R8-02): sandbox_pid liveness
    # UNKNOWN must stay LIVE. _pid_alive_strict() is tri-state
    # (True = alive, False = provably dead, None = undeterminable),
    # but the caller-dead, no-namespace, old-format branch of
    # _lease_is_stale() only tested truthiness, so a None (a
    # /proc/<sandbox_pid>/stat read failure) fell through to the
    # expiry check and the holder scan and the lease went STALE
    # while its bootstrap might still be alive. All five tests run
    # the REAL _acquire_one_id() with the candidate list forced to
    # the single candidate [(60000, "forced-test-candidate")] (the
    # same seam GPT's R14 repro used): the acquire must then either
    # take uid 60000 or refuse outright (RelayError), never take a
    # different id and hide the reclaim. ---

    @staticmethod
    def _r15_spawn_sandbox_sleeper(sleep_s=120):
        """Fork a plain live sleeper to play sandbox_pid.

        It runs as root and holds no uid 60000 -- it is only a
        live pid whose /proc/<pid>/stat can be fault-injected.
        Returns the child pid; the caller must SIGKILL + reap it.
        """
        pid = os.fork()
        if pid == 0:
            try:
                time.sleep(sleep_s)
            except BaseException:  # noqa: BLE001 - child must exit
                pass
            os._exit(0)
        return pid

    @staticmethod
    def _r15_patch_candidates_60000():
        """Force _candidate_ids to the single forced candidate.

        Returns a restore callable. The forced source string
        "forced-test-candidate" is the one GPT's R14 repro
        reported; a single candidate makes the acquire decisive
        (take 60000 or refuse), exactly as in the repro.
        """
        saved = verifiers_module._candidate_ids
        verifiers_module._candidate_ids = (
            lambda kind: [(60000, "forced-test-candidate")])

        def _restore():
            verifiers_module._candidate_ids = saved

        return _restore

    def _r15_unknown_liveness_case(self, err_no):
        # R15-01, GPT required regressions 1-3 (EACCES / EPERM /
        # EIO), shared body: caller DEAD, R11 lease expired, a
        # real live sandbox_pid, /proc/<sandbox_pid>/stat read
        # fails with err_no, NO live UID 60000 holder. Under the
        # injection _pid_alive_strict(sandbox_pid) is None and
        # _sandbox_tree_alive() is None. The lease must stay LIVE
        # and the REAL _acquire_one_id() must refuse (RelayError)
        # -- an unreadable stat cannot prove the bootstrap dead.
        # Pre-fix the branch only checks truthiness, so
        # _lease_is_stale() returns True and the real acquire
        # takes uid 60000: the stale assertion and the acquire
        # both fail pre-fix.
        dead_caller = self._r13_dead_pid()
        sandbox_pid = self._r15_spawn_sandbox_sleeper()
        lease_dir = tempfile.mkdtemp(prefix="relaypatch-r15-unk-")
        try:
            path = os.path.join(lease_dir, "uid-60000.lease")
            content = {"run_id": "r15-victim", "pid": dead_caller,
                       "expires": time.time() - 3600,
                       "sandbox_pid": sandbox_pid, "renewals": 0}
            self._r13_write_lease(path, content)
            target = "/proc/%d/stat" % sandbox_pid
            restore_open = self._r13_patch_verifiers_open(
                target, err_no)
            restore_dir = self._r14_patch_lease_dir(lease_dir)
            restore_cands = self._r15_patch_candidates_60000()
            try:
                # Control facts under the injection: the sandbox
                # pid is really alive (kill 0), but its liveness
                # reads as unknown and the tree as undeterminable.
                try:
                    os.kill(sandbox_pid, 0)
                    still_running = True
                except OSError:
                    still_running = False
                self.assertTrue(
                    still_running,
                    "sandbox sleeper died before the acquire "
                    "(errno %d)" % err_no)
                self.assertIsNone(
                    verifiers_module._pid_alive_strict(sandbox_pid),
                    "injected /proc/<sandbox_pid>/stat failure "
                    "(errno %d) did not read as liveness None"
                    % err_no)
                self.assertIsNone(
                    verifiers_module._sandbox_tree_alive(
                        verifiers_module._read_lease(path)),
                    "tree liveness was not None under the stat "
                    "injection (errno %d)" % err_no)
                self.assertFalse(
                    verifiers_module._lease_is_stale(
                        path, time.time()),
                    "R11 lease went STALE with dead caller, "
                    "expired lease, no holder, and sandbox_pid "
                    "liveness UNKNOWN (errno %d)" % err_no)
                with self.assertRaises(verifiers_module.RelayError):
                    verifiers_module._acquire_one_id(
                        "uid", set(), "r15-second-run", time.time())
                self.assertEqual(
                    self._r14_read_lease_run_id(path), "r15-victim",
                    "victim R11 lease was reclaimed by the second "
                    "acquire (errno %d)" % err_no)
            finally:
                restore_cands()
                restore_dir()
                restore_open()
        finally:
            self._r13_kill_holder(sandbox_pid)
            shutil.rmtree(lease_dir, ignore_errors=True)

    def test_r15_sandbox_pid_stat_eacces_stays_live(self):
        self._r15_unknown_liveness_case(errno.EACCES)

    def test_r15_sandbox_pid_stat_eperm_stays_live(self):
        self._r15_unknown_liveness_case(errno.EPERM)

    def test_r15_sandbox_pid_stat_eio_stays_live(self):
        self._r15_unknown_liveness_case(errno.EIO)

    def test_r15_caller_dead_no_holder_expired_not_reclaimed(self):
        # R15-01, GPT required regression 4: the verbatim GPT R14
        # repro end-to-end. Caller DEAD, R11 lease expired, NO
        # live UID 60000 holder, sandbox_pid alive, and
        # /proc/<sandbox_pid>/stat injected EACCES (the exact
        # repro condition: liveness None, tree None, strict scan
        # sees no 60000 holder). The REAL _acquire_one_id() must
        # refuse (RelayError) and the victim lease must keep its
        # run_id -- IDENTITY_REUSED_WHILE_SANDBOX_PID_LIVENESS_
        # UNKNOWN must be False. Pre-fix _lease_is_stale()
        # returns True and the real acquire takes uid 60000 as
        # (60000, 'forced-test-candidate'), so both the stale
        # assertion and the acquire fail pre-fix. (Without the
        # stat injection this case would already pass pre-fix --
        # a live sandbox_pid proves life -- so the injection is
        # what makes this the repro, not a pin.)
        dead_caller = self._r13_dead_pid()
        sandbox_pid = self._r15_spawn_sandbox_sleeper()
        lease_dir = tempfile.mkdtemp(prefix="relaypatch-r15-e2e-")
        try:
            path = os.path.join(lease_dir, "uid-60000.lease")
            content = {"run_id": "r15-victim", "pid": dead_caller,
                       "expires": time.time() - 3600,
                       "sandbox_pid": sandbox_pid, "renewals": 0}
            self._r13_write_lease(path, content)
            target = "/proc/%d/stat" % sandbox_pid
            restore_open = self._r13_patch_verifiers_open(
                target, errno.EACCES)
            restore_dir = self._r14_patch_lease_dir(lease_dir)
            restore_cands = self._r15_patch_candidates_60000()
            try:
                self.assertTrue(
                    verifiers_module._pid_alive_strict(
                        dead_caller) is False,
                    "caller_pid_dead is not True")
                try:
                    os.kill(sandbox_pid, 0)
                    still_running = True
                except OSError:
                    still_running = False
                self.assertTrue(
                    still_running,
                    "sandbox_pid_still_running is not True")
                self.assertIsNone(
                    verifiers_module._pid_alive_strict(sandbox_pid),
                    "sandbox_pid_liveness is not None")
                self.assertIsNone(
                    verifiers_module._sandbox_tree_alive(
                        verifiers_module._read_lease(path)),
                    "tree_alive is not None")
                live_uids = verifiers_module._live_ids_in_proc_strict(
                    "Uid")
                self.assertFalse(
                    bool(live_uids is not None
                         and 60000 in live_uids),
                    "strict_scan_sees_candidate_uid is not False")
                self.assertFalse(
                    verifiers_module._lease_is_stale(
                        path, time.time()),
                    "lease_stale is not False")
                with self.assertRaises(verifiers_module.RelayError):
                    verifiers_module._acquire_one_id(
                        "uid", set(), "second-run", time.time())
                self.assertEqual(
                    self._r14_read_lease_run_id(path), "r15-victim",
                    "victim_lease_run_id_after is not r15-victim: "
                    "the identity was reused while sandbox_pid "
                    "liveness was unknown")
            finally:
                restore_cands()
                restore_dir()
                restore_open()
        finally:
            self._r13_kill_holder(sandbox_pid)
            shutil.rmtree(lease_dir, ignore_errors=True)

    def test_r15_sandbox_pid_dead_expired_still_reclaimed(self):
        # R15-01, GPT required regression 5: the behaviour that
        # MUST be kept, not a pin. Caller DEAD, sandbox_pid
        # PROVABLY dead, NO live holder, R11 lease expired: the
        # lease must go STALE and the REAL _acquire_one_id() must
        # take uid 60000 as (60000, 'forced-test-candidate').
        # This passes pre-fix (the old code already continued on
        # a falsy liveness) and must keep passing post-fix -- if
        # it failed pre-fix, the scaffold (not the product) would
        # be wrong. The fix only adds the None case to LIVE; a
        # False liveness still allows reclaim.
        dead_caller = self._r13_dead_pid()
        dead_bootstrap = self._r13_dead_pid()
        lease_dir = tempfile.mkdtemp(prefix="relaypatch-r15-rec-")
        try:
            path = os.path.join(lease_dir, "uid-60000.lease")
            content = {"run_id": "r15-victim", "pid": dead_caller,
                       "expires": time.time() - 3600,
                       "sandbox_pid": dead_bootstrap, "renewals": 0}
            self._r13_write_lease(path, content)
            self.assertIs(
                verifiers_module._pid_alive_strict(dead_bootstrap),
                False,
                "dead sandbox_pid did not read as provably dead")
            self.assertTrue(
                verifiers_module._lease_is_stale(path, time.time()),
                "expired R11 lease with dead caller and provably "
                "dead sandbox_pid did not go stale")
            restore_dir = self._r14_patch_lease_dir(lease_dir)
            restore_cands = self._r15_patch_candidates_60000()
            try:
                result = verifiers_module._acquire_one_id(
                    "uid", set(), "r15-second-run", time.time())
                self.assertEqual(
                    (result[0], result[1]),
                    (60000, "forced-test-candidate"),
                    "dead-bootstrap expired lease did not free uid "
                    "60000 (got %r)" % (result,))
                self.assertEqual(
                    self._r14_read_lease_run_id(path),
                    "r15-second-run",
                    "acquire did not reclaim the dead-bootstrap "
                    "expired lease")
            finally:
                restore_cands()
                restore_dir()
        finally:
            shutil.rmtree(lease_dir, ignore_errors=True)

    # --- R12-04: deterministic startup-window death tests and
    # surviving-orphan identity protection. None of these waits for
    # the tree to stabilise before killing the caller (the R11
    # _caller_death_scenario dodge); each kill point is synchronised
    # with an explicit pause file. ---

    def test_r12_kill_caller_before_bootstrap_fork(self):
        # R12-04: the caller dies after acquiring the lease but
        # before forking the bootstrap (driver mode acquire-only: it
        # never forks). No sandbox process may ever appear; the lease
        # must be live immediately (fail-closed: dead caller, no tree
        # yet) and become stale only after expiry with no holder.
        # Passes pre-fix too (R11 was already fail-closed here);
        # this test pins the behaviour deterministically.
        lease_dir = tempfile.mkdtemp(prefix="relaypatch-r12-prefork-")
        proc, lines, driver_dir = self._r12_driver(
            lease_dir, "acquire-only", {"ttl": "3", "grace": "2"})
        try:
            acquired = self._driver_line(lines, "ACQUIRED ")
            self.assertIsNotNone(acquired, "driver never acquired")
            victim_uid = int(acquired.split(" ")[1][4:-len(".lease")])
            lease_path = os.path.join(lease_dir,
                                      acquired.split(" ")[1])
            os.kill(proc.pid, signal.SIGKILL)
            proc.wait(timeout=10)
            self.assertFalse(
                self._pids_with_uid(victim_uid),
                "a process runs as the leased uid although no "
                "sandbox was forked")
            self.assertFalse(
                verifiers_module._lease_is_stale(lease_path,
                                                 time.time()),
                "lease went stale immediately although no sandbox "
                "exists")
            self.assertTrue(
                self._wait_until(
                    lambda: verifiers_module._lease_is_stale(
                        lease_path, time.time()),
                    10),
                "never-bound lease never became stale after expiry")
        finally:
            try:
                proc.kill()
            except OSError:
                pass
            shutil.rmtree(lease_dir, ignore_errors=True)
            shutil.rmtree(driver_dir, ignore_errors=True)

    def test_r12_kill_caller_during_unshare_creation(self):
        # R12-04: the bootstrap child pauses right after unshare
        # (before the map handshake); the caller is killed there;
        # then the pause is released. The child must die with the
        # bootstrap (PDEATHSIG chain) and the command must never
        # start. The lease must be live at the kill (the tree state
        # is unverified: pre-fix the lease is already bound to the
        # dead bootstrap and goes stale, so the lease assertion
        # fails pre-fix).
        pause_dir = tempfile.mkdtemp(prefix="relaypatch-r12-pause-")
        pause_file = os.path.join(pause_dir, "pause")
        lease_dir = tempfile.mkdtemp(prefix="relaypatch-r12-unshare-")
        run_dirs_before = self._r12_run_dirs()
        proc, lines, driver_dir = self._r12_driver(
            lease_dir, "run", {"sleep": "30"},
            extra_env={"RELAYPATCH_BOOTSTRAP_UNSHARE_PAUSE_FILE":
                       pause_file})
        worktree = ""
        victim_uid = None
        try:
            worktree_line = self._driver_line(lines, "WORKTREE ")
            self.assertIsNotNone(worktree_line, "driver never started")
            worktree = worktree_line.split(" ", 1)[1]
            leased_line = self._driver_line(lines, "LEASED ")
            self.assertIsNotNone(leased_line, "driver never leased")
            _, name, _run_id, _sandbox = leased_line.split(" ")
            victim_uid = int(name[4:-len(".lease")])
            lease_path = os.path.join(lease_dir, name)
            self.assertTrue(
                self._wait_until(
                    lambda: bool(self._children_of(proc.pid)), 30),
                "sandbox process never started")
            sandbox_pid = self._children_of(proc.pid)[0]
            self.assertTrue(
                self._wait_until(lambda: os.path.exists(pause_file),
                                 30),
                "bootstrap never reached the unshare pause")
            os.kill(proc.pid, signal.SIGKILL)
            proc.wait(timeout=10)
            self.assertTrue(
                self._wait_until(
                    lambda: not os.path.exists(
                        "/proc/%d" % sandbox_pid),
                    10),
                "bootstrap still alive after caller death")
            self.assertFalse(
                verifiers_module._lease_is_stale(lease_path,
                                                 time.time()),
                "lease went stale although the tree state is "
                "unverified")
            try:
                os.unlink(pause_file)
            except OSError:
                pass
            time.sleep(2)
            self.assertFalse(
                self._pids_with_uid(victim_uid),
                "command started after the caller died mid-unshare: "
                "%s" % (self._pids_with_uid(victim_uid),))
        finally:
            try:
                os.unlink(pause_file)
            except OSError:
                pass
            self._r12_cleanup_driver(
                proc, driver_dir, worktree, lease_dir, victim_uid,
                run_dirs_before)
            shutil.rmtree(pause_dir, ignore_errors=True)

    def test_r12_kill_caller_during_unshare_creation_without_pdeathsig_leaves_orphan(self):
        # R12-04 mutation: the same kill point with PDEATHSIG
        # disabled must leave the child alive -- after the pause is
        # released the command DOES start. This test passes only
        # when the mechanism is removed, proving the fixed test
        # above is load-bearing on PDEATHSIG, not on the pause.
        pause_dir = tempfile.mkdtemp(prefix="relaypatch-r12-pause-")
        pause_file = os.path.join(pause_dir, "pause")
        lease_dir = tempfile.mkdtemp(prefix="relaypatch-r12-unshare-")
        run_dirs_before = self._r12_run_dirs()
        proc, lines, driver_dir = self._r12_driver(
            lease_dir, "run", {"pdeathsig": "none", "sleep": "30"},
            extra_env={"RELAYPATCH_BOOTSTRAP_UNSHARE_PAUSE_FILE":
                       pause_file})
        worktree = ""
        victim_uid = None
        try:
            worktree_line = self._driver_line(lines, "WORKTREE ")
            self.assertIsNotNone(worktree_line, "driver never started")
            worktree = worktree_line.split(" ", 1)[1]
            leased_line = self._driver_line(lines, "LEASED ")
            self.assertIsNotNone(leased_line, "driver never leased")
            _, name, _run_id, _sandbox = leased_line.split(" ")
            victim_uid = int(name[4:-len(".lease")])
            self.assertTrue(
                self._wait_until(lambda: os.path.exists(pause_file),
                                 30),
                "bootstrap never reached the unshare pause")
            os.kill(proc.pid, signal.SIGKILL)
            proc.wait(timeout=10)
            time.sleep(0.5)
            try:
                os.unlink(pause_file)
            except OSError:
                pass
            self.assertTrue(
                self._wait_until(
                    lambda: bool(self._pids_with_uid(victim_uid)), 10),
                "command never started with PDEATHSIG disabled")
        finally:
            try:
                os.unlink(pause_file)
            except OSError:
                pass
            self._r12_cleanup_driver(
                proc, driver_dir, worktree, lease_dir, victim_uid,
                run_dirs_before)
            shutil.rmtree(pause_dir, ignore_errors=True)

    def test_r12_kill_caller_before_launcher_pdeathsig(self):
        # R12-04: the launcher pauses at the top of _main (before
        # PDEATHSIG); the caller is killed there; then the pause is
        # released. The launcher must refuse (parent-death pipe EOF)
        # and the command must never start. The lease must be live
        # at the kill (pre-fix the lease is already bound to the
        # dead bootstrap and goes stale, so the lease assertion
        # fails pre-fix); with a short TTL it becomes stale only
        # after expiry. Passes pre-fix on the command assertion
        # (R11's pipe check already refuses here) -- the lease
        # assertion is the fix demonstration.
        pause_dir = tempfile.mkdtemp(prefix="relaypatch-r12-pause-")
        pause_file = os.path.join(pause_dir, "pause")
        lease_dir = tempfile.mkdtemp(prefix="relaypatch-r12-lpause-")
        run_dirs_before = self._r12_run_dirs()
        proc, lines, driver_dir = self._r12_driver(
            lease_dir, "run", {"ttl": "3", "grace": "2", "sleep": "30"},
            extra_env={"RELAYPATCH_LAUNCHER_PAUSE_FILE": pause_file})
        worktree = ""
        victim_uid = None
        try:
            worktree_line = self._driver_line(lines, "WORKTREE ")
            self.assertIsNotNone(worktree_line, "driver never started")
            worktree = worktree_line.split(" ", 1)[1]
            leased_line = self._driver_line(lines, "LEASED ")
            self.assertIsNotNone(leased_line, "driver never leased")
            _, name, _run_id, _sandbox = leased_line.split(" ")
            victim_uid = int(name[4:-len(".lease")])
            lease_path = os.path.join(lease_dir, name)
            self.assertTrue(
                self._wait_until(
                    lambda: bool(self._children_of(proc.pid)), 30),
                "sandbox process never started")
            sandbox_pid = self._children_of(proc.pid)[0]
            self.assertTrue(
                self._wait_until(lambda: os.path.exists(pause_file),
                                 30),
                "launcher never reached the pause")
            os.kill(proc.pid, signal.SIGKILL)
            proc.wait(timeout=10)
            self.assertTrue(
                self._wait_until(
                    lambda: not os.path.exists(
                        "/proc/%d" % sandbox_pid),
                    10),
                "bootstrap still alive after caller death")
            self.assertFalse(
                verifiers_module._lease_is_stale(lease_path,
                                                 time.time()),
                "lease went stale while the launcher is still alive")
            try:
                os.unlink(pause_file)
            except OSError:
                pass
            time.sleep(2)
            self.assertFalse(
                self._pids_with_uid(victim_uid),
                "command started after the caller died before "
                "launcher PDEATHSIG: %s"
                % (self._pids_with_uid(victim_uid),))
            self.assertTrue(
                self._wait_until(
                    lambda: verifiers_module._lease_is_stale(
                        lease_path, time.time()),
                    10),
                "never-bound lease never became stale after expiry")
        finally:
            try:
                os.unlink(pause_file)
            except OSError:
                pass
            self._r12_cleanup_driver(
                proc, driver_dir, worktree, lease_dir, victim_uid,
                run_dirs_before)
            shutil.rmtree(pause_dir, ignore_errors=True)

    def test_r12_kill_caller_before_launcher_pdeathsig_without_pdeathsig_leaves_orphan(self):
        # R12-04 mutation: the same kill point with PDEATHSIG
        # disabled must let the launcher proceed (the pipe check is
        # part of the PDEATHSIG apparatus) and the command DOES
        # start. This test passes only when the mechanism is removed,
        # proving the fixed test above is load-bearing on it.
        pause_dir = tempfile.mkdtemp(prefix="relaypatch-r12-pause-")
        pause_file = os.path.join(pause_dir, "pause")
        lease_dir = tempfile.mkdtemp(prefix="relaypatch-r12-lpause-")
        run_dirs_before = self._r12_run_dirs()
        proc, lines, driver_dir = self._r12_driver(
            lease_dir, "run", {"pdeathsig": "none", "sleep": "30"},
            extra_env={"RELAYPATCH_LAUNCHER_PAUSE_FILE": pause_file})
        worktree = ""
        victim_uid = None
        try:
            worktree_line = self._driver_line(lines, "WORKTREE ")
            self.assertIsNotNone(worktree_line, "driver never started")
            worktree = worktree_line.split(" ", 1)[1]
            leased_line = self._driver_line(lines, "LEASED ")
            self.assertIsNotNone(leased_line, "driver never leased")
            _, name, _run_id, _sandbox = leased_line.split(" ")
            victim_uid = int(name[4:-len(".lease")])
            self.assertTrue(
                self._wait_until(lambda: os.path.exists(pause_file),
                                 30),
                "launcher never reached the pause")
            os.kill(proc.pid, signal.SIGKILL)
            proc.wait(timeout=10)
            time.sleep(0.5)
            try:
                os.unlink(pause_file)
            except OSError:
                pass
            self.assertTrue(
                self._wait_until(
                    lambda: bool(self._pids_with_uid(victim_uid)), 10),
                "command never started with PDEATHSIG disabled")
        finally:
            try:
                os.unlink(pause_file)
            except OSError:
                pass
            self._r12_cleanup_driver(
                proc, driver_dir, worktree, lease_dir, victim_uid,
                run_dirs_before)
            shutil.rmtree(pause_dir, ignore_errors=True)

    @staticmethod
    def _r12_pid_diag(pid):
        """Best-effort one-line diagnostic for a leftover pid.

        R12 fixup2: a kill-asap orphan entry used to name only the
        pid, which cannot distinguish a slow-dying launcher (gone
        by diag time — it was dying, just past the 15 s bound) from
        a genuinely live orphan, nor say what the process is. The
        state matters: D is uninterruptible (disk/swap) sleep, which
        even SIGKILL cannot cut short under memory pressure. Never
        raises; only runs on the failure path.
        """
        try:
            with open("/proc/%d/stat" % pid, encoding="utf-8") as handle:
                stat = handle.read()
            parts = stat.rsplit(")", 1)[1].split()
            state, ppid = parts[0], parts[1]
        except (OSError, ValueError, IndexError):
            return "pid=%d gone-or-unreadable by diag time" % pid
        try:
            with open("/proc/%d/cmdline" % pid, "rb") as handle:
                cmd = handle.read().replace(b"\0", b" ").decode(
                    "utf-8", "replace").strip()[:160]
        except OSError:
            cmd = "?"
        try:
            with open("/proc/%d/status" % pid,
                      encoding="utf-8") as handle:
                uid = next(
                    (line.split()[1] for line in handle
                     if line.startswith("Uid:")), "?")
        except OSError:
            uid = "?"
        return ("pid=%d state=%s ppid=%s uid=%s cmd=%r"
                % (pid, state, ppid, uid, cmd))

    def test_r12_kill_asap_loop_no_orphans(self):
        # R12-04: kill the caller the moment the bootstrap appears
        # (no wait-for-stable dodge), 20 times. No orphan tree may
        # survive any iteration. Pre-fix this loop orphaned ~2-5%
        # per iteration (R11: 1/20, 1/30, 2/40); post-fix the
        # parent-death pipe monitor + launcher timeout must drive it
        # to 0. Probabilistic support for the deterministic tests
        # above, not the proof itself.
        # R12 fixup: the orphan check is scoped to THIS iteration's
        # own run directory (resolved from the lease's sandbox_pid,
        # see _r12_own_run_dir) and to a snapshot of THIS tree's
        # pids taken before the kill (see _r12_snapshot_tree). The
        # old scan over every new /tmp/relaypatch-sandbox-*
        # directory also matched concurrent runs' directories and
        # counted their live processes as this iteration's orphans
        # (reproduced live: a foreign run's netns with its
        # unshare/launcher/command pids was reported) — and a
        # post-kill scan by netns id is unsound even scoped to the
        # own directory, because the kernel recycles a dead
        # namespace's id for the next namespace it creates
        # (reproduced live: the own run-dir file named
        # net:[4026532878] and the scan matched the background
        # run's processes in that recycled id). The LEASED wait is
        # 120 s to match the driver's own deadline (60 s was shorter
        # than the driver's warm-up + lease under load), and a
        # missed LEASED now records whether the driver died or is
        # still slow. Death is awaited up to 15 s (bounded
        # wait-until over the snapshot pids) instead of a fixed 3 s
        # sleep: the loop asserts eventual no-orphans, and death
        # propagation under load is not instantaneous.
        lease_dir = tempfile.mkdtemp(prefix="relaypatch-r12-asap-")
        orphans = []
        try:
            for index in range(20):
                run_dirs_before = self._r12_run_dirs()
                proc, lines, driver_dir = self._r12_driver(
                    lease_dir, "run", {"sleep": "30"})
                worktree = ""
                victim_uid = None
                own_run_dir = None
                tree_pids = []
                try:
                    worktree_line = self._driver_line(lines, "WORKTREE ")
                    if worktree_line is None:
                        orphans.append((index, "driver never started"))
                        continue
                    worktree = worktree_line.split(" ", 1)[1]
                    leased = self._driver_line(lines, "LEASED ",
                                               timeout=120)
                    if leased is None:
                        orphans.append(
                            (index, "driver never leased (%s)"
                             % self._r12_driver_diag(proc, lines)))
                        continue
                    _, name, _run_id, _sb = leased.split(" ")
                    victim_uid = int(name[4:-len(".lease")])
                    if not self._wait_until(
                            lambda: bool(self._children_of(proc.pid)),
                            30):
                        orphans.append(
                            (index, "sandbox never started"))
                        continue
                    own_run_dir, reason = self._r12_own_run_dir(
                        lease_dir, name)
                    if own_run_dir is None:
                        orphans.append(
                            (index, "cannot attribute own run dir "
                             "(%s)" % reason))
                        continue
                    if proc.poll() is not None:
                        orphans.append(
                            (index, "driver exited before kill: %s"
                             % (proc.poll(),)))
                        continue
                    # Resolve the netns id and snapshot the tree
                    # BEFORE the kill, while the namespace lives:
                    # after the kill the kernel may recycle the id
                    # for a concurrent run's new namespace, and a
                    # post-kill scan by id would match the foreign
                    # run's processes (see _r12_snapshot_tree).
                    netns_id = verifiers_module._read_netns_id(
                        os.path.join(own_run_dir, "netns"), None)
                    if netns_id is None:
                        # The launcher writes the netns file before
                        # the pidns file the lease bind waits for,
                        # so a missing id here means the lease's
                        # bound value is the only source left.
                        try:
                            with open(os.path.join(lease_dir, name),
                                      encoding="utf-8") as handle:
                                netns_id = json.load(handle).get("netns")
                        except (OSError, ValueError):
                            netns_id = None
                    tree_pids = []
                    if netns_id is not None:
                        deadline = time.time() + 5
                        while time.time() < deadline:
                            tree_pids = self._r12_snapshot_tree(
                                own_run_dir, netns_id, victim_uid)
                            if tree_pids:
                                break
                            time.sleep(0.2)
                    if netns_id is None or not tree_pids:
                        orphans.append(
                            (index, "cannot snapshot own tree "
                             "(netns=%s, pids=%s)"
                             % (netns_id, tree_pids)))
                        continue
                    os.kill(proc.pid, signal.SIGKILL)
                    proc.wait(timeout=10)
                    # Bounded wait for the tree to die (replaces the
                    # fixed 3 s sleep: death propagation under load
                    # is not instantaneous, and the loop asserts
                    # eventual no-orphans, not death within 3 s).
                    # The wait is over the snapshot pids only: the
                    # netns id is never re-resolved after the kill,
                    # so a recycled id can never smuggle a foreign
                    # run's processes into this check.
                    self._wait_until(
                        lambda: (not self._pids_with_uid(victim_uid)
                                 and all(
                                     verifiers_module._pid_alive_strict(p)
                                     is False for p in tree_pids)),
                        15)
                    left = self._pids_with_uid(victim_uid)
                    left_tree = [
                        p for p in tree_pids
                        if verifiers_module._pid_alive_strict(p)
                        is not False]
                    if left:
                        orphans.append(
                            (index, "victim-uid processes left: %s (%s)"
                             % (left, "; ".join(
                                 self._r12_pid_diag(p) for p in left))))
                    if left_tree:
                        orphans.append(
                            (index, "tree processes left: %s (%s)"
                             % (left_tree, "; ".join(
                                 self._r12_pid_diag(p)
                                 for p in left_tree))))
                    if left or left_tree:
                        self._r12_cleanup_driver(
                            None, "", "", "", victim_uid,
                            run_dirs_before,
                            own_run_dirs={own_run_dir},
                            own_pids=set(tree_pids))
                finally:
                    self._r12_cleanup_driver(
                        proc, driver_dir, worktree, "", victim_uid,
                        run_dirs_before,
                        own_run_dirs=({own_run_dir}
                                      if own_run_dir is not None
                                      else None),
                        own_pids=(set(tree_pids) if tree_pids else None))
            self.assertEqual(orphans, [],
                             "orphans in kill-asap loop: %r"
                             % (orphans,))
        finally:
            shutil.rmtree(lease_dir, ignore_errors=True)

    def test_process_limit_allows_normal_forking(self):
        # The same fork probe, under the production limit, must be
        # able to fork all 40 children.
        record = self._run_probe(["python3", "-c", R5_FORK_PROBE])
        run = record["run"]
        self.assertEqual(run["exit_code"], 0, run["stderr"])
        self.assertIn("FORK_ALL_OK", run["stdout"])
        self.assertEqual(run["resource_limits"]["max_processes"], 256)

    def test_file_descriptor_limit_blocks_exhaustion(self):
        # R5 (b): open files. Opening 40 files under a 16 fd cap must
        # hit EMFILE (exit 42 from the probe).
        saved = verifiers_module._RLIMIT_NOFILE
        verifiers_module._RLIMIT_NOFILE = 16
        try:
            record = self._run_probe(["python3", "-c", R5_FD_PROBE])
        finally:
            verifiers_module._RLIMIT_NOFILE = saved
        run = record["run"]
        self.assertEqual(run["exit_code"], 42)
        self.assertIn("OPEN_EMFILE 24", run["stdout"])
        self.assertEqual(run["resource_limits"]["max_open_files"], 16)

    def test_file_descriptor_limit_allows_normal_command(self):
        record = self._run_unit_tests_with_limit({"_RLIMIT_NOFILE": 16})
        self.assertTrue(record["passed"], record["run"]["stderr"])

    def test_timeout_kills_process_tree(self):
        # R5 (c): a timeout must kill the parent and every descendant,
        # including one that escaped the process group with setsid.
        # The markers are unique to this process so pgrep cannot match
        # a leftover from another run.
        marker_a = "RELAYPATCH_R5_TREE_A_%d" % os.getpid()
        marker_b = "RELAYPATCH_R5_TREE_B_%d" % os.getpid()
        probe = R5_TREE_PROBE_TEMPLATE.format(marker_a=marker_a,
                                              marker_b=marker_b)
        record = self._run_probe(["python3", "-c", probe], timeout=2)
        run = record["run"]
        self.assertTrue(run["timed_out"])
        self.assertIsNone(run["exit_code"])
        # R7: no assertion on stragglers_killed here — on the timeout
        # path the backup sweep races the kernel PID-namespace kill
        # (the sweep can still find the just-SIGKILLed children and
        # count them), so the count is 0 or more depending on timing.
        # The assertion that matters is that no descendant survives,
        # checked below.
        self._no_residual(marker_a)
        self._no_residual(marker_b)

    def test_detached_daemon_does_not_outlive_completed_run(self):
        # R5 (c): a daemon detached from a normally completed run must
        # not survive it (R4 limitation 4). It redirects its output to
        # /dev/null, so it does not hold the run's pipes open.
        marker = "RELAYPATCH_R5_DAEMON_%d" % os.getpid()
        probe = R5_DAEMON_PROBE_TEMPLATE.format(marker=marker)
        record = self._run_probe(["python3", "-c", probe], timeout=30)
        run = record["run"]
        self.assertTrue(record["passed"], run["stderr"])
        self.assertEqual(run["exit_code"], 0)
        # R7: as in test_timeout_kills_process_tree — the kernel PID
        # namespace kill, not the sweep, removes the daemon, so the
        # sweep finds nothing; no residual is the assertion.
        self.assertEqual(run["stragglers_killed"], 0)
        self._no_residual(marker)

    # --- R6 (P1-R5-01) -------------------------------------------------

    def _run_unit_tests_degraded(self, test_source):
        # Run the unit-tests command with the degraded tier forced
        # (the globals a non-root host's probe would cache), and
        # assert it is refused before anything executes. The globals
        # are restored afterwards, so later tests see the real tier.
        saved = (verifiers_module._SANDBOX_PREFIX,
                 verifiers_module._SANDBOX_FILE_MODE,
                 verifiers_module._SANDBOX_COVERS)
        verifiers_module._SANDBOX_PREFIX = ["unshare", "-U", "-n"]
        verifiers_module._SANDBOX_FILE_MODE = "none"
        verifiers_module._SANDBOX_COVERS = []
        root = make_fixture(test_source)
        try:
            with self.assertRaises(RelayError) as caught:
                PatchVerifier(CONFIG).verify_code_task(
                    str(root),
                    {"files": [{"path": "src/app.py", "old": APP_BUGGY,
                                "new": APP_FIXED}]},
                    "unit_tests")
        finally:
            (verifiers_module._SANDBOX_PREFIX,
             verifiers_module._SANDBOX_FILE_MODE,
             verifiers_module._SANDBOX_COVERS) = saved
            shutil.rmtree(root, ignore_errors=True)
        self.assertIn("isolation_violation", str(caught.exception))
        self.assertIn("filesystem.mode == none", str(caught.exception))
        self.assertIn("degraded", str(caught.exception))

    def test_degraded_tier_refuses_home_canary(self):
        # R6: degraded tier must refuse before executing. The fixture,
        # if it ran, would overwrite a canary under $HOME and write a
        # marker there; the refusal must happen first, so neither
        # happens and the canary is byte-identical afterwards.
        marker = Path.home() / (".relaypatch-r6-deg-marker-%d"
                                % os.getpid())
        canary = Path.home() / (".relaypatch-r6-deg-canary-%d"
                                % os.getpid())
        canary.write_text("R6-DEGRADED-CANARY\n", encoding="utf-8")
        try:
            self._run_unit_tests_degraded(
                R6_DEGRADED_HOME_TEMPLATE.format(
                    canary=repr(str(canary)), marker=repr(str(marker))))
            self.assertFalse(marker.exists(),
                             "fixture must not have run")
            self.assertEqual(canary.read_text(encoding="utf-8"),
                             "R6-DEGRADED-CANARY\n")
        finally:
            canary.unlink(missing_ok=True)
            marker.unlink(missing_ok=True)

    def test_degraded_tier_refuses_fake_credential(self):
        # R6: same refusal, with a fake credential file under
        # $HOME/.ssh. The file holds only a marker string — no real
        # key material is involved — and must be byte-identical
        # afterwards; no marker file may appear.
        ssh_dir = Path.home() / ".ssh"
        ssh_dir.mkdir(exist_ok=True)
        fake = ssh_dir / (".relaypatch-r6-fake-cred-%d" % os.getpid())
        marker = Path.home() / (".relaypatch-r6-deg-marker-b-%d"
                                % os.getpid())
        fake.write_text("R6-FAKE-CREDENTIAL-MARKER\n", encoding="utf-8")
        try:
            self._run_unit_tests_degraded(
                R6_DEGRADED_FAKE_CRED_TEMPLATE.format(
                    fake=repr(str(fake)), marker=repr(str(marker))))
            self.assertFalse(marker.exists(),
                             "fixture must not have run")
            self.assertEqual(fake.read_text(encoding="utf-8"),
                             "R6-FAKE-CREDENTIAL-MARKER\n")
        finally:
            fake.unlink(missing_ok=True)
            marker.unlink(missing_ok=True)

    def test_degraded_tier_refuses_shadow_reference(self):
        # R6: same refusal, with a fixture that references /etc/shadow.
        # The refusal happens before execution, so the file is never
        # read at all — its size and mtime (metadata only) are
        # unchanged, and the marker the fixture would write never
        # appears.
        marker = Path(tempfile.gettempdir()) / (
            "relaypatch-r6-shadow-marker-%d" % os.getpid())
        shadow = Path("/etc/shadow")
        before = shadow.stat()
        try:
            self._run_unit_tests_degraded(
                R6_DEGRADED_SHADOW_TEMPLATE.format(
                    marker=repr(str(marker))))
            self.assertFalse(marker.exists(),
                             "fixture must not have run")
            after = shadow.stat()
            self.assertEqual((after.st_size, after.st_mtime_ns),
                             (before.st_size, before.st_mtime_ns))
        finally:
            marker.unlink(missing_ok=True)

    def _kill_marker(self, marker):
        found = subprocess.run(["pgrep", "-f", marker],
                               capture_output=True, text=True)
        if found.returncode != 0:
            return
        for pid in found.stdout.split():
            try:
                os.kill(int(pid), signal.SIGKILL)
            except (OSError, ValueError):
                continue
        deadline = time.time() + 5
        while time.time() < deadline:
            gone = subprocess.run(["pgrep", "-f", marker],
                                  capture_output=True, text=True)
            if gone.returncode != 0:
                return
            time.sleep(0.2)

    def _wait_no_residual(self, marker, timeout=5):
        # Poll until pgrep finds nothing: the kernel kill on PID 1
        # exit is fast, but a dying process can still match pgrep
        # for a moment, so an immediate check could flake.
        deadline = time.time() + timeout
        while time.time() < deadline:
            found = subprocess.run(["pgrep", "-f", marker],
                                   capture_output=True, text=True)
            if found.returncode != 0:
                return
            time.sleep(0.2)
        self._no_residual(marker)

    def test_sub_netns_escape_is_killed_on_normal_exit(self):
        # R7 (P1-R6-01): this REPLACES test_sub_netns_escape_survives_
        # sweep (R6), whose asserted survival was the bug: a child
        # that unshares into a NEW netns, detaches with setsid, and
        # spawns a grandchild there used to outlive a normally
        # completed run. With the PID namespace, the grandchild is in
        # the run's PID namespace, so the kernel kills it when the
        # launcher exits as PID 1. The proof file (written by the
        # grandchild before it sleeps) proves the escapee really
        # started, so "no residual" cannot be vacuous.
        # R8 (P1-R7-01): a lone unshare(CLONE_NEWNET) is refused for
        # the downgraded command (no CAP_SYS_ADMIN in the sandbox
        # user namespace), so the probe records NETNS_DENIED —
        # asserted below. R10 correction (GPT R9 §三): that is only
        # the single-flag case. A combined CLONE_NEWUSER|CLONE_NEWNET
        # unshare succeeds and really creates a nested netns, so
        # there is no "closed twice": the PID namespace alone closes
        # the escape, and the combined-flags regression below proves
        # it against a real nested netns. The NETNS_DENIED assertion
        # stays — the single-flag refusal is still true.
        marker = "RELAYPATCH_R7_SUBNETNS_%d" % os.getpid()
        # R10 (P1-R8-02): the proof file lives in the worktree (a
        # relative path: the probe runs with cwd=worktree), not
        # under /tmp — a file a run writes to /tmp now lands in
        # its fresh per-run tmpfs and never reaches the host, so a
        # /tmp proof would be missing even when the grandchild
        # really started.
        proof_name = "relaypatch-r7-subnetns-proof.txt"
        probe = R7_SUBNETNS_PROBE_TEMPLATE.format(
            marker=marker, proof=repr(proof_name), mainsleep=2)
        record = None
        try:
            record = self._run_probe(["python3", "-c", probe], timeout=30)
            run = record["run"]
            self.assertTrue(record["passed"], run["stderr"])
            self.assertEqual(run["exit_code"], 0)
            self.assertIn("NETNS_DENIED", run["stdout"])
            self.assertEqual(run["stragglers_killed"], 0)
            proof = Path(record["worktree"], proof_name)
            self.assertTrue(proof.is_file(),
                            "grandchild never started (proof file missing)")
            self.assertEqual(proof.read_text(encoding="utf-8"), "spawned")
            self._wait_no_residual(marker)
        finally:
            self._kill_marker(marker)
            self._no_residual(marker)
            if record is not None:
                shutil.rmtree(record["worktree"], ignore_errors=True)

    def test_sub_netns_escape_is_killed_on_timeout(self):
        # R7 (P1-R6-01): same escape shape, but the main process
        # sleeps past the 2 s run timeout instead of exiting. The
        # timeout killpg kills the launcher as PID 1, so the kernel
        # kills the nested-netns grandchild too; the run reports
        # timed_out with no residual process.
        # R8 (P1-R7-01): as in the normal-exit case, a lone
        # unshare(CLONE_NEWNET) is refused for the downgraded
        # command (NETNS_DENIED) and the setsid-detached grandchild
        # is killed by the PID namespace when the timeout killpg
        # kills the launcher. R10 correction: the refusal is only
        # the single-flag case — see the normal-exit test comment
        # and the combined-flags regression below.
        marker = "RELAYPATCH_R7_SUBNETNS_T_%d" % os.getpid()
        # R10 (P1-R8-02): as in the normal-exit case, the proof file
        # lives in the worktree, not under /tmp (per-run tmpfs).
        proof_name = "relaypatch-r7-subnetns-proof-t.txt"
        probe = R7_SUBNETNS_PROBE_TEMPLATE.format(
            marker=marker, proof=repr(proof_name), mainsleep=30)
        record = None
        try:
            record = self._run_probe(["python3", "-c", probe], timeout=2)
            run = record["run"]
            self.assertTrue(run["timed_out"])
            self.assertIsNone(run["exit_code"])
            self.assertIn("NETNS_DENIED", run["stdout"])
            proof = Path(record["worktree"], proof_name)
            self.assertTrue(proof.is_file(),
                            "grandchild never started (proof file missing)")
            self._wait_no_residual(marker)
        finally:
            self._kill_marker(marker)
            self._no_residual(marker)
            if record is not None:
                shutil.rmtree(record["worktree"], ignore_errors=True)

    def _combined_netns_ids(self, stdout):
        # One BEFORE_NETNS and one AFTER_NETNS line in the probe
        # stdout; return their ids so the tests can assert the
        # nested netns is genuinely new.
        ids = {}
        for line in stdout.splitlines():
            for prefix in ("BEFORE_NETNS", "AFTER_NETNS"):
                if line.startswith(prefix + " "):
                    ids[prefix] = line.split(None, 1)[1].strip()
        self.assertIn("BEFORE_NETNS", ids, stdout)
        self.assertIn("AFTER_NETNS", ids, stdout)
        return ids["BEFORE_NETNS"], ids["AFTER_NETNS"]

    def test_combined_user_netns_escape_is_killed_on_normal_exit(self):
        # R10 (GPT R9 §三, second item): the combined
        # os.unshare(CLONE_NEWUSER | CLONE_NEWNET) succeeds for the
        # downgraded command — the R8 single-flag refusal does not
        # mean nested-netns creation is impossible. This test builds
        # a REAL nested netns through the production _run_restricted
        # path (BEFORE/AFTER netns ids must differ), spawns a
        # setsid-detached grandchild inside it (the proof file
        # carries the grandchild's own netns id, which must equal
        # AFTER_NETNS), and asserts the PID-namespace cleanup still
        # kills it when the run completes normally. If the PID
        # namespace stopped covering nested-netns descendants, this
        # test would fail on the residual check — see the mutation
        # check in artifacts/R10/extra_fixes_r10.md §4.
        marker = "RELAYPATCH_R10_COMBINED_NETNS_%d" % os.getpid()
        # R10 (P1-R8-02): the proof file lives in the worktree (a
        # relative path), not under /tmp — a file a run writes to
        # /tmp lands in its fresh per-run tmpfs and never reaches
        # the host.
        proof_name = "relaypatch-r10-combined-netns-proof.txt"
        probe = R10_COMBINED_NETNS_PROBE_TEMPLATE.format(
            marker=marker, proof=repr(proof_name), mainsleep=2)
        record = None
        try:
            record = self._run_probe(["python3", "-c", probe], timeout=30)
            run = record["run"]
            self.assertTrue(record["passed"], run["stderr"])
            self.assertEqual(run["exit_code"], 0)
            self.assertIn("COMBINED_NETNS_OK", run["stdout"])
            self.assertNotIn("COMBINED_NETNS_DENIED", run["stdout"])
            before, after = self._combined_netns_ids(run["stdout"])
            self.assertNotEqual(
                before, after,
                "combined unshare reported OK but the netns id "
                "did not change (no nested netns created)")
            self.assertEqual(run["stragglers_killed"], 0)
            proof = Path(record["worktree"], proof_name)
            self.assertTrue(proof.is_file(),
                            "grandchild never started (proof file missing)")
            content = proof.read_text(encoding="utf-8")
            self.assertTrue(content.startswith("spawned "),
                            "unexpected proof content: %r" % content)
            self.assertIn(after, content,
                          "grandchild was not in the nested netns "
                          "(proof netns id != AFTER_NETNS)")
            self._wait_no_residual(marker)
        finally:
            self._kill_marker(marker)
            self._no_residual(marker)
            if record is not None:
                shutil.rmtree(record["worktree"], ignore_errors=True)

    def test_combined_user_netns_escape_is_killed_on_timeout(self):
        # R10 (GPT R9 §三, second item): same combined-flags escape
        # shape, but the main process sleeps past the 2 s run timeout
        # instead of exiting. The timeout killpg kills the launcher
        # as PID 1, so the kernel kills the nested-netns grandchild
        # too; the run reports timed_out with no residual process.
        # The nested netns is genuinely created here as well
        # (BEFORE/AFTER ids differ, proof carries AFTER_NETNS), so
        # this is not a re-test of the refused single-flag unshare.
        marker = "RELAYPATCH_R10_COMBINED_NETNS_T_%d" % os.getpid()
        # R10 (P1-R8-02): as in the normal-exit case, the proof file
        # lives in the worktree, not under /tmp (per-run tmpfs).
        proof_name = "relaypatch-r10-combined-netns-proof-t.txt"
        probe = R10_COMBINED_NETNS_PROBE_TEMPLATE.format(
            marker=marker, proof=repr(proof_name), mainsleep=30)
        record = None
        try:
            record = self._run_probe(["python3", "-c", probe], timeout=2)
            run = record["run"]
            self.assertTrue(run["timed_out"])
            self.assertIsNone(run["exit_code"])
            self.assertIn("COMBINED_NETNS_OK", run["stdout"])
            self.assertNotIn("COMBINED_NETNS_DENIED", run["stdout"])
            before, after = self._combined_netns_ids(run["stdout"])
            self.assertNotEqual(
                before, after,
                "combined unshare reported OK but the netns id "
                "did not change (no nested netns created)")
            proof = Path(record["worktree"], proof_name)
            self.assertTrue(proof.is_file(),
                            "grandchild never started (proof file missing)")
            content = proof.read_text(encoding="utf-8")
            self.assertTrue(content.startswith("spawned "),
                            "unexpected proof content: %r" % content)
            self.assertIn(after, content,
                          "grandchild was not in the nested netns "
                          "(proof netns id != AFTER_NETNS)")
            self._wait_no_residual(marker)
        finally:
            self._kill_marker(marker)
            self._no_residual(marker)
            if record is not None:
                shutil.rmtree(record["worktree"], ignore_errors=True)

    def test_full_tier_cover_hides_new_sensitive_paths(self):
        # R6: the full-tier cover is extended beyond the R5 set. Every
        # new directory target must be invisible and every new file
        # target must read as empty (bound to /dev/null, checked by
        # size only — no content is read). A covered directory still
        # exists as an empty mount point, so the test does not assert
        # it is gone: it asserts the directory lists empty and a
        # marker file created inside it on the host is invisible.
        # (Some candidate dirs are empty on this host, so listdir
        # alone cannot discriminate there — the marker carries the
        # assertion.) Only targets that exist on this host are
        # asserted; a target absent on the host is skipped by the
        # launcher and recorded in the R6 evidence file instead.
        # /etc/passwd stays visible by design (a runtime / NSS file,
        # not credential material) as the negative control.
        new_dirs = ["/var", "/opt", "/srv", "/mnt", "/media",
                    "/etc/sudoers.d", "/etc/cron.d", "/etc/ssl/private"]
        new_files = ["/etc/sudoers", "/etc/shadow-", "/etc/gshadow-",
                     "/etc/passwd-", "/etc/group-", "/etc/environment",
                     "/etc/crontab"]
        dirs_here = [d for d in new_dirs if os.path.isdir(d)]
        files_here = [f for f in new_files if os.path.isfile(f)]
        self.assertTrue(dirs_here, "no candidate dir exists on host")
        self.assertTrue(files_here, "no candidate file exists on host")
        markers = []
        for target in dirs_here:
            marker = os.path.join(
                target, ".relaypatch-r6-cover-marker-%d" % os.getpid())
            Path(marker).write_text("R6-COVER-MARKER\n", encoding="utf-8")
            markers.append(marker)
        root = make_fixture(
            R6_BOUNDARY_TEMPLATE.format(dirs=repr(dirs_here),
                                        files=repr(files_here),
                                        markers=repr(markers)))
        try:
            record = PatchVerifier(CONFIG).verify_code_task(
                str(root),
                {"files": [{"path": "src/app.py", "old": APP_BUGGY,
                            "new": APP_FIXED}]},
                "unit_tests")
            run = record["run"]
            self.assertTrue(record["passed"], run["stderr"])
            self.assertEqual(run["sandbox_tier"], "full")
            self.assertEqual(run["filesystem"]["mode"], "mount_cover")
            for target in dirs_here + files_here:
                self.assertIn(target, run["filesystem"]["covered"])
            self.assertEqual(run["stragglers_killed"], 0)
        finally:
            for marker in markers:
                Path(marker).unlink(missing_ok=True)
            shutil.rmtree(root, ignore_errors=True)

    def test_tmp_outside_worktree_isolated(self):
        # R10 (P1-R8-02): /tmp outside the worktree is now a fresh
        # per-run tmpfs, so a world-readable sentinel elsewhere
        # under /tmp is invisible inside a run. This REPLACES the
        # R6 test_tmp_outside_worktree_sentinel_still_visible, whose
        # expectation (visible) was the documented R6 limitation
        # the R10 isolation closes. The worktree itself stays
        # readable (bound back into the fresh tmpfs).
        sentinel = Path(tempfile.gettempdir()) / (
            ".relaypatch-r10-tmp-sentinel-%d" % os.getpid())
        sentinel.write_text("R10-TMP-SENTINEL\n", encoding="utf-8")
        # R8 (P1-R7-01): the command runs as a non-root uid, so it
        # can only read world-readable files outside the worktree.
        # The sentinel must be world-readable (this host's umask is
        # 0007, which would otherwise make it 0660 root-owned) for
        # this test to keep testing the intended property — that
        # /tmp outside the worktree is now hidden — rather than the
        # downgrade's file access.
        os.chmod(sentinel, 0o644)
        try:
            root = make_fixture(
                R10_TMP_ISOLATION_TEMPLATE.format(
                    sentinel=repr(str(sentinel))))
            try:
                record = PatchVerifier(CONFIG).verify_code_task(
                    str(root),
                    {"files": [{"path": "src/app.py", "old": APP_BUGGY,
                                "new": APP_FIXED}]},
                    "unit_tests")
                run = record["run"]
                self.assertTrue(record["passed"], run["stderr"])
                self.assertEqual(run["sandbox_tier"], "full")
            finally:
                shutil.rmtree(root, ignore_errors=True)
        finally:
            sentinel.unlink(missing_ok=True)


def scripted(outcomes):
    state = {"calls": 0}

    def attempt():
        outcome = outcomes[min(state["calls"], len(outcomes) - 1)]
        state["calls"] += 1
        return dict(outcome)

    attempt.calls = lambda: state["calls"]
    return attempt


class RecoveryTests(unittest.TestCase):
    def test_missing_evidence_then_repair_then_pass(self):
        calls = []

        def repair(missing, number):
            calls.append((missing, number))
            return {"repaired": missing}

        record = RecoveryRunner().run(
            scripted([{"outcome": "missing_evidence", "missing": ["field_a"]},
                      {"outcome": "pass"}]),
            repair=repair)
        self.assertEqual(record["status"], "pass")
        self.assertEqual(record["targeted_repairs"], 1)
        self.assertEqual(record["attempts"], 2)
        self.assertEqual(calls, [(["field_a"], 1)])
        self.assertEqual(record["model_calls_performed"], 0)

    def test_two_repairs_then_fallback_then_pass(self):
        record = RecoveryRunner().run(
            scripted([{"outcome": "missing_evidence", "missing": ["a"]},
                      {"outcome": "missing_evidence", "missing": ["b"]},
                      {"outcome": "missing_evidence", "missing": ["c"]},
                      {"outcome": "pass"}]),
            repair=lambda missing, n: {"repaired": missing},
            fallback=lambda: {"outcome": "pass"},
            allow_full_fallback=True)
        self.assertEqual(record["status"], "pass")
        self.assertEqual(record["targeted_repairs"], 2)
        self.assertEqual(record["full_fallbacks"], 1)
        self.assertEqual(record["attempts"], 4)

    def test_fallback_not_authorized_fails(self):
        record = RecoveryRunner().run(
            scripted([{"outcome": "missing_evidence", "missing": ["a"]}] * 3),
            repair=lambda missing, n: {"repaired": missing},
            fallback=lambda: {"outcome": "pass"},
            allow_full_fallback=False)
        self.assertEqual(record["status"], "failed")
        self.assertEqual(record["reason"], "full_fallback_not_authorized")
        self.assertEqual(record["targeted_repairs"], 2)

    def test_authentication_error_blocks_at_once(self):
        repairs = []

        def repair(missing, number):
            repairs.append(number)
            return {"repaired": missing}

        record = RecoveryRunner().run(
            scripted([{"outcome": "blocked", "error": "authentication_error"}]),
            repair=repair)
        self.assertEqual(record["status"], "blocked")
        self.assertEqual(record["reason"], "authentication_error")
        self.assertEqual(record["attempts"], 1)
        self.assertEqual(repairs, [])

    def test_rate_limit_respects_retry_after_then_passes(self):
        waited = []

        record = RecoveryRunner(wait=lambda s: waited.append(s)).run(
            scripted([{"outcome": "transport_error", "error": "rate_limited",
                       "retry_after_seconds": 2, "submitted": False,
                       "cost_usd": "0.001"},
                      {"outcome": "pass"}]))
        self.assertEqual(record["status"], "pass")
        self.assertEqual(waited, [2])
        self.assertEqual(record["transport_retries"], 1)
        self.assertEqual(record["spent_usd"], "0.001")

    def test_transport_retries_are_bounded(self):
        record = RecoveryRunner(max_transport_retries=2, wait=lambda s: None).run(
            scripted([{"outcome": "transport_error", "error": "timeout",
                       "submitted": False}] * 5))
        self.assertEqual(record["status"], "failed")
        self.assertEqual(record["reason"], "transport_retry_budget_exhausted")
        self.assertEqual(record["transport_retries"], 2)

    def test_unknown_side_effect_blocks_without_repeat(self):
        attempt = scripted([{"outcome": "transport_error", "error": "timeout",
                             "submitted": True},
                            {"outcome": "pass"}])
        record = RecoveryRunner(wait=lambda s: None).run(
            attempt, verify_side_effect=lambda: False)
        self.assertEqual(record["status"], "blocked")
        self.assertEqual(record["reason"], "unknown_side_effect")
        self.assertEqual(attempt.calls(), 1)

    def test_confirmed_side_effect_allows_retry(self):
        record = RecoveryRunner(wait=lambda s: None).run(
            scripted([{"outcome": "transport_error", "error": "server_error",
                       "submitted": True},
                      {"outcome": "pass"}]),
            verify_side_effect=lambda: True)
        self.assertEqual(record["status"], "pass")
        self.assertEqual(record["transport_retries"], 1)

    def test_budget_exceeded_blocks(self):
        record = RecoveryRunner(budget_usd="0.001", wait=lambda s: None).run(
            scripted([{"outcome": "transport_error", "error": "timeout",
                       "submitted": False, "cost_usd": "0.001"},
                      {"outcome": "pass"}]))
        self.assertEqual(record["status"], "blocked")
        self.assertEqual(record["reason"], "budget_exceeded")

    def test_deadline_exceeded_fails(self):
        clock = iter([0.0, 0.0, 0.0, 0.0, 10.0, 10.0, 10.0, 10.0, 10.0, 10.0])

        record = RecoveryRunner(deadline_seconds=5, wait=lambda s: None,
                                clock=lambda: next(clock)).run(
            scripted([{"outcome": "transport_error", "error": "timeout",
                       "submitted": False},
                      {"outcome": "pass"}]))
        self.assertEqual(record["status"], "failed")
        self.assertEqual(record["reason"], "deadline_exceeded")

    def test_root_repair_budget_blocks_second_repair(self):
        store = Store(":memory:")
        register_root(store, "demo", "root-1", "lineage-1", repair_limit=1)
        record = RecoveryRunner(store=store, tenant="demo",
                                root_task_id="root-1").run(
            scripted([{"outcome": "missing_evidence", "missing": ["a"]},
                      {"outcome": "missing_evidence", "missing": ["b"]},
                      {"outcome": "pass"}]),
            repair=lambda missing, n: {"repaired": missing})
        self.assertEqual(record["status"], "blocked")
        self.assertEqual(record["reason"], "root repair budget exceeded")
        self.assertEqual(record["targeted_repairs"], 1)
        store.close()

    def test_unknown_outcome_is_refused(self):
        with self.assertRaises(RelayError):
            RecoveryRunner().run(scripted([{"outcome": "maybe"}]))

    def test_plain_failure_is_terminal(self):
        record = RecoveryRunner().run(
            scripted([{"outcome": "failed", "reason": "schema_hash_mismatch"}]))
        self.assertEqual(record["status"], "failed")
        self.assertEqual(record["reason"], "schema_hash_mismatch")


if __name__ == "__main__":
    unittest.main()
