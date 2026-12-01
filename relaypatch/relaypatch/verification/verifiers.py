"""Trusted verifiers (W11).

Two verifier kinds, both deterministic and model-free:

- :class:`StructuredVerifier` compares an actual result object against
  the expected one by canonical bytes, field by field. A pass proves
  only the declared postcondition, never global semantic correctness
  (03_TECHNICAL_SPEC.md §5, §15).
- :class:`PatchVerifier` applies a code patch to an isolated copy of a
  source tree and runs a pre-registered test command from a trusted
  configuration. The model supplies the patch, never the command: there
  is no API that accepts raw argv. Patches may touch only the
  configured allowed directories, never protected ones (tests among
  them — deleting or weakening the tests can never become the
  completion condition, 03 §5), and the old block must match exactly
  once. Test commands run with a scrubbed environment inside a
  restricted execution environment with kernel network isolation: a
  fresh user+network namespace (built by a trusted bootstrap that maps
  inner uid 0 to the invoking user and inner uid 1000 to a dedicated
  sandbox identity that is verified to belong to no real host account
  (subordinate range first, else a scanned reserved range — R9,
  P1-R8-02); the untrusted command runs as inner uid 1000, never as the
  namespace root — see _BOOTSTRAP_SOURCE and R8, P1-R7-01) with no network
  interfaces at all (loopback down), so no process inside — Python or
  native, however it was spawned — can reach any network; a mount
  namespace that covers sensitive host paths (user homes, host
  credentials) with empty filesystems; per-process resource limits
  (CPU, address space, process count, open files — the process-count
  limit is applied inside the sandbox, after the command is downgraded
  to the non-root uid, because the kernel does not enforce RLIMIT_NPROC
  for real uid 0; see _run_restricted); and PID-namespace
  termination (R7): the whole run lives in a fresh PID namespace
  (``unshare -p -f``) whose PID 1 is a supervisor launcher, so when
  the run ends — normally or on timeout — the kernel SIGKILLs every
  remaining process in that namespace, including descendants that
  escaped the process group with setsid or unshared into a nested
  network namespace; no detached daemon outlives its run. A
  network-namespace sweep remains as a backup for same-netns
  stragglers. For Python
  commands, socket creation is additionally blocked at interpreter
  startup and transitively for descendant Python processes
  (sitecustomize: a socket-attribute patch plus an irremovable audit
  hook, spawn wrappers that force the blocker onto children, and
  ctypes blocked). The Python-level blocker is defense in depth only;
  the namespaces are what actually enforce no-network, and they
  survive deliberate tampering with the interpreter, native code, and
  detached daemons (they stay in the dead namespace, and the kernel
  kills them when the run's PID 1 exits). If the restricted environment cannot
  be built (no ``unshare``, no user-namespace mapping, no mount
  namespace where one is required), the run is refused outright —
  untrusted code never runs unisolated.

This is a restricted execution environment with kernel network
isolation, not a complete OS sandbox: there is no seccomp, no cgroup
(the pids controller was measured unavailable on this host in R8:
cgroup.controllers is empty, writing +pids to cgroup.subtree_control
fails, and no pids.max file appears even in a fresh cgroup2 mount —
so the process-count limit is enforced by downgrading the command to
a non-root uid, not by a cgroup).
R10 (P1-R8-02): each run also gets a fresh per-run identity (never
reused while a lease is live or a residual file/ACL names it — see
_acquire_sandbox_outer_ids) and a fresh empty /tmp and /dev/shm
(tmpfs per run, with only the run's own worktree and run directory
bound back — see _LAUNCHER_SOURCE), so a later run cannot read an
earlier run's private files there. R11 (P1-R8-02): the lease is
bound to the sandbox process tree (PR_SET_PDEATHSIG, so the caller's
death kills the tree) and renewed on a heartbeat for the run's whole
life, with a hard lifetime cap (3600 s); its directory lives under
the calling user's data home, not the temp dir (see _lease_dir_path).
The mount cover reaches only the
listed sensitive paths; files elsewhere stay visible only when no
per-run tmpfs hides them.
refused, only a degraded tier is available (network isolation without
the mount cover) — and that tier is refused outright: when
filesystem.mode == "none" the run is never executed, because there
is no file isolation for the untrusted patch. See _run_restricted.

A verification pass is a scoped verdict about the contract's stated
postcondition. It is not a claim about facts, intent, or safety.
"""
from __future__ import annotations

import ctypes
import errno
import fcntl
import json
import os
import resource
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from pathlib import Path
from typing import Any

from ..canonical import RelayError, canonical, identifier

# R11 (P1-R8-02): libc, loaded once at import (single-threaded) so
# _restricted_preexec can call prctl in the forked child without a
# dlopen there (a dlopen in preexec risks the loader lock in a
# threaded caller). The bootstrap/launcher load their own copy
# after exec (fresh single-threaded processes).
_LIBC = ctypes.CDLL(None, use_errno=True)

MAX_OUTPUT_BYTES = 65_536
_SOCKET_BLOCKER = '''"""RelayPatch verification: no network inside a test run.

Installed as sitecustomize.py on PYTHONPATH for the child process.
Python-level enforcement only, in four layers. None of them is kernel
isolation, and none of them is a guarantee against code that deliberately
tampers with the interpreter itself:

1. The socket module's constructors and resolvers are replaced with a
   function that raises OSError.
2. An audit hook (sys.addaudithook, which cannot be removed) blocks the
   socket creation / connect / resolve events, so the block survives
   importlib.reload(socket) and the socket.SocketType / _socket.socket
   aliases.
3. ctypes is not importable, so raw libc socket()/execve() calls through
   ctypes are closed.
4. Process-spawning calls (subprocess.Popen, os.spawn*, os.exec*,
   os.posix_spawn, os.system, os.popen) are wrapped: a Python child
   always inherits this sitecustomize (PYTHONPATH is forced to carry
   this directory, the -S/-I/-E flags that would skip it are refused,
   user site is off), and a non-Python child is refused outright,
   because it would run outside every layer above.

A descendant can still escape this Python-level layer by removing the
spawn wrappers or the ctypes block from inside the process, by loading
native code, or by outliving this run as a detached daemon — but it
stays inside the run's PID namespace (and inside the network namespace
the host side puts the whole run in, or in a nested network namespace
it creates itself, which likewise has no interfaces), so escaping the
Python layer no longer buys network access, and the kernel kills it
when the run's PID 1 exits. This layer is defense in depth; the namespace is the
enforcement.
"""
import os as _os
import subprocess as _sp
import sys as _sys
from importlib.abc import MetaPathFinder as _MetaPathFinder

_BLOCK_MSG = "network disabled by RelayPatch verification"
_ISOLATION_MSG = ("RelayPatch verification: isolation_violation: "
                  "spawning is restricted to isolated Python processes")
_BLOCKER_DIR = _os.path.dirname(_os.path.abspath(__file__))
# Audit events that prove network use. Deliberately not "socket.*": the
# set must stay explicit so local queries such as gethostname keep working.
_BLOCKED_AUDIT_EVENTS = frozenset((
    "socket.__new__", "socket.connect", "socket.bind", "socket.listen",
    "socket.getaddrinfo", "socket.gethostbyname",
    "socket.gethostbyname_ex"))


def _blocked(*args, **kwargs):
    raise OSError(_BLOCK_MSG)


# --- layer 1: patch the socket module attributes ---------------------
import socket as _socket
_socket.socket = _blocked
_socket.create_connection = _blocked
_socket.socketpair = _blocked
_socket.getaddrinfo = _blocked
_socket.gethostbyname = _blocked
_socket.gethostbyname_ex = _blocked


# --- layer 2: audit hook (irremovable; survives reload(socket)) -----
def _audit_hook(event, args):
    if event in _BLOCKED_AUDIT_EVENTS:
        raise OSError(_BLOCK_MSG)


if hasattr(_sys, "addaudithook"):
    _sys.addaudithook(_audit_hook)
else:
    raise RuntimeError(
        "RelayPatch verification: sys.addaudithook is unavailable; "
        "refusing to run without network isolation")


# --- layer 3: ctypes cannot be imported (raw libc door) -------------
# Only the finder: the import system consults meta_path finders only
# when the name is absent from sys.modules, so a poisoned sys.modules
# entry would short-circuit the finder and let "import ctypes" succeed.
class _BlockCtypes(_MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname in ("ctypes", "_ctypes") \
                or fullname.startswith(("ctypes.", "_ctypes.")):
            raise ImportError(
                "RelayPatch verification: isolation_violation: "
                "ctypes is blocked inside a verification run")
        return None


for _name in ("ctypes", "_ctypes"):
    _sys.modules.pop(_name, None)
_sys.meta_path.insert(0, _BlockCtypes())


# --- layer 4: transitive isolation for spawned processes ------------
def _is_python_program(program):
    if program is None:
        return False
    program = _os.fsdecode(program)
    if program == _sys.executable:
        return True
    base = _os.path.basename(program)
    if base.lower().endswith(".exe"):
        base = base[:-4]
    if base in ("python", "python3"):
        return True
    if base.startswith("python"):
        rest = base[len("python"):]
        return bool(rest) and all(c.isdigit() or c == "." for c in rest)
    return False


def _check_python_flags(argv):
    # Refuse -S/-I/-E (and combined forms such as -SI) before the
    # script / -c / -m token. -W and -X take a value: skip it.
    i = 1
    while i < len(argv):
        tok = argv[i]
        if tok in ("-c", "-m"):
            return
        if tok == "--":
            return
        if tok.startswith("--"):
            i += 1
            continue
        if tok.startswith("-") and len(tok) > 1:
            if any(c in "SIE" for c in tok[1:]):
                raise OSError(_ISOLATION_MSG +
                              ": refusing python flag %r" % (tok,))
            if tok[1:] in ("W", "X"):
                i += 2
                continue
            i += 1
            continue
        return


def _fixed_env(env):
    new_env = dict(_os.environ if env is None else env)
    parts = [p for p in new_env.get("PYTHONPATH", "").split(_os.pathsep)
             if p]
    if _BLOCKER_DIR not in parts:
        parts.insert(0, _BLOCKER_DIR)
    new_env["PYTHONPATH"] = _os.pathsep.join(parts)
    new_env["PYTHONNOUSERSITE"] = "1"
    new_env.pop("PYTHONHOME", None)
    return new_env


def _ensure_os_environ():
    _os.environ["PYTHONPATH"] = _fixed_env(None)["PYTHONPATH"]
    _os.environ["PYTHONNOUSERSITE"] = "1"
    _os.environ.pop("PYTHONHOME", None)


def _guard_spawn(program, argv, env):
    if program is None:
        raise OSError(_ISOLATION_MSG + ": no program to spawn")
    argv = [_os.fsdecode(t) if isinstance(t, bytes) else t for t in argv]
    if not _is_python_program(program):
        raise OSError(_ISOLATION_MSG +
                      ": spawning non-Python executables is not supported "
                      "under network isolation: %r" % (_os.fsdecode(program),))
    _check_python_flags(argv)
    return _fixed_env(env)


class _GuardedPopen(_sp.Popen):
    # Popen.__init__ positional order: args, bufsize, executable, stdin,
    # stdout, stderr, preexec_fn, close_fds, shell, cwd, env, ...
    def __init__(self, args, *a, **kw):
        if kw.get("shell", a[7] if len(a) > 7 else False):
            raise OSError(_ISOLATION_MSG + ": shell=True is not supported")
        if isinstance(args, (str, bytes)):
            argv = [args]
            program = kw.get("executable", args)
        else:
            argv = list(args)
            program = kw.get("executable",
                             a[1] if len(a) > 1 else
                             (argv[0] if argv else None))
        if "env" in kw:
            kw["env"] = _guard_spawn(program, argv, kw["env"])
        elif len(a) > 9:
            a = list(a)
            a[9] = _guard_spawn(program, argv, a[9])
        else:
            kw["env"] = _guard_spawn(program, argv, None)
        super().__init__(args, *a, **kw)


_sp.Popen = _GuardedPopen


def _wrap_spawnl(orig, has_env):
    # spawnl/spawnle: (path, mode, *args[, env]).
    def wrapper(path, mode, *args):
        if has_env:
            env = args[-1] if args else None
            argv = list(args[:-1])
            fixed = _guard_spawn(path, argv, env)
            return orig(path, mode, *argv, fixed)
        _guard_spawn(path, list(args), None)
        _ensure_os_environ()
        return orig(path, mode, *args)
    return wrapper


def _wrap_spawnlp(orig, has_env):
    # spawnlp/spawnlpe: (mode, file, *args[, env]) -- mode FIRST,
    # unlike spawnl. Mixing the two up passes the mode int as the
    # program (found by the regression test).
    def wrapper(mode, file, *args):
        if has_env:
            env = args[-1] if args else None
            argv = list(args[:-1])
            fixed = _guard_spawn(file, argv, env)
            return orig(mode, file, *argv, fixed)
        _guard_spawn(file, list(args), None)
        _ensure_os_environ()
        return orig(mode, file, *args)
    return wrapper


def _wrap_spawnv(orig, has_env):
    # spawnv/spawnve: (path, mode, argv[, env]).
    def wrapper(path, mode, argv, *rest):
        if has_env:
            env = rest[0] if rest else None
            fixed = _guard_spawn(path, list(argv), env)
            return orig(path, mode, argv, fixed)
        _guard_spawn(path, list(argv), None)
        _ensure_os_environ()
        return orig(path, mode, argv)
    return wrapper


def _wrap_spawnvp(orig, has_env):
    # spawnvp/spawnvpe: (mode, file, argv[, env]) -- mode FIRST.
    def wrapper(mode, file, argv, *rest):
        if has_env:
            env = rest[0] if rest else None
            fixed = _guard_spawn(file, list(argv), env)
            return orig(mode, file, argv, fixed)
        _guard_spawn(file, list(argv), None)
        _ensure_os_environ()
        return orig(mode, file, argv)
    return wrapper


def _wrap_execl(orig, has_env):
    def wrapper(path, *args):
        if has_env:
            env = args[-1] if args else None
            argv = list(args[:-1])
            fixed = _guard_spawn(path, argv, env)
            return orig(path, *argv, fixed)
        _guard_spawn(path, list(args), None)
        _ensure_os_environ()
        return orig(path, *args)
    return wrapper


def _wrap_execv(orig, has_env):
    def wrapper(path, argv, *rest):
        if has_env:
            fixed = _guard_spawn(path, list(argv),
                                 rest[0] if rest else None)
            return orig(path, argv, fixed)
        _guard_spawn(path, list(argv), None)
        _ensure_os_environ()
        return orig(path, argv)
    return wrapper


def _refuse_shell(*args, **kwargs):
    raise OSError(_ISOLATION_MSG +
                  ": shell execution is not supported under network isolation")


for _name, _wrap, _has_env in (
        ("spawnl", _wrap_spawnl, False), ("spawnle", _wrap_spawnl, True),
        ("spawnlp", _wrap_spawnlp, False), ("spawnlpe", _wrap_spawnlp, True),
        ("spawnv", _wrap_spawnv, False), ("spawnve", _wrap_spawnv, True),
        ("spawnvp", _wrap_spawnvp, False), ("spawnvpe", _wrap_spawnvp, True)):
    if hasattr(_os, _name):
        setattr(_os, _name, _wrap(getattr(_os, _name), _has_env))
for _name, _wrap, _has_env in (
        ("execv", _wrap_execv, False), ("execve", _wrap_execv, True),
        ("execl", _wrap_execl, False), ("execle", _wrap_execl, True),
        ("execlp", _wrap_execl, False), ("execvp", _wrap_execv, False),
        ("execvpe", _wrap_execv, True), ("execlpe", _wrap_execl, True)):
    if hasattr(_os, _name):
        setattr(_os, _name, _wrap(getattr(_os, _name), _has_env))
_os.system = _refuse_shell
if hasattr(_os, "popen"):
    _os.popen = _refuse_shell


def _wrap_posix_spawn(orig):
    def wrapper(path, argv, env=None, *a, **kw):
        if "env" in kw:
            env = kw.pop("env")
        fixed = _guard_spawn(path, list(argv), env)
        return orig(path, argv, fixed, *a, **kw)
    return wrapper


if hasattr(_os, "posix_spawn"):
    _os.posix_spawn = _wrap_posix_spawn(_os.posix_spawn)
if hasattr(_os, "posix_spawnp"):
    _os.posix_spawnp = _wrap_posix_spawn(_os.posix_spawnp)


# _posixsubprocess.fork_exec is deliberately NOT wrapped: it is a private
# API with a bytes-only, rigid positional signature, and wrapping it
# breaks stdlib multiprocessing (the resource tracker spawns through it;
# a naive wrapper raises TypeError there). The public spawn paths are
# already guarded (subprocess.Popen above, os.posix_spawn below), and a
# fork_exec child with env=None inherits this process's environment, so
# it still gets the blocker through normal inheritance. Direct
# _posixsubprocess.fork_exec use with a scrubbed env is a documented
# residual escape, not a supported path.
'''


def _is_relative(path: str) -> bool:
    return bool(path) and not Path(path).is_absolute() and ".." not in Path(path).parts


def _under(path: str, directory: str) -> bool:
    parts = Path(path).parts
    base = Path(directory).parts
    return len(parts) >= len(base) and parts[:len(base)] == base


def _is_python_command(argv: list[str]) -> bool:
    """True when argv[0] names a Python interpreter.

    Versioned names (python3.12) count: the old check only recognised
    exactly "python"/"python3", so a trusted command naming python3.12
    silently ran with no socket blocker at all.
    """
    if not argv:
        return False
    if argv[0].endswith("/python") or argv[0].endswith("/python3"):
        return True
    base = Path(argv[0]).name
    if base in ("python", "python3"):
        return True
    if base.startswith("python"):
        rest = base[len("python"):]
        return bool(rest) and all(c.isdigit() or c == "." for c in rest)
    return False


def _has_isolation_defeating_flag(argv: list[str]) -> str | None:
    """Return the first -S/-I/-E flag in a Python argv, else None.

    Same scan as _check_python_flags inside the sitecustomize blocker:
    flags before the script / -c / -m token, combined forms included,
    -W/-X values skipped. -S/-I/-E make the interpreter skip
    sitecustomize (and -E ignores PYTHONPATH entirely), so a trusted
    command carrying one cannot run isolated.
    """
    i = 1
    while i < len(argv):
        tok = argv[i]
        if tok in ("-c", "-m"):
            return None
        if tok == "--":
            return None
        if tok.startswith("--"):
            i += 1
            continue
        if tok.startswith("-") and len(tok) > 1:
            if any(c in "SIE" for c in tok[1:]):
                return tok
            if tok[1:] in ("W", "X"):
                i += 2
                continue
            i += 1
            continue
        return None
    return None


def _find_startup_files(worktree: str) -> list[str]:
    """Startup files planted in the worktree.

    sitecustomize.py / usercustomize.py are executed by the site module
    at interpreter startup from any directory on sys.path. A model patch
    could plant one to undo the blocker, so the worktree must not
    contain any (verified empirically: a file in the worktree root does
    not shadow the PYTHONPATH blocker under -c/-m, but the refusal is
    cheap fail-closed insurance for other invocation shapes).
    """
    found: list[str] = []
    for path in sorted(Path(worktree).rglob("*")):
        if path.is_file() and path.name in ("sitecustomize.py",
                                            "usercustomize.py"):
            found.append(str(path.relative_to(worktree)))
    return found


class TrustedConfig:
    """Pre-registered commands. Only a name from this config may run.

    Shape: {"commands": {name: {"argv": [...], "timeout_seconds": int,
    "allowed_dirs": [rel ...], "protected_dirs": [rel ...]}}}.
    ``allowed_dirs`` defaults to ["."] (the whole worktree);
    ``protected_dirs`` defaults to ["tests"].
    """

    def __init__(self, config: Any):
        if not isinstance(config, dict) or set(config) != {"commands"}:
            raise RelayError("trusted config must carry only commands")
        commands = config["commands"]
        if not isinstance(commands, dict) or not commands:
            raise RelayError("trusted config needs at least one command")
        self._commands: dict[str, dict[str, Any]] = {}
        for name, spec in commands.items():
            identifier(name)
            if not isinstance(spec, dict):
                raise RelayError("command spec must be an object")
            argv = spec.get("argv")
            if not isinstance(argv, list) or not argv \
                    or any(not isinstance(a, str) or not a for a in argv):
                raise RelayError("command argv must be a non-empty string list")
            timeout = spec.get("timeout_seconds", 120)
            if type(timeout) is not int or not 1 <= timeout <= 3600:
                raise RelayError("timeout_seconds must be 1..3600")
            for key in ("allowed_dirs", "protected_dirs"):
                dirs = spec.get(key, ["."] if key == "allowed_dirs" else ["tests"])
                if not isinstance(dirs, list) \
                        or any(not isinstance(d, str) or not _is_relative(d)
                               for d in dirs):
                    raise RelayError(key + " must be relative directory paths")
            self._commands[name] = {
                "argv": list(argv), "timeout_seconds": timeout,
                "allowed_dirs": list(spec.get("allowed_dirs", ["."])),
                "protected_dirs": list(spec.get("protected_dirs", ["tests"])),
            }

    def get(self, name: str) -> dict[str, Any]:
        try:
            return self._commands[name]
        except KeyError as exc:
            raise RelayError("command not in trusted configuration: " + name) from exc

    def names(self) -> list[str]:
        return sorted(self._commands)


def _flatten(value: Any, prefix: str, out: dict[str, Any]) -> None:
    if isinstance(value, dict):
        for key in sorted(value):
            _flatten(value[key], prefix + key + ".", out)
    else:
        out[prefix[:-1]] = value


class StructuredVerifier:
    """Canonical field-by-field comparison of expected vs actual."""

    @staticmethod
    def verify(expected: Any, actual: Any,
               required_fields: list[str] | None = None) -> dict[str, Any]:
        canonical(expected)
        canonical(actual)
        wanted = None if required_fields is None else set(required_fields)
        flat_expected: dict[str, Any] = {}
        flat_actual: dict[str, Any] = {}
        _flatten(expected, "", flat_expected)
        _flatten(actual, "", flat_actual)
        missing: list[str] = []
        mismatches: list[dict[str, Any]] = []
        checked = 0
        for field in sorted(flat_expected):
            if wanted is not None and field not in wanted:
                continue
            checked += 1
            if field not in flat_actual:
                missing.append(field)
            elif canonical(flat_expected[field]) != canonical(flat_actual[field]):
                mismatches.append({"field": field,
                                   "expected": flat_expected[field],
                                   "actual": flat_actual[field]})
        return {"passed": not missing and not mismatches,
                "missing": missing, "mismatches": mismatches,
                "checked_fields": checked}


# --- R5: restricted execution environment (W11 full contract) -------
# The whole trusted command runs inside a fresh user+network namespace
# with no interfaces (loopback down), created by `unshare`. The
# namespace is inherited across fork/exec, so every descendant —
# Python, native, or spawned through a path the Python-level blocker
# does not wrap (_posixsubprocess.fork_exec, detached daemons) — stays
# in it, and no code inside can leave: setns back to the host namespace
# needs CAP_SYS_ADMIN in the user namespace that owns the host
# namespace, which nothing inside the new user namespace has (verified
# live: opening /proc/1/ns/net fails with PermissionError, and bringing
# lo up inside still leaves no route anywhere).
#
# On top of the network namespace, the full tier adds a mount namespace
# (`-m`): a trusted launcher (a Python script run as `python3 -S`,
# calling mount(2) through ctypes, so it needs no fork and no
# `mount`/`sh` binary), run inside the namespace before the command,
# covers sensitive host paths — the whole /home tree, /root, /etc/ssh
# (empty tmpfs) and /etc/shadow, /etc/gshadow (bound to /dev/null, so
# reads return empty) — then execs the command. The worktree (in /tmp)
# and the Python interpreter/stdlib (in /usr) are deliberately not
# covered. The mount cover is verified by the probe below, and a
# launcher failure at run time refuses the run.
#
# Two tiers are probed in order. The full tier builds a user namespace
# whose uid/gid map has two lines (inner 0 -> the invoking user, inner
# 1000 -> a dedicated sandbox identity verified to belong to no real
# host account — R9, P1-R8-02, see _select_sandbox_outer_ids), so
# mounts work and the worktree stays
# accessible, and the untrusted command runs as inner uid 1000, never as
# the namespace root (R8, P1-R7-01: the kernel does not enforce
# RLIMIT_NPROC for real uid 0, so a root-mapped run had no process-count
# limit at all). The map is written by a trusted bootstrap process from
# the parent side — a uid_map can only be written once, and only by a
# process that still holds CAP_SETUID in the parent namespace — before
# the namespace's first command execs (see _BOOTSTRAP_SOURCE). On this VM,
# unprivileged users cannot write uid_map
# (apparmor_restrict_unprivileged_userns=1), so the full-tier map fails
# for them and the probe falls back to plain `-U -n`: the degraded tier. The
# degraded tier still isolates the network, but it cannot mount
# (verified live: mount(2) fails with EPERM — an unmapped uid has no
# capabilities in the new user namespace), and the "runs as nobody"
# appearance gives no file protection at all (verified live: a process
# under `-U -n` still reads root-owned 0600 files, because file access
# is checked against the real kuid, which is the invoking user's). The
# degraded tier is therefore network isolation only, and _run_restricted
# refuses to execute anything in it (filesystem.mode == "none" raises
# RelayError: isolation_violation before any run directory or launcher
# is built): a run with no file isolation must never execute an
# untrusted patch. The probe still detects and records the degraded
# tier — the probe runs only trusted code of our own, never a patch —
# so a non-root host is diagnosable instead of silently running
# unprotected. The file-system limitation is documented in
# artifacts/R5/w11_execution_safety.md and
# artifacts/R6/w11_degraded_fix.md. The fallback is taken only
# when the full-tier mapping itself is refused; any other failure of the
# full tier (e.g. a mount that will not work) refuses the run outright
# instead of silently degrading.
#
# Resource limits. CPU 120 s (SIGXCPU, then SIGKILL), address space
# 2 GiB (allocations fail), and 256 open files are set in the forked
# child (preexec_fn, inherited across exec/fork) and bind each process
# of the run. The process-count limit (256) is different: it is applied
# inside the sandbox by the launcher, after the launcher has downgraded
# the command to inner uid 1000 (see _LAUNCHER_SOURCE). That placement
# is the R8 fix for P1-R7-01 and is load-bearing in two ways. First,
# RLIMIT_NPROC is not enforced by the kernel for real uid 0 or for a
# process with CAP_SYS_ADMIN/CAP_SYS_RESOURCE, so a limit set on a
# root-mapped run is a label, not a limit: GPT's R7 retest showed a
# 40-child fork probe succeeding under a limit of 20 (exit 0 /
# FORK_ALL_OK) while the run record still reported max_processes: 20.
# The downgrade to a non-root uid is what makes the limit real. Second,
# the limit must not be set on the host side before the namespaces are
# built: set there, it counts host-wide for the invoking uid, so a
# small test limit already refuses the sandbox's own first fork
# (verified live: NPROC=20 in preexec makes `unshare -f` fail with
# "Resource temporarily unavailable" while the host already has 38
# tasks for that uid), and a limit set inside a fresh user namespace
# counts only that namespace's tasks (verified live: the same limit
# set inside blocks a 40-fork probe after 18 children). With the
# downgrade, the counted uid starts near zero inside the sandbox, so
# the limit needs no host calibration any more. The values are
# module constants so tests can lower them to trigger each limit
# quickly; the run record carries the values actually applied.
#
# Process-tree termination (R7, P1-R6-01): the child runs in a new
# session (setsid in preexec_fn), and the whole run lives in a fresh
# PID namespace (``unshare -p -f``; see _SANDBOX_PREFIX_CANDIDATES).
# The launcher is the PID namespace's PID 1 and supervises the
# command (fork + wait, reaping orphans); when the command exits, or
# when a timeout killpg kills the launcher, PID 1 exits and the
# kernel SIGKILLs every remaining process in the PID namespace. That
# covers descendants the old mechanism missed: a child that unshares
# into a nested network namespace and detaches with setsid is still
# in the run's PID namespace, so it dies with the run (R6 proved the
# old netns sweep missed exactly this shape). The command itself must
# NOT be PID 1: a PID-namespace init ignores signals sent from inside
# its own namespace (verified live: self-SIGTERM and self-SIGKILL as
# PID 1 both return normally, and a CPU-limit busy loop as PID 1
# exits 1 with "unshare: sigprocmask unblock failed" instead of dying
# by signal), so the launcher supervises from PID 1 and the command
# runs as PID 2, where signals and resource limits behave normally.
# The launcher writes the command's exact wait status to
# $RELAYPATCH_CMD_STATUS_FILE ("exit:N" / "signal:S") so the host can
# report a signal death as a negative exit code. A sweep then kills
# anything left in the run's network namespace (found by scanning
# /proc for the namespace id the launcher records) as a backup; it
# normally finds nothing, because the kernel already killed the
# stragglers. If anything is still in the namespace after the sweep,
# the run is refused. A cgroup mechanism was measured and not used:
# inside `unshare -U -r`, mkdir + cgroup.procs + cgroup.kill do work,
# but memory.max is absent (the memory controller is not enabled on
# this host's cgroup v2 tree), creation fails with EPERM for a
# non-root user, and a cgroup needs host-side lifecycle/cleanup; the
# PID namespace gives the same kill guarantee with no host-side state.
# R8 re-measured the pids controller separately for P1-R7-01 (it is not
# the same question as memory.max): on this host cgroup.controllers is
# empty, writing +pids to cgroup.subtree_control fails, no pids.max file
# appears even in a fresh cgroup2 mount, and a fresh cgroup2 mount made
# inside a user+cgroup namespace also shows no controllers — so a
# per-run cgroup pids.max cannot be established here at all, and the
# downgrade above is the mechanism instead of a cgroup. Where a pids
# controller is present (GPT's R7 host had pids.max = max at the cgroup
# root), the downgrade still applies: it needs no host cgroup state and
# is verified by the same regression test on either host.
# bwrap was measured as an alternative and rejected: on this VM it
# fails at loopback setup ("Failed RTM_NEWADDR: No child processes")
# before running anything, while unshare works.
#
# This is a restricted execution environment with kernel network
# isolation, not a complete OS sandbox: no seccomp, no cgroups, and the
# mount cover reaches only the listed paths.
# R9 (P1-R8-02): the command child sets PR_SET_NO_NEW_PRIVS after the
# downgrade and before exec (see _LAUNCHER_SOURCE): exec-time privilege
# gain (setuid/setgid bits, file capabilities) is off for the whole
# command tree, whatever spawn path is used. It does not restrict
# non-exec privilege paths (see artifacts/R9/p1_r8_01_fix.md §11).
# R9 (P1-R8-02): the downgrade identity is a dedicated sandbox
# identity, never the invoking uid plus one (which on a true-root host
# is daemon, uid 1 — see artifacts/R9/p1_r8_02_fix.md): the outer uid
# and gid come from _select_sandbox_outer_ids (a configured
# subordinate range first, else the first verified-free id in a
# documented reserved range), and the bootstrap child clears its
# supplementary groups before creating the user namespace, because
# once the parent writes setgroups "deny" no process in the namespace
# can call setgroups() again (see _BOOTSTRAP_SOURCE). If no safe
# identity can be established, the run is refused outright.
_SANDBOX_PREFIX_CANDIDATES: tuple[tuple[str, ...], ...] = (
    # R11 (P1-R8-02, GPT R10 §一.1): each run gets its own IPC
    # namespace (CLONE_NEWIPC, "-i"). Without it two runs shared one
    # IPC namespace and a POSIX message queue — or a System V message
    # queue, semaphore set or shared-memory segment — created 0600 by
    # Run A survived it and was readable by Run B reusing the same
    # outer identity: IPC objects are not files under the residual-scan
    # roots, and the per-run /tmp tmpfs does not hide them. With "-i",
    # mq_open / msgget / semget / shmget in one run cannot name an
    # object created in another run's namespace, whatever identity the
    # runs hold. Both candidates carry it: the full tier (bootstrap-made
    # user namespace) and the degraded tier (the CLI-made user namespace
    # — its creator holds CAP_SYS_ADMIN in it, so it can create the IPC
    # namespace in the same unshare call).
    # R8: the user namespace is no longer made by the `unshare` CLI
    # (`-U -r` only ever writes a single-line map). The trusted
    # bootstrap (_BOOTSTRAP_SOURCE) creates it with the two-line map
    # before exec'ing this prefix, so the full tier carries no -U here;
    # the degraded tier keeps -U because the CLI must create its
    # (unmapped) user namespace in the same process that then creates
    # the network namespace — an unmapped uid loses the creator
    # capabilities across an exec, so a bootstrap-made unmapped
    # namespace cannot then create a network namespace.
    ("unshare", "-m", "-n", "-p", "-f", "-i"),
    ("unshare", "-U", "-n", "-p", "-f", "-i"),
)
# Inner uid/gid the untrusted command runs as (R8, P1-R7-01). The
# bootstrap maps this inner uid to a dedicated sandbox identity in
# the parent namespace (see _select_sandbox_outer_ids — R9, P1-R8-02;
# never the invoking uid plus one), so its kernel uid is never 0 and
# RLIMIT_NPROC is enforced for it. A test seam: setting it to None
# disables the downgrade (the launcher then runs the command as the
# namespace root), so the regression test's uid assertion must fail.
_DOWNGRADE_UID: Any = 1000
# R9 (P1-R8-02): where the dedicated sandbox identity comes from.
# Paths are module constants so tests can point them at scratch
# files (test seams); the ranges are constants so tests can exhaust
# them to prove the fail-closed path.
_SUBUID_PATH = "/etc/subuid"
_SUBGID_PATH = "/etc/subgid"
# Reserved fallback range for the sandbox identity (both uid and
# gid). Basis, documented: the lower bound is this host's login.defs
# UID_MAX / GID_MAX (60000) — useradd never allocates a regular user
# at or above it by default; the upper bound is one below systemd's
# dynamic-user range (61184-65519), so no dynamically allocated
# service user can fall in it either; and the range stays clear of
# 65534 (nobody) and 65535 (the kernel overflow id, never a real
# identity). The range alone is NOT the guarantee: every candidate
# is verified free at selection time (name database, /etc/passwd and
# /etc/group, and live processes) and re-checked by the bootstrap
# before the map is written, and an exhausted or unmappable range
# refuses the run (see _select_sandbox_outer_ids). R10 (P1-R8-02):
# selection alone is not the allocation either — a run holds its
# identity under an atomic lease (see _acquire_sandbox_outer_ids),
# and a candidate is also refused when the residual scan finds a
# file it owns, or a POSIX ACL naming it, anywhere under
# _SANDBOX_SCAN_ROOTS (see _scan_residual_owners). An identity is
# reused across runs only when no lease is live for it and the scan
# proves no residual file or ACL names it.
_RESERVED_UID_RANGE = (60000, 61183)
_RESERVED_GID_RANGE = (60000, 61183)
# R10 (P1-R8-02): per-run identity leases. A lease file holds only
# {"run_id", "pid", "expires"} — no secret, no path, no command.
# The lease directory is owned by the calling uid (mode 0700) and
# persists across runs, so a lease outlives the process that took
# it; a run that dies without releasing still blocks its identity
# until the lease expires (TTL below) or its pid is observed dead.
# _SANDBOX_LEASE_DIR is a test seam: None means the default under
# the calling user's data home (see _lease_dir_path); tests point it
# at a scratch directory.
# _SANDBOX_LEASE_ENABLED / _SANDBOX_SCAN_ENABLED /
# _SANDBOX_TMP_ISOLATION / _SANDBOX_MQUEUE_REMOUNT are mutation seams
# (same pattern as
# _DOWNGRADE_UID=None / _PROCESS_TREE_KILL=False): setting one
# False disables that layer, so the regression tests can prove each
# layer is load-bearing. Production must never set them False.
# R11 (P1-R8-02, GPT R10 §一.2): the lease is bound to the sandbox
# process tree, not just to the calling pid (see _lease_is_stale):
# the lease file also carries "sandbox_pid" (the _popen_sandbox
# child, bound by _SandboxLease.bind_sandbox_pid once the sandbox
# starts) and "renewals" (how many times the lease was renewed).
# A lease is stale only when every holder process is dead (caller
# AND sandbox tree) or when it is past expiry plus the grace below
# — a dead caller alone never frees a live sandbox tree's identity.
# The run renews its lease on a heartbeat (see _lease_renewal_loop):
# the renewal interval is TTL/60, the grace covers five missed
# renewals, and a lease never lives past acquire time plus
# _SANDBOX_LEASE_MAX_LIFETIME_SECONDS (== the TrustedConfig maximum
# timeout_seconds, 3600): the renewal count is capped at
# ceil(max_lifetime / interval), so renewal is bounded, never open
# ended. _SANDBOX_LEASE_RENEWAL_ENABLED False disables the heartbeat
# (mutation seam) and _SANDBOX_PDEATHSIG None disables the
# parent-death signal (mutation seam); production must never disable
# either.
# R12 (P1-R8-02, GPT R11 §三): the binding is now to the verifiable
# whole tree, not one bootstrap pid (see
# _SandboxLease.bind_sandbox_tree): the lease also carries "pidns"
# and "netns" (the run's PID and network namespace ids, written by
# the launcher), and _lease_is_stale judges the tree by whether any
# process is still in those namespaces. The R11 rule that reclaimed
# a lease past expiry + grace whatever was alive is gone: a live
# tree protects its identity forever, past expiry and past grace.
# Stale is fail-closed throughout -- when tree-liveness evidence is
# unavailable (no namespaces recorded, or /proc unreadable) the
# lease is judged live, never released (see _lease_is_stale).
_SANDBOX_LEASE_TTL_SECONDS = 3600
_SANDBOX_LEASE_RENEW_INTERVAL_SECONDS = 60
_SANDBOX_LEASE_GRACE_SECONDS = 300
_SANDBOX_LEASE_MAX_LIFETIME_SECONDS = 3600
_SANDBOX_LEASE_DIR: Any = None
_SANDBOX_LEASE_ENABLED: Any = True
_SANDBOX_LEASE_RENEWAL_ENABLED: Any = True
# R12 (P1-R8-02, GPT R11 §三): fault-injection seams for the
# parent-death pipe and the caller-pid channel. Neither is ever set
# in production; each only ever forces a refusal, never a pass.
# _SANDBOX_PARENT_PIPE_FAULT is None (no fault) or "create" |
# "badfd" | "readerror": _run_restricted carries it to the bootstrap
# as RELAYPATCH_PARENT_PIPE_FAULT (see _BOOTSTRAP_SOURCE).
# _SANDBOX_CALLER_PID_FAULT == "absent" makes _popen_sandbox pass no
# known parent pid to the child's preexec, which must then refuse
# (see _restricted_preexec).
_SANDBOX_PARENT_PIPE_FAULT: Any = None
_SANDBOX_CALLER_PID_FAULT: Any = None
# R11 (P1-R8-02): the parent-death signal for the sandbox tree
# (prctl PR_SET_PDEATHSIG): SIGKILL, which cannot be caught, blocked
# or ignored — and which the kernel still delivers to a PID
# namespace's init (unlike SIGTERM, which a namespace init with the
# default disposition ignores). None disables it (mutation seam).
_SANDBOX_PDEATHSIG: Any = signal.SIGKILL
# prctl options for the parent-death signal (host side; the
# bootstrap and launcher carry their own copies inside their source).
_PR_SET_PDEATHSIG = 1
_PR_GET_PDEATHSIG = 2
_SANDBOX_SCAN_ENABLED: Any = True
_SANDBOX_TMP_ISOLATION: Any = True
# R11 (P1-R8-02): remount a fresh mqueue filesystem on /dev/mqueue
# in every run (see _LAUNCHER_SOURCE), so the /dev/mqueue view shows
# the run's own IPC namespace instead of the host's. Mutation seam
# like _SANDBOX_TMP_ISOLATION above.
_SANDBOX_MQUEUE_REMOUNT: Any = True
# R10 (P1-R8-02): residual-scan roots — the writable paths outside
# the worktree a sandboxed run can reach. /tmp and /dev/shm get a
# fresh tmpfs per run and /var/tmp is hidden by the /var cover, so
# the scan is defense in depth for those; it is the primary guard
# for anything the tmpfs does not hide. R11 (P1-R8-02): POSIX
# message queues and System V IPC objects are NOT files under these
# roots and are NOT scanned — they are isolated by the per-run IPC
# namespace instead (see _SANDBOX_PREFIX_CANDIDATES); see
# artifacts/R11/p1_r8_02_ipc_fix.md §6 for why /dev/mqueue is not
# added as a scan root. The walk is bounded by
# _SANDBOX_SCAN_MAX_ENTRIES (exceeding it refuses the run — see
# _scan_residual_owners) and never follows symlinks. A test seam:
# tests point _SANDBOX_SCAN_ROOTS at scratch directories.
_SANDBOX_SCAN_ROOTS: tuple[str, ...] = ("/tmp", "/var/tmp", "/dev/shm")
_SANDBOX_SCAN_MAX_ENTRIES = 100000
# R10 (P1-R8-02): extra /tmp directories bound back into the fresh
# per-run /tmp tmpfs, besides the worktree and the run directory
# (see _run_restricted / _probe_sandbox_prefix). Empty by default:
# in production nothing else under /tmp is visible inside a run.
# A test seam only — the setuid-probe test uses it to pass its
# pre-built binary directory into the sandbox. Every entry must be
# a directory strictly under /tmp (or $TMPDIR); the launcher
# refuses anything else.
_SANDBOX_TMP_BIND_BACKS: tuple[str, ...] = ()
# R10 (P1-R8-02): POSIX ACL reader seam for the residual scan.
# None means the real reader (os.listxattr / os.getxattr on
# system.posix_acl_access and system.posix_acl_default). Tests
# inject a callable(path) -> (access_bytes | None, default_bytes |
# None) to exercise the ACL branch on hosts whose filesystems
# refuse real ACLs (verified on this VM: setxattr of a POSIX ACL
# fails EOPNOTSUPP on /tmp, /dev/shm, /var/tmp and /home).
# R11 (P1-R8-02): a reader failure (injected or real) is
# fail-closed — _acl_ids_for raises RelayError (isolation_violation)
# instead of reporting an empty ACL set; see _acl_ids_for.
_SANDBOX_ACL_READER: Any = None
# R9 (P1-R8-01): set PR_SET_NO_NEW_PRIVS on the untrusted command
# before exec (see _LAUNCHER_SOURCE). 1 (default) sets it; a test
# seam: setting it to None does not set it at all, so the adversarial
# regression test must fail on a host whose own no_new_privs is 0
# (on this VM the host already sets it for every process, so the
# bypass is unobservable here either way — see
# artifacts/R9/p1_r8_01_fix.md §1/§10). Remounting every reachable
# filesystem nosuid was evaluated and NOT adopted: no_new_privs is per-process,
# inherited across fork+exec and irreversible, so it covers every
# spawn path (posix_spawn, fork_exec, execve) on every filesystem,
# while a mount-by-mount nosuid boundary is fragile (a missed mount
# reopens the hole) and redundant given the prctl.
_NO_NEW_PRIVS: Any = 1
# clone flag for a new user namespace (os.unshare takes the raw flag).
_CLONE_NEWUSER = 0x10000000
# Resource limits applied to every process of a run (see above).
_RLIMIT_CPU_SECONDS = 120
_RLIMIT_AS_BYTES = 2 * 1024 ** 3
_RLIMIT_NPROC = 256
_RLIMIT_NOFILE = 256
# Kill the run's process group on timeout (and sweep stragglers after a
# completed run). A test seam: setting it False skips the killpg +
# sweep, so a timed-out run leaks its processes (the regression test
# must then fail on the residual); a normally completed run is still
# cleaned up by the kernel when the launcher exits as PID 1, so the
# daemon test does not depend on this flag any more.
_PROCESS_TREE_KILL = True
_SANDBOX_PROBE_CODE = (
    "import os, sys\n"
    "secret, marker = sys.argv[1], sys.argv[2]\n"
    "print('SECRET_HIDDEN' if not secret or not os.path.exists(secret) "
    "else 'SECRET_VISIBLE')\n"
    "print('UID', os.getuid())\n"
    "groups = [l.split(':', 1)[1].split() for l in "
    "open('/proc/self/status') if l.startswith('Groups:')]\n"
    "print('GROUPS', groups[0] if groups else 'MISSING')\n"
    "open(marker, 'w').write('sandbox-ok')\n"
    "print('MARKER_WRITTEN')\n"
)
_UNSET: Any = object()
# Cached probe result: a working prefix (list), or None when the
# restricted environment cannot be built on this machine.
_SANDBOX_PREFIX: Any = _UNSET
# Cached file-isolation mode from the same probe: "mount_cover" (the
# full tier) or "none" (the degraded tier: network only).
_SANDBOX_FILE_MODE: Any = _UNSET
# Cached cover targets for the full tier (see _file_cover_targets).
_SANDBOX_COVERS: Any = _UNSET


def _file_cover_targets() -> list[str]:
    """Sensitive host paths the full tier covers with empty mounts.

    Directories get an empty tmpfs, files get /dev/null bound over
    them (see _sandbox_launcher). A target under another target is
    redundant and dropped (mounting the parent already hides it).
    Non-existent targets are harmless: the launcher skips them.
    """
    # R6: the cover is extended beyond the R5 set (see
    # artifacts/R6/w11_degraded_fix.md for the per-path evidence).
    # Directories get an empty tmpfs, files get /dev/null bound over
    # them; the launcher skips targets that do not exist on the host.
    # Deliberately NOT covered here: /usr (the interpreter), /tmp
    # and /dev/shm (those get a fresh empty tmpfs per run instead,
    # with only the run's own worktree and run directory bound back
    # — R10, P1-R8-02, see _LAUNCHER_SOURCE; covering them with the
    # static cover would hide the worktree itself), /proc and /sys
    # (namespace bookkeeping),
    # and the runtime/NSS files /etc/passwd, /etc/group,
    # /etc/localtime, /etc/nsswitch.conf, /etc/hostname, /etc/hosts,
    # /etc/resolv.conf, /etc/machine-id (needed at runtime, not
    # credential material).
    targets = ["/home", "/root", "/etc/ssh", "/etc/shadow", "/etc/gshadow",
               "/var", "/opt", "/srv", "/mnt", "/media",
               "/etc/sudoers.d", "/etc/cron.d", "/etc/ssl/private",
               "/etc/sudoers", "/etc/shadow-", "/etc/gshadow-",
               "/etc/passwd-", "/etc/group-", "/etc/environment",
               "/etc/crontab"]
    home = os.environ.get("HOME", "")
    if home and os.path.isabs(home):
        targets.append(home)
    kept: list[str] = []
    for target in sorted(set(targets)):
        if any(target != other and _under(target, other)
               for other in targets):
            continue
        kept.append(target)
    return kept


# Bootstrap run on the host side of the user namespace (R8, P1-R7-01).
# A Python script (run as `python3 -S bootstrap.py`): it forks a child
# that creates the run's user namespace, then writes the child's
# uid/gid map itself — a map can only be written once, and only by a
# process that still holds CAP_SETUID/CAP_SETGID in the parent
# namespace, so the child cannot write its own two-line map (verified
# live: a self-write fails with EPERM, and a map cannot be rewritten
# afterwards even by a privileged parent). The map has two lines
# (inner 0 -> invoking uid, inner _DOWNGRADE_UID -> the dedicated
# sandbox identity from _select_sandbox_outer_ids, read from
# $RELAYPATCH_DOWNGRADE_OUTER_UID / $RELAYPATCH_DOWNGRADE_OUTER_GID;
# R9, P1-R8-02). The child then execs the
# `unshare` prefix, which creates the mount/network/PID namespaces.
# R9 (P1-R8-02): supplementary groups. The forked child clears its
# supplementary groups (os.setgroups([])) before it creates the user
# namespace — that is the only point at which the clear can happen:
# the parent writes setgroups "deny" for the child before writing the
# maps, and once "deny" is written no process in the namespace can
# call setgroups() again (verified live: a setgroups([]) after the
# deny fails EPERM, and so does one after unshare but before the
# maps are written — see artifacts/R9/p1_r8_02_fix.md §4). The clear
# is attempted before unshare and, if that fails, once more after
# unshare; if the child still carries groups, it exits 125 without
# exec'ing anything (fail closed). When the child inherits no groups
# at all there is nothing to clear and no call is made. The launcher
# re-checks the invariant inside the sandbox (its Groups line must be
# empty for a downgraded command) and refuses the run otherwise, so a
# future regression that re-introduces groups fails closed instead of
# running with them. The bootstrap parent also re-validates the outer
# ids against /etc/passwd and /etc/group immediately before writing
# the maps, so an account created between selection and the map write
# still refuses the run; the map write itself proves mappability
# (an unmappable outer id fails with EPERM and exits 125).
# The bootstrap waits for the child and exits with its status
# (128+signal for a signal death), so the host sees the launcher's
# exit code. A map failure prints the setup-failed marker and exits
# 125 without ever exec'ing the command: the run is refused, never
# run unisolated. The degraded tier takes a different path on purpose:
# it execs the `unshare` prefix directly, without creating a user
# namespace first — an unmapped uid loses the creator capabilities
# across an exec (verified live: `unshare -n` then fails with
# EPERM), so the CLI must create its unmapped user namespace in the
# same process that then creates the network namespace.
_BOOTSTRAP_SOURCE = '''"""RelayPatch R8 sandbox bootstrap (trusted, host side)."""
import ctypes
import os
import select
import signal
import sys
import time

_CLONE_NEWUSER = 0x10000000


def _write_one(path, data):
    fd = os.open(path, os.O_WRONLY)
    try:
        os.write(fd, data.encode())
    finally:
        os.close(fd)


def _id_in_file(path, ident):
    # R9 (P1-R8-02): True when the third field of any line in a
    # passwd/group-style file equals ident. A file that cannot be
    # read counts as "not present" here (the host-side selection
    # already did the full check; this is the last-moment re-check).
    try:
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                parts = line.split(":")
                if len(parts) > 2 and parts[2].strip() == str(ident):
                    return True
    except OSError:
        return False
    return False


def _main():
    args = sys.argv[1:]
    if len(args) < 2 or args[0] not in ("--full", "--degraded") \\
            or args[1] != "--":
        print("relaypatch-sandbox-setup-failed: bad bootstrap args",
              file=sys.stderr)
        return 125
    full_tier = args[0] == "--full"
    argv = args[2:]
    if not argv:
        print("relaypatch-sandbox-setup-failed: no command",
              file=sys.stderr)
        return 125
    # R11 (P1-R8-02): parent-death pipe for the launcher. The
    # launcher is PID 1 of a new PID namespace, so getppid() there
    # returns 0 (its parent is outside the namespace) and cannot
    # tell whether the parent died before PDEATHSIG was set. A pipe
    # whose write end only this bootstrap holds does: the read end
    # is inherited down the chain (bootstrap -> unshare ->
    # launcher) and reads EOF exactly when this bootstrap dies.
    # The fds are made inheritable (os.pipe() is CLOEXEC by
    # default) and their numbers travel in the environ, so they
    # survive the execs. Created before the tier branch so both
    # tiers get it.
    # R12 (P1-R8-02, GPT R11 §三 R12-01): the pipe is mandatory. If
    # it cannot be created the run is refused here (exit 125 with
    # the setup-failed marker), never run with both fds None and a
    # vacuous getppid() fallback in the launcher.
    # RELAYPATCH_PARENT_PIPE_FAULT is the deterministic
    # fault-injection seam (tests only; carried by _run_restricted
    # from _SANDBOX_PARENT_PIPE_FAULT): "create" fails the creation
    # here; "badfd" publishes bogus fd numbers and "readerror"
    # publishes a directory fd as the read end, so the launcher's
    # check must refuse (see _LAUNCHER_SOURCE). The seam only ever
    # forces a refusal.
    _pipe_fault = os.environ.get("RELAYPATCH_PARENT_PIPE_FAULT", "")
    if _pipe_fault == "create":
        print("relaypatch-sandbox-setup-failed: parent-death pipe: "
              "simulated creation failure", file=sys.stderr)
        return 125
    try:
        _pd_r, _pd_w = os.pipe()
        os.set_inheritable(_pd_r, True)
        os.set_inheritable(_pd_w, True)
        os.environ["RELAYPATCH_PARENT_PIPE_R"] = str(_pd_r)
        os.environ["RELAYPATCH_PARENT_PIPE_W"] = str(_pd_w)
    except OSError as exc:
        print("relaypatch-sandbox-setup-failed: parent-death pipe: %s"
              % exc, file=sys.stderr)
        return 125
    if _pipe_fault == "badfd":
        for _fd in (_pd_r, _pd_w):
            try:
                os.close(_fd)
            except OSError:
                pass
        os.environ["RELAYPATCH_PARENT_PIPE_R"] = "999999"
        os.environ["RELAYPATCH_PARENT_PIPE_W"] = "999998"
        _pd_r, _pd_w = 999999, 999998
    elif _pipe_fault == "readerror":
        for _fd in (_pd_r, _pd_w):
            try:
                os.close(_fd)
            except OSError:
                pass
        _dir_fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY)
        os.set_inheritable(_dir_fd, True)
        os.environ["RELAYPATCH_PARENT_PIPE_R"] = str(_dir_fd)
        os.environ["RELAYPATCH_PARENT_PIPE_W"] = "999998"
        _pd_r, _pd_w = _dir_fd, 999998
    if not full_tier:
        # Degraded tier: create no user namespace here (see the
        # comment above _BOOTSTRAP_SOURCE). The `unshare` prefix
        # carries -U and creates it in-process.
        try:
            os.execvp(argv[0], argv)
        except OSError as exc:
            print("relaypatch-sandbox-setup-failed: exec %s: %s"
                  % (argv[0], exc), file=sys.stderr)
            return 127
    try:
        downgrade_uid = int(os.environ.get("RELAYPATCH_DOWNGRADE_UID", ""))
    except ValueError:
        print("relaypatch-sandbox-setup-failed: bad downgrade uid",
              file=sys.stderr)
        return 125
    # R9 (P1-R8-02): the dedicated sandbox identity the inner
    # downgrade uid/gid map to (selected by _select_sandbox_outer_ids
    # on the host side). Both are required: a missing outer id is a
    # setup failure, never a reason to fall back to another uid.
    try:
        outer_uid = int(os.environ.get("RELAYPATCH_DOWNGRADE_OUTER_UID", ""))
        outer_gid = int(os.environ.get("RELAYPATCH_DOWNGRADE_OUTER_GID", ""))
    except ValueError:
        print("relaypatch-sandbox-setup-failed: bad outer uid/gid",
              file=sys.stderr)
        return 125
    ready_r, ready_w = os.pipe()
    go_r, go_w = os.pipe()
    # R11 (P1-R8-02): publish this bootstrap's pid for the child
    # forked below (see its PDEATHSIG check): the child compares
    # getppid() against this known pid, which closes the race where
    # the parent dies before the child's first getppid() read.
    os.environ["RELAYPATCH_BOOTSTRAP_PID"] = str(os.getpid())
    pid = os.fork()
    if pid == 0:
        os.close(ready_r)
        os.close(go_w)
        # R11: this child must not hold the parent-death pipe's
        # write end: only the bootstrap may hold it, or the
        # launcher would never see EOF when the bootstrap dies.
        if _pd_w is not None:
            try:
                os.close(_pd_w)
            except OSError:
                pass
        # R11 (P1-R8-02, GPT R10 §一.2A): bind this child to its
        # parent (the bootstrap) with PR_SET_PDEATHSIG, so the
        # sandbox tree dies when the caller dies: the bootstrap
        # itself carries the same binding from _restricted_preexec,
        # and the launcher carries it too (see _LAUNCHER_SOURCE), so
        # the death propagates caller -> bootstrap -> this child
        # (unshare) -> launcher (PID 1, whose death the kernel turns
        # into SIGKILL for everything in the PID namespace). The
        # signal is SIGKILL (see _SANDBOX_PDEATHSIG): it cannot be
        # caught, blocked or ignored, and it is delivered to a PID
        # namespace init where SIGTERM would be ignored. The parent
        # pid is checked against the pid the bootstrap published in
        # $RELAYPATCH_BOOTSTRAP_PID before forking (inherited across
        # the fork): a before/after getppid() comparison alone is
        # NOT enough, because if the parent died before the first
        # read the child was already reparented and both reads
        # return the new parent, so the check passes vacuously and
        # the child would run bound to PID 1 — which never dies.
        # Comparing against the known parent pid closes that window
        # too. The setting is read back to confirm it took. A
        # failure refuses the run (exit 125 with the setup-failed
        # marker), never runs unbound. Disabled when
        # $RELAYPATCH_PDEATHSIG is "0" (the host-side mutation
        # seam); any other value is the signal number, default 9.
        _pdeathsig = os.environ.get("RELAYPATCH_PDEATHSIG", "9")
        if _pdeathsig not in ("", "0"):
            try:
                _sig = int(_pdeathsig)
                _libc = ctypes.CDLL(None, use_errno=True)
                if _libc.prctl(1, _sig, 0, 0, 0) != 0:
                    _err = ctypes.get_errno()
                    raise OSError(_err, "prctl PR_SET_PDEATHSIG: %s"
                                  % os.strerror(_err))
                # PR_GET_PDEATHSIG writes through a pointer (unlike
                # PR_GET_NO_NEW_PRIVS, which returns its value): a
                # NULL arg2 fails EFAULT, so pass a buffer.
                _readback = ctypes.c_int(0)
                if _libc.prctl(2, ctypes.byref(_readback),
                               0, 0, 0) != 0:
                    _err = ctypes.get_errno()
                    raise OSError(_err, "prctl PR_GET_PDEATHSIG: %s"
                                  % os.strerror(_err))
                if _readback.value != _sig:
                    raise OSError("prctl PR_GET_PDEATHSIG did not "
                                  "read back %d" % _sig)
            except (OSError, ValueError) as exc:
                print("relaypatch-sandbox-setup-failed: pdeathsig: %s"
                      % exc, file=sys.stderr)
                os._exit(125)
            # The parent pid is checked against the pid the
            # bootstrap published in $RELAYPATCH_BOOTSTRAP_PID
            # before forking (inherited across the fork). A
            # before/after getppid() comparison alone is NOT
            # enough: if the parent died before the first read,
            # the child was already reparented and both reads
            # return the new parent, so the check passes
            # vacuously and the child would run bound to PID 1.
            # Comparing against the known parent pid closes that
            # window too. R12 (P1-R8-02, GPT R11 §三 R12-02):
            # a missing or unparsable pid refuses the run —
            # there is no getppid() fallback any more.
            _expected_parent = os.environ.get("RELAYPATCH_BOOTSTRAP_PID")
            if _expected_parent is not None:
                try:
                    _expected_parent = int(_expected_parent)
                except ValueError:
                    _expected_parent = None
            if _expected_parent is None:
                print("relaypatch-sandbox-setup-failed: no known "
                      "parent pid (bootstrap pid unavailable); "
                      "refusing to run", file=sys.stderr)
                os._exit(125)
            if os.getppid() != _expected_parent:
                print("relaypatch-sandbox-setup-failed: parent died "
                      "before PDEATHSIG was set", file=sys.stderr)
                os._exit(125)
        # R9 (P1-R8-02): clear supplementary groups BEFORE creating
        # the user namespace. This is the only point at which the
        # clear can happen: the parent writes setgroups "deny" before
        # the maps, and after that no process in the namespace can
        # call setgroups() again; a clear attempted after unshare
        # also fails EPERM on this host. When the child inherits no
        # groups there is nothing to clear. If groups remain after
        # both attempts, refuse (exit 125) without exec'ing anything.
        try:
            _inherited = os.getgroups()
        except OSError:
            _inherited = []
        _cleared = not _inherited
        if not _cleared:
            try:
                os.setgroups([])
                _cleared = True
            except OSError:
                pass
        try:
            os.unshare(_CLONE_NEWUSER)
        except OSError as exc:
            print("relaypatch-sandbox-setup-failed: unshare user: %s"
                  % exc, file=sys.stderr)
            os._exit(125)
        if not _cleared:
            try:
                os.setgroups([])
                _cleared = True
            except OSError:
                pass
        if not _cleared:
            print("relaypatch-sandbox-setup-failed: cannot clear "
                  "supplementary groups", file=sys.stderr)
            os._exit(125)
        # R12 (P1-R8-02, GPT R11 §三 R12-04): deterministic
        # kill-point seam, tests only. When
        # RELAYPATCH_BOOTSTRAP_UNSHARE_PAUSE_FILE is set, the child
        # writes "PAUSED <pid>" to it and waits for the file to be
        # removed (120 s bound), so a test can SIGKILL the caller
        # at exactly this point -- during unshare creation, after
        # the child forked and unshared but before the exec of
        # unshare -- and check what survives. The child is already
        # PDEATHSIG-bound (see _restricted_preexec), so a caller
        # death still kills it while it pauses.
        _pause_file = os.environ.get(
            "RELAYPATCH_BOOTSTRAP_UNSHARE_PAUSE_FILE", "")
        if _pause_file:
            with open(_pause_file, "w") as f:
                f.write("PAUSED %d" % os.getpid())
            _pause_deadline = time.monotonic() + 120.0
            while os.path.exists(_pause_file):
                if time.monotonic() > _pause_deadline:
                    break
                time.sleep(0.05)
        try:
            os.write(ready_w, b"R")
            data = os.read(go_r, 1)
        except OSError as exc:
            print("relaypatch-sandbox-setup-failed: handshake: %s"
                  % exc, file=sys.stderr)
            os._exit(125)
        finally:
            os.close(ready_w)
            os.close(go_r)
        if data != b"G":
            print("relaypatch-sandbox-setup-failed: map not written",
                  file=sys.stderr)
            os._exit(125)
        # R11: no parent pid is published here — the launcher is
        # PID 1 of a new PID namespace, so getppid() there returns
        # 0 and a pid comparison cannot work. The parent-death pipe
        # (created above, inherited through this exec) is the
        # launcher's parent-liveness check instead.
        try:
            os.execvp(argv[0], argv)
        except OSError as exc:
            print("relaypatch-sandbox-setup-failed: exec %s: %s"
                  % (argv[0], exc), file=sys.stderr)
            os._exit(127)
    os.close(ready_w)
    os.close(go_r)
    try:
        ready, _, _ = select.select([ready_r], [], [], 30)
        if not ready or os.read(ready_r, 1) != b"R":
            raise OSError("user-namespace child did not signal ready")
        uid, gid = os.getuid(), os.getgid()
        # R9 (P1-R8-02): re-validate the outer ids immediately
        # before the map is written. The host side selected them
        # earlier; an account created since then must still refuse
        # the run. The map write itself proves mappability (an
        # unmappable outer id fails with EPERM below).
        if (outer_uid in (0, 65534, 65535)
                or outer_gid in (0, 65534, 65535)
                or outer_uid == uid or outer_gid == gid
                or _id_in_file("/etc/passwd", outer_uid)
                or _id_in_file("/etc/group", outer_gid)):
            raise OSError("outer id conflicts with a real account")
        _write_one("/proc/%d/setgroups" % pid, "deny")
        _write_one("/proc/%d/uid_map" % pid,
                   "0 %d 1\\n%d %d 1\\n" % (uid, downgrade_uid, outer_uid))
        _write_one("/proc/%d/gid_map" % pid,
                   "0 %d 1\\n%d %d 1\\n" % (gid, downgrade_uid, outer_gid))
        os.write(go_w, b"G")
    except OSError as exc:
        print("relaypatch-sandbox-setup-failed: map: %s" % exc,
              file=sys.stderr)
        try:
            os.close(go_w)
        except OSError:
            pass
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass
        try:
            os.waitpid(pid, 0)
        except OSError:
            pass
        return 125
    finally:
        try:
            os.close(ready_r)
        except OSError:
            pass
        try:
            os.close(go_w)
        except OSError:
            pass
    _, status = os.waitpid(pid, 0)
    if os.WIFEXITED(status):
        return os.WEXITSTATUS(status)
    if os.WIFSIGNALED(status):
        return 128 + os.WTERMSIG(status)
    return 125


if __name__ == "__main__":
    sys.exit(_main())
'''


# Launcher run inside the namespaces, before the trusted command. A
# Python script (run as `python3 -S launcher.py`, so it never imports
# the sitecustomize blocker): it calls mount(2) through ctypes, so it
# needs no `mount`/`sh` binary for the covers — the launcher forks only
# once, for the command, and never for a mount helper (R5: a shell
# launcher that forks for `mount` cannot even start when the process
# cap is already reached — `sh` reports "Cannot fork" at NPROC=16
# while the host already has that many root processes; R8: the launcher
# itself runs without an NPROC limit, which is applied to the command
# only, after the downgrade below).
# With cover paths given as leading arguments (up to "--") it makes
# the mount tree private, covers them (empty tmpfs over directories,
# /dev/null bound over files), then supervises the command. Without
# covers (degraded tier) it just records the network-namespace id and
# supervises. Any setup failure prints a marker and exits 125;
# _run_restricted turns that into a refusal. The namespace id is
# written to $RELAYPATCH_NETNS_FILE (when set) so the host can sweep
# the namespace for stragglers. $RELAYPATCH_BLOCKER_DIR (when set) is
# prepended to PYTHONPATH for the command, so a Python command still
# gets the sitecustomize blocker — the launcher itself must not load
# it, hence -S.
# R7 (P1-R6-01): the launcher is the PID namespace's PID 1
# (`unshare -p -f` puts it there). It forks the command once and
# waits, reaping every child (orphaned descendants reparent to PID 1
# here). When the command exits, the launcher writes its exact wait
# status to $RELAYPATCH_CMD_STATUS_FILE (when set) and exits with the
# command's code (128+signal for a signal death); its exit as PID 1
# makes the kernel SIGKILL every remaining process in the PID
# namespace, including nested-netns + setsid escapees. The command is
# deliberately not PID 1 itself: a namespace init ignores signals
# from inside its own namespace, so a command run as PID 1 would not
# die by SIGXCPU/SIGKILL as expected.
# R8 (P1-R7-01): the launcher downgrades the command before exec:
# when $RELAYPATCH_DOWNGRADE_UID is set, the forked child does
# setgid/setuid to that (non-root) uid and then applies RLIMIT_NPROC
# from $RELAYPATCH_RLIMIT_NPROC, so the process-count limit is enforced
# for a uid the kernel actually limits. A downgrade or limit failure
# exits 125 with the setup-failed marker: the run is refused, never
# run as the namespace root. Without the env vars (degraded tier) the
# launcher runs the command as-is; that tier is refused by
# _run_restricted before anything executes.
# R9 (P1-R8-02): the forked child also re-checks that its
# supplementary groups are empty (read from /proc/self/status) after
# the downgrade and before exec, when $RELAYPATCH_DOWNGRADE_UID is
# set. The bootstrap cleared the groups before the user namespace was
# created; this check is the second enforcement point, so a future
# regression that re-introduces groups refuses the run (exit 125)
# instead of running the command with inherited group access. The
# primary gid after the downgrade is still the downgrade gid (the
# setgid above); only the supplementary list must be empty.
# R9 (P1-R8-01): the forked child also sets PR_SET_NO_NEW_PRIVS
# (prctl 38, via the _libc already used for mount) after the
# downgrade and before exec, when $RELAYPATCH_NO_NEW_PRIVS is set
# (see _LAUNCHER_SOURCE). Setting point: the command child, not the
# launcher (PID 1) and not the host-side preexec — only the untrusted
# command tree needs the lock, the downgrade (setuid) must already
# have happened so the lock cannot interfere with it, and the exec
# that follows must already be locked. The bit is inherited across
# fork+exec and cannot be unset (prctl 38 with 0 fails EINVAL once
# set, verified live), so it covers every spawn path the Python
# wrapper cannot guard: the raw posix_spawn recovered from its
# __closure__, _posixsubprocess.fork_exec, and plain execve all go
# through the kernel's execve, which with no_new_privs ignores
# setuid/setgid bits and file capabilities. A prctl failure (or a
# read-back that is not 1) exits 125 with the setup-failed marker:
# the run is refused, never run unlocked.
_LAUNCHER_SOURCE = '''"""RelayPatch R5 sandbox launcher (inside the namespaces)."""
import ctypes
import os
import signal
import sys
import threading
import time

_MS_NOSUID = 2
_MS_NODEV = 4
_MS_NOEXEC = 8
_MS_BIND = 4096
_MS_REC = 16384
_MS_PRIVATE = 262144
_libc = ctypes.CDLL(None, use_errno=True)


def _mount(source, target, fstype, flags, data=b""):
    src = source.encode() if source is not None else None
    tgt = target.encode()
    fs = fstype.encode() if fstype is not None else None
    if _libc.mount(src, tgt, fs, flags, data) != 0:
        err = ctypes.get_errno()
        raise OSError(err, "mount %s: %s" % (target, os.strerror(err)))


def _fail(msg):
    print("relaypatch-sandbox-setup-failed: %s" % msg, file=sys.stderr)
    sys.exit(125)


def _main():
    args = sys.argv[1:]
    # R12 (P1-R8-02, GPT R11 §三 R12-04): deterministic kill-point
    # seam, tests only. When RELAYPATCH_LAUNCHER_PAUSE_FILE is set,
    # the launcher writes "PAUSED <pid>" to it and waits for the
    # file to be removed (120 s bound) before setting PDEATHSIG, so
    # a test can SIGKILL the caller at exactly this point -- after
    # the launcher started but before it set PDEATHSIG -- and check
    # what survives. A caller death while paused does NOT kill the
    # launcher (PDEATHSIG is not set yet): that is the point of the
    # test -- the parent-death pipe (checked immediately after the
    # pause, before anything else runs) is what must refuse it.
    _pause_file = os.environ.get("RELAYPATCH_LAUNCHER_PAUSE_FILE", "")
    if _pause_file:
        with open(_pause_file, "w") as f:
            f.write("PAUSED %d" % os.getpid())
        _pause_deadline = time.monotonic() + 120.0
        while os.path.exists(_pause_file):
            if time.monotonic() > _pause_deadline:
                break
            time.sleep(0.05)
    # R11 (P1-R8-02, GPT R10 §一.2A): bind the launcher (PID 1 of
    # the run's PID namespace) to its parent (the unshare process)
    # with PR_SET_PDEATHSIG, so the caller's death kills the whole
    # tree: caller -> bootstrap -> unshare -> launcher, and the
    # launcher's death as PID 1 makes the kernel SIGKILL everything
    # left in the PID namespace, including the command and any
    # nested-netns escapee. The signal is SIGKILL: it cannot be
    # caught, blocked or ignored, and a PID namespace init with the
    # default disposition ignores every fatal signal except SIGKILL
    # and SIGSTOP — SIGTERM would not kill it. The parent pid
    # cannot be checked with getppid() here: this launcher is PID
    # 1 of a new PID namespace, its parent is outside the
    # namespace, and getppid() returns 0 — a before/after
    # comparison is vacuous. The parent-death pipe (see the
    # bootstrap) is the check instead: only the bootstrap holds
    # its write end, so a read returning EOF means the bootstrap
    # (hence the caller) died before the prctl above. A failure
    # refuses the run (_fail, exit 125), never runs unbound.
    # Disabled when $RELAYPATCH_PDEATHSIG is "0"; any other value
    # is the signal number, default 9. The
    # command child forked below does NOT inherit the setting (fork
    # clears it) and does not need it: it dies with the PID
    # namespace when this launcher dies.
    _pdeathsig = os.environ.get("RELAYPATCH_PDEATHSIG", "9")
    if _pdeathsig not in ("", "0"):
        try:
            _sig = int(_pdeathsig)
            if _libc.prctl(1, _sig, 0, 0, 0) != 0:
                _err = ctypes.get_errno()
                raise OSError(_err, "prctl PR_SET_PDEATHSIG: %s"
                              % os.strerror(_err))
            # PR_GET_PDEATHSIG writes through a pointer (unlike
            # PR_GET_NO_NEW_PRIVS, which returns its value): a NULL
            # arg2 fails EFAULT, so pass a buffer.
            _readback = ctypes.c_int(0)
            if _libc.prctl(2, ctypes.byref(_readback), 0, 0, 0) != 0:
                _err = ctypes.get_errno()
                raise OSError(_err, "prctl PR_GET_PDEATHSIG: %s"
                              % os.strerror(_err))
            if _readback.value != _sig:
                raise OSError("prctl PR_GET_PDEATHSIG did not read "
                              "back %d" % _sig)
        except (OSError, ValueError) as exc:
            _fail("pdeathsig: %s" % exc)
        # Parent-liveness check via the parent-death pipe (see the
        # bootstrap): this launcher inherited its read end, and
        # only the bootstrap holds the write end. The read is
        # non-blocking: no data and no EOF means the parent is
        # alive; EOF means the bootstrap died before the prctl
        # above, so PDEATHSIG is bound to a dead parent and the run
        # must be refused. Our own copy of the write end (degraded
        # tier: the bootstrap exec'd unshare directly, so this
        # launcher inherited both ends) is closed first, or EOF
        # never arrives.
        # R12 (P1-R8-02, GPT R11 §三 R12-01): the check is
        # fail-closed in every branch. A missing or unparsable
        # pipe, a read that returns data (the pipe never carries
        # data), or any read error other than BlockingIOError
        # refuses the run. There is no getppid() fallback any
        # more: this launcher is PID 1 of a new PID namespace, so
        # getppid() is always 0 and a comparison proves nothing
        # about parent liveness.
        # R12 (P1-R8-02, GPT R11 §三 R12-03): the one-shot check
        # above is not the whole guarantee. The read end is kept
        # open and a daemon monitor thread does one blocking read
        # on it for the life of the run: any return (EOF when the
        # bootstrap dies, or data, which the pipe never carries)
        # or any OSError exits the launcher with 137, and the
        # launcher's exit as PID 1 makes the kernel SIGKILL
        # everything left in the PID namespace. The monitor is
        # what turns the point-in-time check into a continuous
        # one: a caller that dies after the check but before the
        # command finishes still takes the tree down with it,
        # independently of the caller's own communicate() timeout.
        _pipe_r = None
        try:
            _pipe_r = int(os.environ["RELAYPATCH_PARENT_PIPE_R"])
            _pipe_w = int(os.environ["RELAYPATCH_PARENT_PIPE_W"])
        except (KeyError, TypeError, ValueError):
            _fail("parent-death pipe missing: no pipe fds in "
                  "environment")
        try:
            try:
                os.close(_pipe_w)
            except OSError:
                pass
            os.set_blocking(_pipe_r, False)
            _first = os.read(_pipe_r, 1)
        except BlockingIOError:
            pass
        except OSError as exc:
            _fail("parent-death pipe read failed: %s" % exc)
        else:
            if _first == b"":
                _fail("parent died before PDEATHSIG was set")
            _fail("parent-death pipe delivered data: %r" % _first)
        _pipe_ready = threading.Event()

        def _parent_pipe_monitor():
            _pipe_ready.set()
            try:
                os.set_blocking(_pipe_r, True)
                os.read(_pipe_r, 1)
            except OSError:
                pass
            os._exit(137)

        _monitor = threading.Thread(target=_parent_pipe_monitor,
                                    daemon=True)
        _monitor.start()
        if not _pipe_ready.wait(5.0):
            _fail("parent-death pipe monitor did not start")
    covers = []
    i = 0
    while i < len(args) and args[i] != "--":
        covers.append(args[i])
        i += 1
    if i < len(args) and args[i] == "--":
        i += 1
    cmd = args[i:]
    if not cmd:
        _fail("no command")
    if covers:
        try:
            _mount(None, "/", None, _MS_REC | _MS_PRIVATE)
        except OSError as exc:
            _fail("make-rprivate: %s" % exc)
        # R10 (P1-R8-02): cross-run isolation for /tmp and /dev/shm.
        # Each run gets a fresh empty tmpfs on /tmp (and on /dev/shm,
        # resolved through any symlink), so files a previous run left
        # there are not even visible to this run — the per-run
        # identity (lease + scan) is what stops the same uid from
        # being re-selected, this is what stops the file from being
        # seen even if an identity were ever reused.
        # R11 (P1-R8-02): the same idea for /dev/mqueue — the
        # launcher remounts a fresh mqueue filesystem there (see
        # below, after the bind-backs), so the run's /dev/mqueue
        # view shows its own IPC namespace instead of the host's.
        # The tmpfs is size-capped (256M: a run must not be able to fill host
        # memory through /tmp — the host /tmp it replaces is 512M)
        # and mode 1777, so it behaves like a normal /tmp: the
        # command can create scratch files, including test binaries
        # (no NOEXEC — a test that builds and runs a binary in /tmp
        # must keep working; setuid is still neutralised by NOSUID
        # here plus PR_SET_NO_NEW_PRIVS on the command). Only the
        # run's own directories are bound back, from file
        # descriptors opened BEFORE the tmpfs mount (a path under
        # /tmp no longer resolves once the tmpfs is on top, so the
        # bind source is /proc/self/fd/N): the worktree and the run
        # directory (which holds sitecustomize.py, the status and
        # netns files) plus $RELAYPATCH_TMP_BIND_BACKS extras. A
        # bind-back must be a directory strictly under /tmp (or
        # $TMPDIR); anything else, a missing directory, or a failed
        # mount refuses the run. Disabled when
        # $RELAYPATCH_TMP_ISOLATION is "0" (the host-side mutation
        # seam: with isolation off the run sees the host /tmp, and
        # the regression test must then fail on the leak).
        if os.environ.get("RELAYPATCH_TMP_ISOLATION", "1") != "0":
            tmp_roots = ["/tmp"]
            tmpdir_env = os.environ.get("TMPDIR", "")
            if tmpdir_env and os.path.isabs(tmpdir_env):
                tmp_roots.append(tmpdir_env)
            bind_backs = []
            for _entry in os.environ.get(
                    "RELAYPATCH_TMP_BIND_BACKS", "").split(os.pathsep):
                _entry = os.path.normpath(_entry) if _entry else ""
                if not _entry:
                    continue
                if not any(_entry.startswith(_root.rstrip("/") + "/")
                           for _root in tmp_roots):
                    _fail("bind-back outside tmp: %s" % _entry)
                if _entry not in bind_backs:
                    bind_backs.append(_entry)
            _fds = {}
            try:
                for _path in bind_backs:
                    _fds[_path] = os.open(
                        _path, os.O_RDONLY | os.O_DIRECTORY)
            except OSError as exc:
                _fail("open bind-back: %s" % exc)
            try:
                _mount("tmpfs", "/tmp", "tmpfs",
                       _MS_NOSUID | _MS_NODEV, b"size=256M,mode=1777")
                os.chmod("/tmp", 0o1777)
            except OSError as exc:
                _fail("mount /tmp: %s" % exc)
            _shm = os.path.realpath("/dev/shm")
            if os.path.isdir(_shm):
                try:
                    _mount("tmpfs", _shm, "tmpfs",
                           _MS_NOSUID | _MS_NODEV, b"size=256M,mode=1777")
                    os.chmod(_shm, 0o1777)
                except OSError as exc:
                    _fail("mount /dev/shm: %s" % exc)
            for _path, _fd in _fds.items():
                try:
                    os.makedirs(_path, exist_ok=True)
                    _mount("/proc/self/fd/%d" % _fd, _path, None,
                           _MS_BIND | _MS_REC)
                except OSError as exc:
                    _fail("bind-back %s: %s" % (_path, exc))
                finally:
                    os.close(_fd)
        # R11 (P1-R8-02): /dev/mqueue must show THIS run's IPC
        # namespace, not the host's. The inherited mount is bound
        # to the host IPC namespace's mqueue superblock: without
        # this remount a run lists host queues, can open a
        # same-uid host queue by path (read gives attributes only,
        # never message content — verified live — but unlink of a
        # same-uid host queue SUCCEEDS), even though mq_open
        # itself is namespaced by "-i". Remounting a fresh mqueue
        # fs here makes the view match the run's own IPC namespace
        # (same mount the host has: nosuid, nodev, noexec).
        # Skipped when /dev/mqueue does not exist (nothing to leak)
        # or when $RELAYPATCH_MQUEUE_REMOUNT is "0" (the host-side
        # mutation seam: the regression test must then fail on the
        # host queue listing). A failed remount refuses the run.
        if os.environ.get("RELAYPATCH_MQUEUE_REMOUNT", "1") != "0" \
                and os.path.isdir("/dev/mqueue"):
            try:
                _mount("mqueue", "/dev/mqueue", "mqueue",
                       _MS_NOSUID | _MS_NODEV | _MS_NOEXEC)
            except OSError as exc:
                _fail("mount /dev/mqueue: %s" % exc)
        for target in covers:
            if not os.path.exists(target):
                continue
            try:
                if os.path.isdir(target):
                    _mount("tmpfs", target, "tmpfs",
                           _MS_NOSUID | _MS_NODEV | _MS_NOEXEC)
                else:
                    _mount("/dev/null", target, None, _MS_BIND)
            except OSError as exc:
                _fail("mount %s: %s" % (target, exc))
    netns_file = os.environ.get("RELAYPATCH_NETNS_FILE", "")
    if netns_file:
        try:
            with open(netns_file, "w") as handle:
                handle.write(os.readlink("/proc/self/ns/net"))
        except OSError:
            pass
    # R12 (P1-R8-02, GPT R11 §三 R12-03): the launcher's PID
    # namespace id, written the same way. The host binds the lease
    # to this id (see _run_restricted / bind_sandbox_tree): the
    # namespace covers the launcher, the command and every
    # descendant, so a lease can prove the whole tree is alive or
    # dead by scanning /proc for processes in it, instead of
    # trusting one bootstrap pid. A write failure is swallowed
    # like the netns write above — the host then treats the lease
    # as unbound and judges it live (fail-closed), never stale.
    pidns_file = os.environ.get("RELAYPATCH_PIDNS_FILE", "")
    if pidns_file:
        try:
            with open(pidns_file, "w") as handle:
                handle.write(os.readlink("/proc/self/ns/pid"))
        except OSError:
            pass
    blocker = os.environ.get("RELAYPATCH_BLOCKER_DIR", "")
    if blocker:
        parts = [p for p in os.environ.get("PYTHONPATH", "").split(os.pathsep) if p]
        if blocker not in parts:
            parts.insert(0, blocker)
        os.environ["PYTHONPATH"] = os.pathsep.join(parts)
    # R7: PID-1 supervisor (see the launcher comment above). Fork the
    # command and wait for it, reaping every child; orphaned
    # descendants reparent to us (PID 1). Our exit then makes the
    # kernel SIGKILL everything left in this PID namespace.
    status_file = os.environ.get("RELAYPATCH_CMD_STATUS_FILE", "")
    try:
        cmd_pid = os.fork()
    except OSError as exc:
        _fail("fork command: %s" % exc)
    if cmd_pid == 0:
        # R8 (P1-R7-01): run the untrusted command as a non-root uid,
        # so RLIMIT_NPROC is actually enforced for it. The kernel does
        # not enforce NPROC for real uid 0 (or for a process with
        # CAP_SYS_ADMIN/CAP_SYS_RESOURCE), so a root-mapped run has no
        # process-count limit at all; the downgrade is what makes the
        # limit real. A downgrade failure refuses the run (exit 125
        # with the setup-failed marker), never runs the command as
        # root. The NPROC limit itself is applied here, after the
        # downgrade and before exec (clamped to the hard limit, like
        # _restricted_preexec does for the other limits): it must not
        # be set on the host side, where it counts host-wide for the
        # invoking uid and a small limit already refuses the sandbox's
        # own first fork. The other limits (CPU, address space, open
        # files) stay in _restricted_preexec; only NPROC is uid-bound.
        # R9 (P1-R8-01): after the downgrade and before exec, also set
        # PR_SET_NO_NEW_PRIVS (prctl 38) when $RELAYPATCH_NO_NEW_PRIVS
        # is set, and read it back (prctl 39) to confirm it took. The
        # bit is inherited across fork+exec and irreversible, so no
        # descendant can regain privileges by exec'ing a setuid-root
        # binary or a file-capability binary through any spawn path
        # (raw posix_spawn from the wrapper's closure, fork_exec,
        # execve). A failure refuses the run (exit 125), never runs
        # the command unlocked.
        downgrade_uid = os.environ.get("RELAYPATCH_DOWNGRADE_UID", "")
        if downgrade_uid:
            try:
                _uid = int(downgrade_uid)
                os.setgid(_uid)
                os.setuid(_uid)
            except (OSError, ValueError) as exc:
                print("relaypatch-sandbox-setup-failed: downgrade: %s"
                      % exc, file=sys.stderr)
                os._exit(125)
        # R9 (P1-R8-02): the bootstrap cleared supplementary groups
        # before the user namespace was created; re-check the
        # invariant here, after the downgrade and before exec. A
        # non-empty Groups line — or a missing one — refuses the run
        # (exit 125) instead of running the command with inherited
        # group access. Only checked for a downgraded command: the
        # degraded tier never clears groups, and it is refused before
        # execution anyway.
        if downgrade_uid:
            try:
                _groups = None
                with open("/proc/self/status") as _handle:
                    for _line in _handle:
                        if _line.startswith("Groups:"):
                            _groups = _line.split(":", 1)[1].split()
                            break
                if _groups is None:
                    raise OSError("no Groups line in /proc/self/status")
                if _groups:
                    raise OSError("supplementary groups not cleared: %s"
                                  % ",".join(_groups))
            except OSError as exc:
                print("relaypatch-sandbox-setup-failed: groups: %s"
                      % exc, file=sys.stderr)
                os._exit(125)
        _PR_SET_NO_NEW_PRIVS = 38
        _PR_GET_NO_NEW_PRIVS = 39
        no_new_privs = os.environ.get("RELAYPATCH_NO_NEW_PRIVS", "")
        if no_new_privs not in ("", "0"):
            try:
                if _libc.prctl(_PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) != 0:
                    _err = ctypes.get_errno()
                    raise OSError(_err, "prctl PR_SET_NO_NEW_PRIVS: %s"
                                  % os.strerror(_err))
                if _libc.prctl(_PR_GET_NO_NEW_PRIVS, 0, 0, 0, 0) != 1:
                    raise OSError("prctl PR_GET_NO_NEW_PRIVS did not "
                                  "read back 1")
            except OSError as exc:
                print("relaypatch-sandbox-setup-failed: no-new-privs: %s"
                      % exc, file=sys.stderr)
                os._exit(125)
        nproc = os.environ.get("RELAYPATCH_RLIMIT_NPROC", "")
        if nproc:
            try:
                import resource as _resource
                _value = int(nproc)
                _soft, _hard = _resource.getrlimit(_resource.RLIMIT_NPROC)
                if _hard != _resource.RLIM_INFINITY and _value > _hard:
                    _value = _hard
                _resource.setrlimit(_resource.RLIMIT_NPROC, (_value, _value))
            except (OSError, ValueError) as exc:
                print("relaypatch-sandbox-setup-failed: nproc: %s"
                      % exc, file=sys.stderr)
                os._exit(125)
        try:
            os.execvpe(cmd[0], cmd, os.environ)
        except OSError as exc:
            print("relaypatch-sandbox-launcher: cannot exec %s: %s"
                  % (cmd[0], exc), file=sys.stderr)
            os._exit(127)
    # R12 (P1-R8-02, GPT R11 §三 R12-03): the command timeout is
    # enforced here, in the sandbox, not only by the caller's
    # communicate(timeout=...). The caller's timeout dies with the
    # caller, so it cannot bound an orphan; this one can. The
    # deadline is the host's timeout plus 10 s of grace, so while
    # the caller is alive its own timeout wins first (the run's
    # timed_out semantics do not change) and this only fires when
    # the caller is gone. Absent, unparsable or non-positive means
    # no deadline (the probe path sets none). Past the deadline the
    # launcher SIGKILLs the command once and keeps reaping until
    # it is reaped; the wait is a WNOHANG poll so the deadline is
    # actually checked.
    _cmd_timeout = os.environ.get("RELAYPATCH_CMD_TIMEOUT_SECONDS", "")
    _deadline = None
    try:
        _timeout = float(_cmd_timeout) if _cmd_timeout else 0.0
    except ValueError:
        _timeout = 0.0
    if _timeout > 0:
        _deadline = time.monotonic() + _timeout + 10.0
    _killed = False
    cmd_status = None
    while cmd_status is None:
        try:
            pid, status = os.waitpid(-1, os.WNOHANG)
        except InterruptedError:
            continue
        except ChildProcessError:
            break
        if pid == 0:
            if _deadline is not None \
                    and time.monotonic() > _deadline and not _killed:
                try:
                    os.kill(cmd_pid, signal.SIGKILL)
                except OSError:
                    pass
                _killed = True
            time.sleep(0.05)
            continue
        if pid == cmd_pid:
            cmd_status = status
    if cmd_status is None:
        _fail("command vanished before wait")
    if status_file:
        try:
            with open(status_file, "w") as handle:
                if os.WIFEXITED(cmd_status):
                    handle.write("exit:%d" % os.WEXITSTATUS(cmd_status))
                elif os.WIFSIGNALED(cmd_status):
                    handle.write("signal:%d" % os.WTERMSIG(cmd_status))
                else:
                    handle.write("unknown")
        except OSError:
            pass
    if os.WIFEXITED(cmd_status):
        sys.exit(os.WEXITSTATUS(cmd_status))
    if os.WIFSIGNALED(cmd_status):
        sys.exit(128 + os.WTERMSIG(cmd_status))
    sys.exit(125)


if __name__ == "__main__":
    try:
        _main()
    except Exception as exc:  # setup failure: refuse, never run unisolated
        _fail("launcher error: %s" % exc)
'''


def _sandbox_python() -> str:
    """A Python interpreter for the launcher/probe, outside the covers.

    The launcher and the probe run before the command, so their
    interpreter must not be hidden by the mount cover. Prefer the
    system python3; fall back to this process's interpreter.
    """
    covers = _file_cover_targets()
    for cand in (shutil.which("python3"), "/usr/bin/python3",
                 sys.executable):
        if cand and not any(_under(cand, target) for target in covers):
            return cand
    return sys.executable


def _restricted_preexec(expected_parent: int | None = None) -> None:
    """Run in the forked child, before exec of the bootstrap.

    New session (so the run starts as one process group, killable as a
    unit — a descendant may still leave the group with setsid; the run's
    PID namespace is the guarantee that nothing outlives the run),
    plus three resource limits, inherited across exec/fork. CPU,
    address space and open files are set here; the process-count limit
    is NOT set here (R8, P1-R7-01): set on the host side it counts
    host-wide for the invoking uid and is not enforced at all for real
    uid 0, so the launcher applies it inside, after downgrading the
    command to a non-root uid (see _LAUNCHER_SOURCE). Each limit is
    clamped to the host's hard limit when that is lower (lowering never
    needs privilege; raising would). A limit set to None is not applied
    (test seam for the mutation check).
    """
    # R11 (P1-R8-02, GPT R10 §一.2A): bind this child (the
    # bootstrap) to its parent (the caller) with PR_SET_PDEATHSIG
    # (SIGKILL: uncatchable, unblockable, and delivered to a PID
    # namespace init where SIGTERM would be ignored), so the
    # caller's death kills the sandbox tree instead of orphaning
    # it. The parent pid is checked against expected_parent, the
    # caller's pid passed by _popen_sandbox through a per-call
    # closure (see _popen_sandbox): the Popen env is only applied
    # at exec, after preexec returns, so it cannot carry the value,
    # and the value must NOT travel in the process-global environ
    # (R12, GPT R11 §三 R12-02): under concurrent calls one call's
    # restore could delete it before another call's preexec read
    # it. A before/after getppid() comparison alone is NOT enough:
    # if the parent died before the first read, the child was
    # already reparented and both reads return the new parent, so
    # the check passes vacuously and the child would run bound to
    # PID 1 — which never dies. Comparing against the known parent
    # pid closes that window too (a reparented child reads a
    # different pid and exits). When no parent pid is known the run
    # is refused, never run on a getppid() fallback. A prctl
    # failure, or a dead parent, exits 127 with the setup-failed
    # marker on stderr: _run_restricted turns the marker into a
    # refusal, never runs unbound. Disabled when _SANDBOX_PDEATHSIG
    # is None (mutation seam).
    if _SANDBOX_PDEATHSIG is not None:
        try:
            _sig = int(_SANDBOX_PDEATHSIG)
        except (TypeError, ValueError):
            _sig = 0
        if _sig:
            try:
                if _LIBC.prctl(_PR_SET_PDEATHSIG, _sig, 0, 0, 0) != 0:
                    _err = ctypes.get_errno()
                    raise OSError(_err, "prctl PR_SET_PDEATHSIG: %s"
                                  % os.strerror(_err))
                # PR_GET_PDEATHSIG writes through a pointer (unlike
                # PR_GET_NO_NEW_PRIVS, which returns its value): a
                # NULL arg2 fails EFAULT, so pass a buffer.
                _readback = ctypes.c_int(0)
                if _LIBC.prctl(_PR_GET_PDEATHSIG,
                               ctypes.byref(_readback), 0, 0, 0) != 0:
                    _err = ctypes.get_errno()
                    raise OSError(_err, "prctl PR_GET_PDEATHSIG: %s"
                                  % os.strerror(_err))
                if _readback.value != _sig:
                    raise OSError("prctl PR_GET_PDEATHSIG did not "
                                  "read back %d" % _sig)
            except OSError as exc:
                os.write(2, ("relaypatch-sandbox-setup-failed: "
                             "pdeathsig: %s\n" % exc).encode("utf-8"))
                os._exit(127)
            # The parent pid is checked against expected_parent
            # (the per-call closure value). A before/after
            # getppid() comparison alone is NOT enough: if the
            # parent died before the first read, the child was
            # already reparented and both reads return the new
            # parent, so the check passes vacuously and the child
            # would run bound to PID 1 — which never dies.
            # Comparing against the known parent pid closes that
            # window too. No known parent pid means refuse.
            if expected_parent is None:
                os.write(2, b"relaypatch-sandbox-setup-failed: no "
                         b"known parent pid (caller pid unavailable); "
                         b"refusing to run\n")
                os._exit(127)
            if os.getppid() != expected_parent:
                os.write(2, b"relaypatch-sandbox-setup-failed: parent "
                         b"died before PDEATHSIG was set\n")
                os._exit(127)
    os.setsid()
    for rlimit, value in (
            (resource.RLIMIT_CPU, _RLIMIT_CPU_SECONDS),
            (resource.RLIMIT_AS, _RLIMIT_AS_BYTES),
            (resource.RLIMIT_NOFILE, _RLIMIT_NOFILE)):
        if value is None:
            continue
        _soft, hard = resource.getrlimit(rlimit)
        if hard != resource.RLIM_INFINITY and value > hard:
            value = hard
        resource.setrlimit(rlimit, (value, value))


def _sandbox_argv(prefix: list[str], bootstrap: str, launcher: str,
                  covers: list[str], argv: list[str],
                  full_tier: bool) -> list[str]:
    """Full argv for one sandboxed run: bootstrap, then unshare prefix.

    The bootstrap (see _BOOTSTRAP_SOURCE) creates the user namespace
    with the two-line map for the full tier, or execs the prefix
    directly for the degraded tier (whose prefix carries -U). The
    launcher is the PID namespace's PID 1 and supervises `argv`.
    """
    python = _sandbox_python()
    return [python, "-S", bootstrap,
            "--full" if full_tier else "--degraded", "--",
            *prefix, "--", python, "-S", launcher,
            *covers, "--", *argv]


def _popen_sandbox(run_argv: list[str], env: dict[str, str],
                   cwd: str | None = None,
                   timeout_seconds: int = 30) -> subprocess.Popen:
    """Start one sandboxed run and return the Popen object.

    The argv must start with the bootstrap (see _sandbox_argv): the
    bootstrap does the user-namespace map handshake with its own child,
    so this function never blocks on it — a blocking wait here would
    deadlock against Popen's own error pipe, which only closes once
    the child's preexec has returned and exec has happened. A bootstrap
    failure (bad map, bad args) makes the child exit non-zero with the
    setup-failed marker on stderr; the caller turns that into a
    refusal, exactly as for any other sandbox setup failure.
    """
    # R12 (P1-R8-02, GPT R11 §三 R12-02): the caller's pid reaches
    # the child's preexec through a per-call closure, never through
    # the process-global environ. The Popen env is applied only at
    # exec, after preexec returns, so it cannot carry the value —
    # but the old code published it in os.environ and restored it
    # in finally, and under concurrent calls one call's restore
    # could delete it before another call's preexec read it, so
    # that child fell back to the vacuous getppid() comparison.
    # The closure value is bound per call (os.getpid() at call
    # time), so concurrent calls cannot interfere. When the
    # _SANDBOX_CALLER_PID_FAULT seam is "absent" (tests only) no
    # pid is passed and the child's preexec refuses the run.
    if _SANDBOX_CALLER_PID_FAULT == "absent":
        _expected_parent = None
    else:
        _expected_parent = os.getpid()
    return subprocess.Popen(
        run_argv, cwd=cwd, env=env, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, text=True,
        preexec_fn=lambda: _restricted_preexec(_expected_parent))


def _probe_sandbox_prefix() -> list[str] | None:
    """Return the first unshare prefix that really sandboxes, else None.

    The full tier counts only if a process run under it, with the
    launcher covering a scratch directory plus the real cover targets,
    can neither see a secret file inside the cover nor lose the ability
    to write a marker outside it — and the interpreter itself still
    runs, which proves the covers do not hide it. The full tier also
    counts only if the probe process runs as the downgrade uid (its
    output must carry "UID <downgrade uid>"): a run whose command
    cannot be downgraded has no process-count limit and must not
    count as a full tier. Namespace creation alone is not enough. If
    the full tier fails because the mapping is refused (uid_map), the
    degraded tier (``-U -n``, network only) is tried. Any other failure
    of the full tier refuses the run outright instead of silently
    degrading: on a host where the mapping works, the mount cover is
    part of the contract. Probed once per process; the result (prefix,
    file mode, covers) is cached. The degraded tier is detected here so
    the failure is diagnosable, but _run_restricted refuses to execute
    in it (filesystem.mode == "none"): detection is not permission to
    run.
    """
    global _SANDBOX_FILE_MODE, _SANDBOX_COVERS
    if shutil.which("unshare") is None:
        _SANDBOX_FILE_MODE, _SANDBOX_COVERS = "none", []
        return None
    covers = _file_cover_targets()
    for candidate in _SANDBOX_PREFIX_CANDIDATES:
        full_tier = "-m" in candidate
        probe_dir = tempfile.mkdtemp(prefix="relaypatch-sandbox-probe-")
        lease = None
        try:
            cover = Path(probe_dir, "cover")
            cover.mkdir()
            secret = Path(cover, "secret")
            secret.write_text("probe-secret", encoding="utf-8")
            # The marker is pre-created world-writable: the probe
            # command runs as the downgrade uid (full tier) or as the
            # unmapped overflow uid (degraded tier), and neither can
            # create a file in this root-owned directory — but either
            # can write to the pre-created file itself.
            marker = Path(probe_dir, "marker")
            marker.write_text("", encoding="utf-8")
            os.chmod(marker, 0o666)
            os.chmod(probe_dir, 0o755)
            launcher = Path(probe_dir, "launcher.py")
            launcher.write_text(_LAUNCHER_SOURCE, encoding="utf-8")
            os.chmod(launcher, 0o644)
            bootstrap = Path(probe_dir, "bootstrap.py")
            bootstrap.write_text(_BOOTSTRAP_SOURCE, encoding="utf-8")
            os.chmod(bootstrap, 0o644)
            netns_file = Path(probe_dir, "netns")
            probe_env = dict(os.environ)
            probe_env["RELAYPATCH_NETNS_FILE"] = str(netns_file)
            probe_env["RELAYPATCH_BLOCKER_DIR"] = ""
            # R12 (P1-R8-02): the probe measures the production
            # sandbox, so it must not inherit test-only seams from
            # the ambient environ. A pause file would stall the
            # probe's bootstrap/launcher past its 30 s communicate
            # timeout and poison the cached prefix as None; a pipe
            # fault would make the probe's own bootstrap refuse.
            # The real run (see _run_restricted) still receives
            # them through its own env copy.
            for _seam_env in ("RELAYPATCH_PARENT_PIPE_FAULT",
                              "RELAYPATCH_BOOTSTRAP_UNSHARE_PAUSE_FILE",
                              "RELAYPATCH_LAUNCHER_PAUSE_FILE"):
                probe_env.pop(_seam_env, None)
            if full_tier:
                # R9 (P1-R8-02): the probe runs the production
                # bootstrap, so it needs the same safe outer identity
                # as a real run. R10: it leases that identity (see
                # _acquire_sandbox_outer_ids) and releases it in the
                # finally below, so the probe never burns an identity
                # a real run then cannot use. A lease failure raises
                # RelayError and fails this probe outright (the
                # except below returns None for the full tier — no
                # degraded fallback for a missing identity).
                outer_uid, outer_gid, _, _, lease = \
                    _acquire_sandbox_outer_ids()
                probe_env["RELAYPATCH_DOWNGRADE_OUTER_UID"] = str(outer_uid)
                probe_env["RELAYPATCH_DOWNGRADE_OUTER_GID"] = str(outer_gid)
                # R10: the per-run /tmp tmpfs would hide the probe
                # directory itself (marker, launcher, bootstrap), so
                # it is bound back; the probe cover directory inside
                # it is still mounted over by the covers below.
                probe_env["RELAYPATCH_TMP_BIND_BACKS"] = str(probe_dir)
                probe_env["RELAYPATCH_TMP_ISOLATION"] = (
                    "1" if _SANDBOX_TMP_ISOLATION else "0")
                probe_env["RELAYPATCH_MQUEUE_REMOUNT"] = (
                    "1" if _SANDBOX_MQUEUE_REMOUNT else "0")
                # R11 (P1-R8-02): the parent-death signal, same seam
                # as the production path (see _run_restricted).
                probe_env["RELAYPATCH_PDEATHSIG"] = (
                    "0" if _SANDBOX_PDEATHSIG is None
                    else str(int(_SANDBOX_PDEATHSIG)))
                if _DOWNGRADE_UID is not None:
                    probe_env["RELAYPATCH_DOWNGRADE_UID"] = str(_DOWNGRADE_UID)
                if _RLIMIT_NPROC is not None:
                    probe_env["RELAYPATCH_RLIMIT_NPROC"] = str(_RLIMIT_NPROC)
                if _NO_NEW_PRIVS is not None:
                    probe_env["RELAYPATCH_NO_NEW_PRIVS"] = (
                        "1" if _NO_NEW_PRIVS else "0")
            run_covers = [str(cover), *covers] if full_tier else []
            proc = _popen_sandbox(
                _sandbox_argv(list(candidate), str(bootstrap),
                             str(launcher), run_covers,
                             [_sandbox_python(), "-c", _SANDBOX_PROBE_CODE,
                              str(secret) if full_tier else "", str(marker)],
                             full_tier),
                probe_env)
            try:
                stdout, stderr = proc.communicate(timeout=30)
            except subprocess.TimeoutExpired:
                proc.kill()
                stdout, stderr = proc.communicate(timeout=10)
            downgraded = (not full_tier or _DOWNGRADE_UID is None
                          or ("UID %s" % _DOWNGRADE_UID) in stdout)
            # R9 (P1-R8-02): the full tier also counts only if the
            # probe process carries no supplementary groups (the
            # bootstrap clears them before the user namespace is
            # created; a non-empty Groups line means the clear did
            # not happen and the tier must not count).
            groups_clear = (not full_tier or "GROUPS []" in stdout)
            if proc.returncode == 0 and marker.is_file() \
                    and marker.read_text(encoding="utf-8") == "sandbox-ok" \
                    and downgraded and groups_clear \
                    and (not full_tier or "SECRET_HIDDEN" in stdout):
                if full_tier:
                    _SANDBOX_FILE_MODE = "mount_cover"
                    _SANDBOX_COVERS = list(covers)
                else:
                    _SANDBOX_FILE_MODE = "none"
                    _SANDBOX_COVERS = []
                return list(candidate)
            if full_tier and ("uid_map" in stderr
                              or "unshare user" in stderr
                              or "setup-failed: map:" in stderr):
                # Only a refused mapping falls back to the degraded
                # tier; any other full-tier failure (a mount, the
                # downgrade, the limit) refuses outright instead of
                # silently degrading.
                continue
            _SANDBOX_FILE_MODE, _SANDBOX_COVERS = "none", []
            return None
        except (OSError, subprocess.SubprocessError, RelayError):
            if full_tier:
                _SANDBOX_FILE_MODE, _SANDBOX_COVERS = "none", []
                return None
            continue
        finally:
            if lease is not None:
                lease.release()
            shutil.rmtree(probe_dir, ignore_errors=True)
    _SANDBOX_FILE_MODE, _SANDBOX_COVERS = "none", []
    return None


def _get_sandbox_prefix() -> list[str] | None:
    global _SANDBOX_PREFIX, _SANDBOX_CALLER_PID_FAULT, \
        _SANDBOX_PARENT_PIPE_FAULT
    if _SANDBOX_PREFIX is _UNSET:
        # R12 (P1-R8-02): the probe measures the production
        # sandbox, so it runs without the test-only fault seams.
        # _popen_sandbox applies _SANDBOX_CALLER_PID_FAULT to every
        # bootstrap it starts, including the probe's — with the
        # seam set the probe's own bootstrap refuses, the probe
        # fails, and the failure is cached as _SANDBOX_PREFIX None,
        # so every later run in this process fails with "sandbox
        # could not be built" instead of the fault the test asked
        # for. Clear both seams for the probe and restore them
        # immediately after.
        saved_caller_pid_fault = _SANDBOX_CALLER_PID_FAULT
        saved_parent_pipe_fault = _SANDBOX_PARENT_PIPE_FAULT
        try:
            _SANDBOX_CALLER_PID_FAULT = None
            _SANDBOX_PARENT_PIPE_FAULT = None
            _SANDBOX_PREFIX = _probe_sandbox_prefix()
        finally:
            _SANDBOX_CALLER_PID_FAULT = saved_caller_pid_fault
            _SANDBOX_PARENT_PIPE_FAULT = saved_parent_pipe_fault
    return _SANDBOX_PREFIX


def _get_sandbox_file_mode() -> str:
    if _SANDBOX_FILE_MODE is _UNSET:
        if _get_sandbox_prefix() is None:
            return "none"
    return _SANDBOX_FILE_MODE


def _get_sandbox_covers() -> list[str]:
    if _SANDBOX_COVERS is _UNSET:
        if _get_sandbox_prefix() is None:
            return []
    return _SANDBOX_COVERS


_HOST_NETNS_ID: Any = _UNSET


def _host_netns_id() -> str | None:
    """This (host) process's own network-namespace id, cached."""
    global _HOST_NETNS_ID
    if _HOST_NETNS_ID is _UNSET:
        try:
            _HOST_NETNS_ID = os.readlink("/proc/self/ns/net")
        except OSError:
            _HOST_NETNS_ID = None
    return _HOST_NETNS_ID


_HOST_PIDNS_ID: Any = _UNSET


def _host_pidns_id() -> str | None:
    """This (host) process's own PID-namespace id, cached.

    R12 (P1-R8-02, GPT R11 §三 R12-03): the twin of
    _host_netns_id, for _wait_for_pidns_file — a launcher that
    reported the host PID namespace would make the lease's tree
    check match host processes, so it is refused.
    """
    global _HOST_PIDNS_ID
    if _HOST_PIDNS_ID is _UNSET:
        try:
            _HOST_PIDNS_ID = os.readlink("/proc/self/ns/pid")
        except OSError:
            _HOST_PIDNS_ID = None
    return _HOST_PIDNS_ID


def _read_netns_id(netns_file: str, pid: int | None) -> str | None:
    """Network-namespace id of the run, for the straggler sweep.

    Read from the file the launcher writes first: the launcher runs
    inside the new namespaces and records the id before exec'ing the
    command, so the file is authoritative and has no race with the
    child's exec. (Reading /proc/<pid>/ns/net right after Popen is
    racy: the child may not have exec'd `unshare` yet, and the read
    then returns the host's namespace — which must never be swept.)
    The /proc fallback is only used once the command has been running
    or finished, when the child has certainly exec'd. Since R8 the
    Popen child is the bootstrap, which never enters the run's network
    namespace itself (its forked child does), so the fallback now only
    ever sees the host namespace and is refused; the file is the only
    live source. An id equal to this process's own namespace is never
    trusted: it is refused.
    Returns the "net:[...]" string, or None.
    """
    for _ in range(10):
        try:
            text = Path(netns_file).read_text(encoding="utf-8").strip()
            if text.startswith("net:["):
                return text if text != _host_netns_id() else None
        except OSError:
            pass
        time.sleep(0.05)
    if pid is not None:
        try:
            text = os.readlink("/proc/%d/ns/net" % pid)
            if text != _host_netns_id():
                return text
        except OSError:
            pass
    return None


def _wait_for_pidns_file(pidns_file: str,
                         proc: subprocess.Popen,
                         timeout: float = 30) -> str | None:
    """PID-namespace id of the run, from the launcher's pidns file.

    R12 (P1-R8-02, GPT R11 §三 R12-03): the launcher writes the
    id as soon as it starts, before forking the command, so the
    file is authoritative and has no race with the child's exec
    (the same reasoning as _read_netns_id). Returns the
    "pid:[...]" string, or None when the process exited before
    writing it. Raises RelayError when the process is still alive
    and no file appears within the timeout: a tree that cannot be
    identified cannot be protected, so the run is refused rather
    than run with an unbound lease. An id equal to this process's
    own PID namespace is never trusted: it is refused the same
    way. The file is written by the launcher (PID 1 of the run's
    PID namespace); a value that does not start with "pid:[" is
    not a namespace id.
    """
    deadline = time.monotonic() + timeout
    while True:
        try:
            text = Path(pidns_file).read_text(encoding="utf-8").strip()
            if text.startswith("pid:["):
                if text == _host_pidns_id():
                    raise RelayError(
                        "isolation_violation: launcher reported "
                        "the host PID namespace; refusing to run")
                return text
        except OSError:
            pass
        if proc.poll() is not None:
            return None
        if time.monotonic() >= deadline:
            raise RelayError(
                "isolation_violation: launcher did not report its "
                "PID namespace within %s s; refusing to run "
                "without a verifiable sandbox tree" % timeout)
        time.sleep(0.05)


def _processes_in_netns(netns_id: str | None) -> list[int]:
    """Pids currently in the given network namespace (best effort).

    Never returns processes in this process's own (host) namespace,
    and never pid 1 or this process itself: a wrong id must fail safe
    instead of sweeping the host.
    """
    if not netns_id or netns_id == _host_netns_id():
        return []
    try:
        entries = os.listdir("/proc")
    except OSError:
        return []
    found: list[int] = []
    for entry in entries:
        if not entry.isdigit():
            continue
        pid = int(entry)
        if pid in (1, os.getpid()):
            continue
        try:
            if os.readlink("/proc/%s/ns/net" % entry) == netns_id:
                found.append(pid)
        except OSError:
            continue
    return found


def _sweep_netns(netns_id: str | None) -> int:
    """SIGKILL every process left in the run's network namespace.

    Returns how many were killed. A process that escaped its process
    group with setsid, or a daemon detached from a completed run, is
    still in the namespace and is caught here. Passes repeat until the
    namespace is empty (bounded, so a rapidly forking straggler cannot
    loop forever).
    """
    killed = 0
    for _ in range(5):
        pids = _processes_in_netns(netns_id)
        if not pids:
            return killed
        for pid in pids:
            try:
                os.kill(pid, signal.SIGKILL)
                killed += 1
            except OSError:
                continue
        time.sleep(0.1)
    return killed


def _terminate_process_tree(proc: subprocess.Popen,
                            netns_id: str | None) -> int:
    """Kill the run's process group, then sweep the run's own network namespace.

    The killpg SIGKILL hits the bootstrap, the unshare process, the
    launcher (PID 1) and the command's process group; the launcher's
    death as PID 1 makes the kernel SIGKILL every remaining process in
    the PID namespace, including setsid/nested-netns escapees. Returns
    the number of stragglers the namespace sweep killed (the group kill
    itself is not counted). Used on timeout.
    """
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except OSError:
        pass
    try:
        proc.kill()
    except OSError:
        pass
    return _sweep_netns(netns_id)


def _read_cmd_status(status_file: str) -> int | None:
    """Exact exit code of the command, from the launcher's status file.

    The launcher (PID 1) writes "exit:N" or "signal:S" when the
    command it supervises exits. A signal death is reported as -S,
    so a CPU-limit kill still shows up as a negative exit code even
    though the launcher itself exits 128+S. Returns None when the
    file is missing or unparsable (launcher killed before the command
    exited, e.g. on timeout): the caller then falls back to the
    bootstrap process's return code (which propagates the launcher's).
    """
    try:
        text = Path(status_file).read_text(encoding="utf-8").strip()
    except OSError:
        return None
    kind, _, value = text.partition(":")
    if kind not in ("exit", "signal") or not value.lstrip("-").isdigit():
        return None
    number = int(value)
    return -number if kind == "signal" else number


def _decode_output(value: Any) -> str:
    """Partial output from a timed-out communicate: bytes or str."""
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", "replace")
    return value


_NETWORK_NOTES = {
    "blocked_for_python":
        "kernel network isolation (user+net namespace via unshare: no "
        "interfaces, loopback down) plus Python-level socket blocking "
        "(defense in depth)",
    "blocked_by_sandbox":
        "kernel network isolation (user+net namespace via unshare: no "
        "interfaces, loopback down); no Python-level blocking applies "
        "to non-Python commands",
}


def _read_subordinate_start(path: str, username: str) -> int | None:
    """First subordinate-id start for username in a subuid/subgid file.

    Lines are "name:start:count". A missing or unparsable file means
    no configured range (None), not an error: the caller falls back
    to the reserved range. Only the first matching line is used; the
    count is not needed — a single id is enough for the sandbox
    identity, and the first id of the range is the conventional one.
    """
    try:
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                parts = line.strip().split(":")
                if len(parts) == 3 and parts[0] == username:
                    try:
                        return int(parts[1])
                    except ValueError:
                        return None
    except OSError:
        return None
    return None


def _mappable_ranges(map_path: str) -> list[tuple[int, int]] | None:
    """Inner id ranges this process may map, from /proc/self/uid_map
    (or gid_map): a list of (first, count). None when the map cannot
    be read at all — mappability is then unprovable and selection
    must fail closed rather than guess.
    """
    ranges: list[tuple[int, int]] = []
    try:
        with open(map_path, encoding="utf-8") as handle:
            for line in handle:
                parts = line.split()
                if len(parts) == 3:
                    ranges.append((int(parts[0]), int(parts[2])))
    except (OSError, ValueError):
        return None
    return ranges


def _is_mappable(candidate: int,
                 ranges: list[tuple[int, int]] | None) -> bool:
    if ranges is None:
        return False
    return any(first <= candidate < first + count
               for first, count in ranges)


def _live_ids_in_proc(kind: str) -> set[int] | None:
    """Ids currently held by a live process, fail-closed.

    R14 (GPT R13 §一.1/§四 R14-03, R14-05): this scan feeds the
    allocation checks (_uid_in_use / _gid_in_use / _id_usable),
    so it must have the strict contract -- None when /proc cannot
    be listed at all, and None when any single /proc/<pid>/status
    entry cannot be read (EACCES/EPERM/EIO/malformed). The R13
    best-effort contract (skip unreadable entries; an unlistable
    /proc yields an empty set) silently omitted a live holder from
    the allocation check and let _acquire_one_id hand its identity
    to a second run while the holder was still alive. The scan is
    therefore exactly _live_ids_in_proc_strict now -- one scan,
    one contract, so the two can never diverge again; the one
    tolerated exception is an entry that is provably gone (ENOENT
    and the path absent right now, see _scan_entry_is_gone).
    Callers: _uid_in_use and _gid_in_use only; both return None
    (unknown) when this returns None, and _id_usable treats
    unknown as unusable -- no caller reads None as an empty set.
    """
    return _live_ids_in_proc_strict(kind)


def _pid_alive_strict(pid: int) -> bool | None:
    """True when pid is a live process, False when provably dead.

    None when liveness cannot be determined. A zombie is reported
    dead (it holds no resources and its namespaces are gone); any
    unexpected error reading /proc/<pid>/stat is None, never
    False — an undeterminable pid must never be reported dead, or
    a stale judgement built on it would release a live tree's
    identity (R12, GPT R11 §三 R12-03).
    """
    try:
        with open("/proc/%d/stat" % pid, encoding="utf-8") as handle:
            stat = handle.read()
    except FileNotFoundError:
        return False
    except OSError:
        return None
    try:
        state = stat.rsplit(")", 1)[1].split()[0]
    except (IndexError, ValueError):
        return None
    if state == "Z":
        return False
    return True


def _live_ids_in_proc_strict(kind: str) -> set[int] | None:
    """Ids currently held by a live process, strictly.

    Since R14 this is the same scan as _live_ids_in_proc (which
    delegates here): None when /proc cannot be listed at all --
    the best-effort empty set cannot serve as a strict fail-closed
    guarantee (R12, GPT R11 §三 R12-03): an unreadable /proc must
    never be read as "nobody is alive".
    R13 (GPT R12 §一.4): the same holds per entry — an unreadable
    /proc/<pid>/status makes the whole scan UNKNOWN (None), never
    a set that silently omits the unreadable process. The one
    exception is an entry that is provably gone (ENOENT and the
    path absent right now, see _scan_entry_is_gone): a process
    that exited between the listing and the read owns nothing and
    cannot hold the identity. A malformed status file
    (ValueError) is likewise unknown, never skipped.
    """
    found: set[int] = set()
    try:
        entries = os.listdir("/proc")
    except OSError:
        return None
    for entry in entries:
        if not entry.isdigit():
            continue
        try:
            with open("/proc/%s/status" % entry,
                      encoding="utf-8") as handle:
                for line in handle:
                    if line.startswith(kind + ":"):
                        for field in line.split(":", 1)[1].split():
                            found.add(int(field))
                    elif kind == "Gid" and line.startswith("Groups:"):
                        for field in line.split(":", 1)[1].split():
                            found.add(int(field))
        except (OSError, ValueError) as exc:
            if isinstance(exc, OSError) and _scan_entry_is_gone(
                    "/proc/%s/status" % entry, exc):
                # R12 fix-up round 2 principle, applied per
                # entry: the process exited between the listing
                # and the read, so it holds nothing. Anything
                # else (EACCES, EPERM, EIO, a malformed file)
                # leaves the scan incomplete: return unknown.
                continue
            return None
    return found


def _nspid_depth(pid: int) -> int | None:
    """Number of pid-namespace levels /proc/<pid> shows, or None.

    The NSpid: line of /proc/<pid>/status lists the pid at each
    enclosing pid-namespace level, outermost first. A process in
    the host pidns shows one level; a process in a child pidns
    shows two (its host pid, then its inner pid). None when the
    status file cannot be read or has no NSpid line.
    """
    try:
        with open("/proc/%d/status" % pid, encoding="utf-8") as handle:
            for line in handle:
                if line.startswith("NSpid:"):
                    return len(line.split()[1:])
    except (OSError, ValueError, IndexError):
        return None
    return None


def _proc_ns_member(entry: str, ns_kind: str, ns_value: str,
                    caller_depth: int | None) -> bool | None:
    """True when /proc/<entry> is in the recorded namespace.

    False only when that is proven: the symlink reads and differs,
    the entry is provably gone, or the process's NSpid depth shows
    it lives no deeper than the caller (see _sandbox_tree_alive).
    None when membership cannot be determined: the symlink cannot
    be read and the process may be nested, or its NSpid line
    cannot be read. A None answer must be read as "live" by the
    caller, never as "not a member".
    """
    path = "/proc/%s/ns/%s" % (entry, ns_kind)
    try:
        return os.readlink(path) == ns_value
    except OSError as exc:
        if _scan_entry_is_gone(path, exc):
            return False
    # R13 (GPT R12 §一.3): the symlink cannot be read (EACCES,
    # EPERM, EIO, or ENOENT on an entry that still exists). For
    # the pid namespace the NSpid depth settles it on its own:
    # the recorded namespace is a child of the caller's, so a
    # member shows one more level than the caller, and a process
    # showing no more levels is provably not a member -- depth is
    # kernel truth, independent of readability. For the network
    # namespace the same depth test is combined with the
    # unreadability itself: our own processes' symlinks are
    # readable (our root holds CAP_SYS_PTRACE over our user
    # namespace, as the R12 tests show for uid-60000 members), so
    # an unreadable symlink on a host-pidns process marks a
    # foreign host process, and a foreign process holds no
    # CAP_SYS_ADMIN in our user namespace, so it could not have
    # entered a namespace owned by it (the product's tree enters
    # both namespaces together, in one unshare; no product path
    # ever places a process in one alone). Anything nested, or
    # anything whose NSpid cannot be read, is unknown.
    try:
        depth = _nspid_depth(int(entry))
    except ValueError:
        return None
    if caller_depth is not None and depth is not None \
            and depth <= caller_depth:
        return False
    return None


def _sandbox_tree_alive(data: dict[str, Any]) -> bool | None:
    """True when the lease's sandbox tree is provably alive.

    False only when a completed /proc scan found no process in the
    recorded namespaces and the recorded bootstrap pid is dead or
    absent. None when tree liveness is undeterminable — a None
    answer must be read as "live" by the caller, never as "dead"
    (R12, GPT R11 §三 R12-03). A recorded bootstrap pid alone can
    prove life, never death on its own when no namespaces were
    recorded: the unshare child, the launcher and the command are
    separate processes and may still be alive after the bootstrap
    exits, so a dead bootstrap pid with no namespaces recorded is
    None, not False.
    R13 (GPT R12 §一.3): a namespace scan is "completed" only
    when every entry is resolved. A symlink that cannot be read
    is resolved through _proc_ns_member: provably-gone entries
    and host-pidns processes (NSpid depth no deeper than the
    caller -- the recorded namespace is a child of the caller's,
    so they cannot be members) are skipped; anything else
    unreadable makes the scan unknown (None). This matters on
    this host, where the runtime's own processes (the harness
    shell, the agent host) live in the ancestor user namespace
    and their /proc/<pid>/ns/* symlinks routinely raise EACCES
    even for root -- treating every such entry as unknown would
    make a bound lease unreclaimable forever, while skipping
    only depth-proven non-members keeps both the R12 control
    (a dead tree with a bogus namespace is stale) and the R13
    fail-closed rule (an unreadable possibly-nested process
    blocks the verdict).
    """
    pidns = data.get("pidns")
    netns = data.get("netns")
    sandbox_pid = data.get("sandbox_pid")
    if pidns or netns:
        if pidns:
            try:
                if pidns == os.readlink("/proc/self/ns/pid"):
                    # Degenerate: the recorded namespace is the
                    # caller's own, so the caller itself is a live
                    # member. The product never records this
                    # (bind records the sandbox's child namespace),
                    # but without the guard the NSpid-depth rule
                    # below would misread host-pidns members as
                    # non-members.
                    return True
            except OSError:
                pass
        try:
            entries = os.listdir("/proc")
        except OSError:
            return None
        caller_depth = _nspid_depth(os.getpid())
        for entry in entries:
            if not entry.isdigit():
                continue
            for ns_kind, ns_value in (("pid", pidns), ("net", netns)):
                if not ns_value:
                    continue
                member = _proc_ns_member(entry, ns_kind, ns_value,
                                         caller_depth)
                if member:
                    return True
                if member is None:
                    return None
        if isinstance(sandbox_pid, int):
            alive = _pid_alive_strict(sandbox_pid)
            if alive:
                return True
            if alive is None:
                return None
        return False
    # R13 (GPT R12 §一.2): no namespaces recorded -- a dead (or
    # undeterminable) bootstrap pid proves nothing about the rest
    # of the tree. Only a live bootstrap proves life; anything
    # else is unknown, never False. (The docstring already said
    # this; the code returned _pid_alive_strict(sandbox_pid),
    # i.e. False for a dead bootstrap -- the R12 contradiction.)
    if isinstance(sandbox_pid, int) \
            and _pid_alive_strict(sandbox_pid):
        return True
    return None


def _lease_identity_from_path(path: str) -> tuple[str, int] | None:
    """(kind, id) of the identity a lease file names, else None.

    Lease files are named uid-<N>.lease / gid-<N>.lease; an
    unparsable name means the holder cannot be identified, so the
    caller must treat it as alive (fail-closed).
    """
    name = os.path.basename(path)
    if name.startswith("uid-") and name.endswith(".lease"):
        try:
            return ("Uid", int(name[4:-6]))
        except ValueError:
            return None
    if name.startswith("gid-") and name.endswith(".lease"):
        try:
            return ("Gid", int(name[4:-6]))
        except ValueError:
            return None
    return None


def _lease_identity_holder_dead(path: str) -> bool:
    """True only when no live process holds the lease's identity.

    The check is strict: an unparsable lease filename, or a /proc
    scan that cannot be completed, means False — the holder is
    treated as alive and the identity is not released.
    """
    parsed = _lease_identity_from_path(path)
    if parsed is None:
        return False
    kind, value = parsed
    live = _live_ids_in_proc_strict(kind)
    if live is None:
        return False
    return value not in live


def _uid_in_use(uid: int) -> bool | None:
    """True when uid belongs to a known account or a live process.

    Three independent checks, any hit counts: the name database
    (pwd, which covers NSS sources beyond /etc/passwd), the
    /etc/passwd file itself, and live processes in /proc.
    R14 (GPT R13 §四 R14-03): None when the live-process scan is
    unknown -- an unreadable /proc entry, or an unlistable /proc,
    means the uid may be held by a process this scan could not
    see, so "in use" cannot be answered. False only when the scan
    completed and the uid is in no live process. Callers:
    _id_usable only (plus tests), which treats None as unusable.
    """
    try:
        import pwd
        pwd.getpwuid(uid)
        return True
    except (ImportError, KeyError, OverflowError):
        pass
    try:
        with open("/etc/passwd", encoding="utf-8") as handle:
            for line in handle:
                parts = line.split(":")
                if len(parts) > 2 and parts[2].strip() == str(uid):
                    return True
    except OSError:
        pass
    live = _live_ids_in_proc("Uid")
    if live is None:
        return None
    return uid in live


def _gid_in_use(gid: int) -> bool | None:
    """True when gid belongs to a known group or a live process.

    Same three layers as _uid_in_use: grp (NSS), /etc/group, /proc
    (a process's real/effective/saved/fs gid or supplementary
    groups). R14 (GPT R13 §四 R14-03): None when the live-process
    scan is unknown, exactly as in _uid_in_use -- False only when
    the scan completed and the gid is in no live process. Callers:
    _id_usable only (plus tests), which treats None as unusable.
    """
    try:
        import grp
        grp.getgrgid(gid)
        return True
    except (ImportError, KeyError, OverflowError):
        pass
    try:
        with open("/etc/group", encoding="utf-8") as handle:
            for line in handle:
                parts = line.split(":")
                if len(parts) > 2 and parts[2].strip() == str(gid):
                    return True
    except OSError:
        pass
    live = _live_ids_in_proc("Gid")
    if live is None:
        return None
    return gid in live


def _candidate_ids(kind: str) -> list[tuple[int, str]]:
    """Candidate sandbox ids for one kind, in preference order.

    First the calling user's configured subordinate range
    (/etc/subuid or /etc/subgid), then every id in the reserved
    range. No usability check here — the caller applies those.
    """
    if kind == "uid":
        sub_path, reserved = _SUBUID_PATH, _RESERVED_UID_RANGE
    else:
        sub_path, reserved = _SUBGID_PATH, _RESERVED_GID_RANGE
    try:
        import pwd
        username = pwd.getpwuid(os.getuid()).pw_name
    except (ImportError, KeyError, OverflowError):
        username = ""
    candidates: list[tuple[int, str]] = []
    if username:
        start = _read_subordinate_start(sub_path, username)
        if start is not None:
            candidates.append((start, "subordinate:%d" % start))
    low, high = reserved
    candidates.extend((cand, "reserved:%d" % cand)
                      for cand in range(low, high + 1))
    return candidates


def _id_usable(kind: str, candidate: int, residual: set[int],
               ranges: list[tuple[int, int]] | None) -> bool:
    """The R9 usability checks for one candidate, plus the R10
    residual exclusion: never 0 / 65534 (nobody) / 65535 (overflow),
    never the invoking id, never an id the residual scan found
    owning a file or named in an ACL, never an id in use by an
    account or a live process, and mappable in this process's
    namespace. The lease check is separate (advisory in
    _select_one_id, authoritative under the lock in
    _acquire_one_id), because only the allocator may create one.
    """
    if candidate in (0, 65534, 65535):
        return False
    invoking = os.getuid() if kind == "uid" else os.getgid()
    if candidate == invoking:
        return False
    if candidate in residual:
        return False
    in_use = _uid_in_use if kind == "uid" else _gid_in_use
    in_use_result = in_use(candidate)
    if in_use_result is not False:
        # True: an account or a live process holds the candidate.
        # None (R14, GPT R13 §四 R14-03): the live-process scan is
        # unknown -- the candidate may be held by a process this
        # scan could not see, so it is not provably free and must
        # not be allocated.
        return False
    return _is_mappable(candidate, ranges)


def _parse_posix_acl(raw: bytes) -> tuple[set[int], set[int]]:
    """Uids and gids named in a POSIX ACL xattr value.

    Entries are 8 bytes, little-endian (tag u16, perm u16, id u32):
    ACL_USER is tag 2, ACL_GROUP is tag 8. Object, mask and other
    entries carry no id and are ignored. A trailing partial entry
    is ignored; an empty value names nobody. This is the same
    encoding getfacl reads (there is no getfacl binary on this host,
    so the scan reads the xattr directly through os.getxattr).
    """
    uids: set[int] = set()
    gids: set[int] = set()
    for off in range(0, len(raw) - 7, 8):
        tag, _perm, ident = struct.unpack_from("<HHI", raw, off)
        if tag == 2:
            uids.add(ident)
        elif tag == 8:
            gids.add(ident)
    return uids, gids


def _acl_ids_for(path: str) -> tuple[set[int], set[int]]:
    """Uids and gids named in path's POSIX ACLs (access + default).

    Uses _SANDBOX_ACL_READER when set (a test seam returning
    (access_bytes | None, default_bytes | None)); otherwise reads
    the system.posix_acl_access / system.posix_acl_default xattrs
    directly. R11 (P1-R8-02, GPT R10 §一.3): FAIL-CLOSED — any
    failure to read the ACLs (the injected reader raising,
    os.listxattr failing, os.getxattr failing on a listed
    attribute) raises RelayError (isolation_violation) and refuses
    the run. A path whose ACLs cannot be read must never be
    reported as naming nobody: "cannot check" is not "clean".
    R12 fixup2: the one exception is a path that is provably gone
    (ENOENT and no longer exists — a concurrent run cleaned it up
    between the scan's lstat and this read); it names nobody
    because there is nothing left to name (see _scan_entry_is_gone).
    A path with no ACL attributes at all (listxattr succeeds and
    neither attribute is listed) still names nobody — that is a
    successful read with an empty result, not a failure.
    """
    reader = _SANDBOX_ACL_READER
    if reader is not None:
        try:
            access_raw, default_raw = reader(path)
        except Exception as exc:
            raise RelayError(
                "isolation_violation: sandbox identity scan "
                "cannot read POSIX ACLs of %s: %s; refusing to run "
                "without proof the filesystem is clean"
                % (path, exc)) from exc
        uids: set[int] = set()
        gids: set[int] = set()
        for raw in (access_raw, default_raw):
            if raw:
                found_uid, found_gid = _parse_posix_acl(raw)
                uids |= found_uid
                gids |= found_gid
        return uids, gids
    try:
        names = os.listxattr(path, follow_symlinks=False)
    except OSError as exc:
        if _scan_entry_is_gone(path, exc):
            # R12 fixup2: the file vanished between the scan's lstat
            # and this read (a concurrent run cleaned it up). A
            # vanished file names nobody and cannot leak; report no
            # ACLs for it. Anything else still refuses (below).
            return set(), set()
        raise RelayError(
            "isolation_violation: sandbox identity scan cannot "
            "list xattrs of %s: %s; refusing to run without proof "
            "the filesystem is clean" % (path, exc)) from exc
    uids = set()
    gids = set()
    for attr in ("system.posix_acl_access", "system.posix_acl_default"):
        if attr not in names:
            continue
        try:
            raw = os.getxattr(path, attr, follow_symlinks=False)
        except OSError as exc:
            if _scan_entry_is_gone(path, exc):
                # R12 fixup2: vanished between listxattr and
                # getxattr — keep whatever was collected so far;
                # the file is gone and names nobody further.
                return uids, gids
            raise RelayError(
                "isolation_violation: sandbox identity scan cannot "
                "read xattr %s of %s: %s; refusing to run without "
                "proof the filesystem is clean"
                % (attr, path, exc)) from exc
        found_uid, found_gid = _parse_posix_acl(raw)
        uids |= found_uid
        gids |= found_gid
    return uids, gids


def _scan_entry_is_gone(path: str, exc: OSError) -> bool:
    """True only when a scan entry is provably gone, not uncheckable.

    R12 fixup2 (run-19 failure 3): under concurrent runs, an entry
    can vanish between the scan's listing and its stat/xattr read —
    the owning run cleaned it up. The R11 fail-closed contract
    ("cannot check" is not "clean") was written for entries that
    EXIST but cannot be read; it does not cover entries that no
    longer exist at all. The two cases are distinguished here, and
    only the second is tolerated:

    - the error is ENOENT (errno.ENOENT), AND
    - os.path.lexists(path) is False right now (a second lstat
      fails too — the path is absent, not merely unreadable).

    Both conditions must hold. An entry that exists but cannot be
    statted/read (any non-ENOENT error, or ENOENT while the path
    still exists — e.g. the injected OSError(2) on an existing file
    in the R11 fail-closed regression) still refuses. A vanished
    entry cannot be a residual: it owns no file, carries no ACL,
    and cannot be read by a later run — so tolerating it is not a
    fail-open. The lease and live-process gates are untouched: a
    concurrent run that is still alive holds its lease and its uid
    live in /proc, and those gates independently block its identity.

    The existence probe uses os.access(path, os.F_OK), deliberately
    NOT os.path.lexists: lexists is implemented via os.lstat — the
    same call that just failed — and the R11 fail-closed regression
    injects lstat failures by patching os.lstat, so a lexists probe
    would report a still-existing file as gone and wrongly tolerate
    it. access(2) is an independent existence check. It is only
    consulted when the error is already ENOENT, so a parent without
    execute permission (which fails with EACCES, not ENOENT) can
    never steer this probe.
    """
    if getattr(exc, "errno", None) != errno.ENOENT:
        return False
    try:
        return not os.access(path, os.F_OK)
    except OSError:
        return False


def _scan_residual_owners(
        uid_candidates: list[int],
        gid_candidates: list[int]) -> tuple[set[int], set[int]]:
    """One bounded walk over _SANDBOX_SCAN_ROOTS; return the
    candidate uids (gids) that own a file there, or are named in a
    POSIX ACL there. Ownership is by lstat (never follows a
    symlink), so a link owned by a candidate counts but its target
    does not. Deliberately conservative: ANY file owned by a
    candidate disqualifies it, not only a private (0600) one — a
    world-readable file a previous run could rewrite is a
    cross-run channel too, and the check costs the same walk.
    Bounded by _SANDBOX_SCAN_MAX_ENTRIES: exceeding it refuses
    the run (RelayError), because an unprovable filesystem must
    not yield an identity. R11 (P1-R8-02, GPT R10 §一.3): the scan
    is strictly fail-closed — any lstat failure, any unreadable
    directory (os.walk error), and any ACL/xattr read failure (see
    _acl_ids_for) raises RelayError (isolation_violation) and
    refuses the run, instead of silently skipping the entry and
    continuing as if it were clean. The ONE exception, added by
    the R12 fixup2 (run-19 failure 3), is an entry that is
    PROVABLY GONE: the error is ENOENT and the path no longer
    exists (see _scan_entry_is_gone). Under concurrent runs a
    worktree directory can be cleaned up by its owner between the
    scan's listing and its stat/xattr read; a vanished entry owns
    nothing, carries no ACL, and cannot leak to a later run, so
    skipping it is not a fail-open — while an entry that exists
    but cannot be checked still refuses, as do all non-ENOENT
    errors. The pre-existing exception stands: a scan root that
    does not exist at all is skipped — but a root that EXISTS and
    cannot be statted, listed or read refuses the run. With
    _SANDBOX_SCAN_ENABLED False the scan is skipped entirely
    (mutation seam — the regression tests prove it load-bearing).
    Measured cost on this host (a few dozen /tmp entries): under
    10 ms per selection; the walk is one pass for both kinds.
    """
    if not _SANDBOX_SCAN_ENABLED:
        return set(), set()
    want_uid = set(uid_candidates)
    want_gid = set(gid_candidates)
    if not want_uid and not want_gid:
        return set(), set()
    found_uid: set[int] = set()
    found_gid: set[int] = set()
    entries = 0

    def _check(path: str) -> None:
        nonlocal entries, found_uid, found_gid
        entries += 1
        if entries > _SANDBOX_SCAN_MAX_ENTRIES:
            raise RelayError(
                "isolation_violation: sandbox identity scan "
                "exceeded %d entries under %s; refusing to run "
                "without proof the filesystem is clean"
                % (_SANDBOX_SCAN_MAX_ENTRIES,
                   ", ".join(_SANDBOX_SCAN_ROOTS)))
        try:
            st = os.lstat(path)
        except OSError as exc:
            # R11: fail-closed — an entry that cannot be statted
            # must not be treated as clean. R12 fixup2: the one
            # exception is an entry that is provably gone (ENOENT
            # and no longer exists — a concurrent run cleaned it
            # up between listing and stat). A vanished entry cannot
            # be a residual; see _scan_entry_is_gone.
            if _scan_entry_is_gone(path, exc):
                return
            raise RelayError(
                "isolation_violation: sandbox identity scan "
                "cannot stat %s: %s; refusing to run without proof "
                "the filesystem is clean" % (path, exc)) from exc
        if st.st_uid in want_uid:
            found_uid.add(st.st_uid)
        if st.st_gid in want_gid:
            found_gid.add(st.st_gid)
        acl_uid, acl_gid = _acl_ids_for(path)
        found_uid |= acl_uid & want_uid
        found_gid |= acl_gid & want_gid

    def _on_walk_error(exc: OSError) -> None:
        # R11: fail-closed — os.walk calls this for a directory it
        # cannot list (unreadable directory). The default (no
        # onerror) silently skips it; refusing is the contract.
        # R12 fixup2: the one exception is a directory that is
        # provably gone (ENOENT and no longer exists — a concurrent
        # run cleaned it up mid-walk). Nothing under it can leak.
        filename = getattr(exc, "filename", None)
        if filename and _scan_entry_is_gone(filename, exc):
            return
        raise RelayError(
            "isolation_violation: sandbox identity scan cannot "
            "list directory %s: %s; refusing to run without proof "
            "the filesystem is clean"
            % (getattr(exc, "filename", "?"), exc)) from exc

    for root in _SANDBOX_SCAN_ROOTS:
        try:
            os.lstat(root)
        except FileNotFoundError:
            # A root that does not exist at all is skipped: absence
            # is not a failure, there is nothing to check there.
            continue
        except OSError as exc:
            # A root that exists but cannot be statted refuses.
            raise RelayError(
                "isolation_violation: sandbox identity scan "
                "cannot stat scan root %s: %s; refusing to run "
                "without proof the filesystem is clean"
                % (root, exc)) from exc
        if not os.path.isdir(root):
            # A root that exists but is not a directory is checked
            # as a single entry rather than skipped.
            _check(root)
            continue
        for dirpath, dirnames, filenames in os.walk(
                root, followlinks=False, onerror=_on_walk_error):
            _check(dirpath)
            for name in list(dirnames) + filenames:
                _check(os.path.join(dirpath, name))
    return found_uid, found_gid


def _lease_data_home() -> str:
    """The calling user's data home for the lease directory.

    $XDG_DATA_HOME when it is set and absolute (XDG spec: a relative
    value is ignored), else ~/.local/share. Raises RelayError when
    no home can be determined: a lease directory that cannot be
    placed refuses the run rather than falling back to the temp dir.
    """
    xdg = os.environ.get("XDG_DATA_HOME", "")
    if xdg and os.path.isabs(xdg):
        return xdg
    home = os.path.expanduser("~")
    if not home or home == "~":
        raise RelayError(
            "isolation_violation: cannot determine a home directory "
            "for the sandbox lease directory; refusing to run")
    return os.path.join(home, ".local", "share")


def _lease_dir_path() -> str:
    """The lease directory: the seam, else a per-calling-uid
    directory under the calling user's data home (so two users
    never share leases).

    R11 (P1-R8-02, GPT R10 §一.2B / direction 3): the default used
    to live under the temp dir, where an aggressive tmp cleaner
    (systemd-tmpfiles ages /tmp — /usr/lib/tmpfiles.d/tmp.conf has
    "D /tmp 1777 root root 30d" on this host) could delete it
    mid-run and let a concurrent run re-take the same identity.
    ~/.local/share is not a tmpfiles target (no rule under
    /usr/lib/tmpfiles.d/ touches it; home.conf only ensures /home
    exists), it is per-user, it persists across runs and across VM
    reboots — and after a reboot every process is dead, so every
    lease there is stale by the pid rule and reclaims correctly.
    The leaf keeps the uid suffix and the 0700 + ownership checks
    in _ensure_lease_dir, so a shared $HOME still separates uids.
    The old tempdir directory is deliberately NOT migrated or
    deleted: its leases expire harmlessly by TTL, and deleting it
    could race a still-running R10 process's release path.
    """
    if _SANDBOX_LEASE_DIR:
        return _SANDBOX_LEASE_DIR
    return os.path.join(_lease_data_home(), "relaypatch",
                        "sandbox-leases-%d" % os.getuid())


def _ensure_lease_dir() -> str:
    """Create the lease directory if needed and prove it is ours.

    Mode 0700, owned by the calling uid: another uid's lease
    directory (or a world-accessible one) must never decide an
    allocation. Raises RelayError when it cannot be established
    — a run without a trustworthy lease directory is refused.
    """
    path = _lease_dir_path()
    try:
        os.makedirs(path, mode=0o700, exist_ok=True)
    except OSError as exc:
        raise RelayError(
            "isolation_violation: cannot create sandbox lease "
            "directory %s: %s" % (path, exc)) from exc
    try:
        st = os.stat(path)
    except OSError as exc:
        raise RelayError(
            "isolation_violation: cannot stat sandbox lease "
            "directory %s: %s" % (path, exc)) from exc
    if st.st_uid != os.getuid():
        raise RelayError(
            "isolation_violation: sandbox lease directory %s is "
            "owned by uid %d, not the calling uid %d; refusing "
            "to run" % (path, st.st_uid, os.getuid()))
    if st.st_mode & 0o077:
        try:
            os.chmod(path, 0o700)
        except OSError as exc:
            raise RelayError(
                "isolation_violation: cannot secure sandbox "
                "lease directory %s: %s" % (path, exc)) from exc
    return path


def _lease_path(lease_dir: str, kind: str, ident: int) -> str:
    return os.path.join(lease_dir, "%s-%d.lease" % (kind, ident))


def _lease_dir_lock(lease_dir: str, shared: bool):
    """An flock on <lease_dir>/.lock: exclusive for allocation
    and release, shared for advisory reads. Serialises every
    lease mutation on this host, so a stale-lease reclaim can
    never unlink a live lease created in between (the TOCTOU a
    bare unlink+O_EXCL create would have). Bounded wait (10 s):
    a stuck holder refuses the run instead of hanging it.
    """
    lock_path = os.path.join(lease_dir, ".lock")
    try:
        fd = os.open(lock_path, os.O_CREAT | os.O_RDWR, 0o600)
    except OSError as exc:
        raise RelayError(
            "isolation_violation: cannot open sandbox lease lock "
            "%s: %s" % (lock_path, exc)) from exc
    op = fcntl.LOCK_SH if shared else fcntl.LOCK_EX
    deadline = time.monotonic() + 10
    while True:
        try:
            fcntl.flock(fd, op | fcntl.LOCK_NB)
            return fd
        except OSError:
            if time.monotonic() >= deadline:
                os.close(fd)
                raise RelayError(
                    "isolation_violation: timed out waiting for "
                    "the sandbox lease lock; refusing to run") from None
            time.sleep(0.05)


def _lease_dir_unlock(fd: int) -> None:
    try:
        fcntl.flock(fd, fcntl.LOCK_UN)
    except OSError:
        pass
    finally:
        os.close(fd)


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def _read_lease(path: str) -> dict[str, Any] | None:
    """The lease dict, or None when the file is missing or does
    not parse as {"run_id": str, "pid": int, "expires": number}
    plus the optional R11 fields "sandbox_pid": int (the sandbox
    tree root, bound once the sandbox starts) and "renewals": int,
    plus the optional R12 fields "pidns": str and "netns": str
    (the run's namespace ids, bound by bind_sandbox_tree).
    A present-but-wrong-typed optional field fails the parse: a
    lease that cannot be trusted is no lease at all."""
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    if not isinstance(data.get("run_id"), str) or not data["run_id"]:
        return None
    if not isinstance(data.get("pid"), int) \
            or isinstance(data.get("pid"), bool):
        return None
    if not isinstance(data.get("expires"), (int, float)):
        return None
    if "sandbox_pid" in data and (not isinstance(data["sandbox_pid"], int)
                                  or isinstance(data["sandbox_pid"], bool)):
        return None
    if "renewals" in data and (not isinstance(data["renewals"], int)
                               or isinstance(data["renewals"], bool)
                               or data["renewals"] < 0):
        return None
    if "pidns" in data and not isinstance(data["pidns"], str):
        return None
    if "netns" in data and not isinstance(data["netns"], str):
        return None
    return data


def _lease_is_stale(path: str, now: float) -> bool:
    """True when the lease at path is free for reclaim.

    R12 (P1-R8-02, GPT R11 §三 R12-03): staleness is a property
    of the lease's holder PROCESSES, judged against the verifiable
    whole sandbox tree, and fail-closed throughout — when
    tree-liveness evidence is unavailable the lease is judged
    LIVE, never released. The R11 rule that reclaimed a lease past
    expiry + grace whatever was alive is deleted: a live tree
    protects its identity forever, past expiry and past grace
    (the renewal thread still terminates a live run at the
    lifetime cap — see _lease_renewal_loop — but expiry alone no
    longer frees the identity while the tree runs).

    The rules, in order:

    - the tree is provably alive (any process in the recorded
      pidns/netns, or the recorded bootstrap pid alive) → LIVE,
      whatever the expiry;
    - the caller is alive and the tree is bound (namespaces
      recorded) and provably dead → LIVE: the caller is mid-run
      or in its finally, and releasing now would hand its
      identity to a second run while it still tears down;
    - the caller is alive, the tree was never bound, and the
      lease is past expiry + grace → STALE: this is the
      acquire-layer reclaim for a lease whose run never started
      a sandbox (a driver killed before its first Popen, or a
      renewal-disabled run whose lease simply aged out) — the
      caller holds no sandbox and nothing else can hold the
      identity. "Never bound" means TRULY never bound: no
      sandbox_pid, no pidns, no netns (R14, GPT R13 §一.3/§四
      R14-01). A lease that recorded a sandbox_pid is bound
      even with no namespace information, and it stays LIVE
      while its caller lives: with no namespaces the tree can
      never be proven dead (_sandbox_tree_alive returns None,
      never False, for such a lease), so the reclaim condition
      -- tree provably dead AND the strict scan confirming no
      live holder -- can never be met (R14-02); expiry+grace
      alone must not reclaim it. Reclaim of a bound lease
      waits for its caller to die, when the caller-dead rule
      below applies. Even then STALE additionally needs the
      strict scan to confirm no live process holds the identity
      (R14-06, see below);
    - the caller is dead and the tree is provably dead → STALE,
      but only when the strict uid/gid scan confirms no live
      process holds the lease's identity (R14, GPT R13 §四
      R14-06) -- a complete namespace scan proves no tree
      member, not that no foreign process holds the identity;
      an unknown scan keeps the lease LIVE;
    - the caller is dead and tree liveness is undeterminable
      (namespaces recorded but /proc unreadable, or no
      namespaces and the bootstrap pid dead) → LIVE, unless the
      recorded bootstrap pid is dead or absent AND now is past
      expiry AND no live process holds the lease's identity
      (the strict uid/gid scan) — the never-bound, fully-dead
      case, where nothing at all can still be running as the
      identity. R15 (GPT R14 §一/§三 R15-01): "the bootstrap
      pid is dead" means _pid_alive_strict() returned False; a
      None (its /proc/<pid>/stat unreadable) is undeterminable,
      never dead, and keeps the lease LIVE even past expiry
      with no live holder yet — the holder scan cannot see a
      bootstrap that has not dropped to the identity yet;
    - caller liveness itself undeterminable → LIVE.

    Missing counts as stale (nothing to reclaim). An unparsable
    file (a create interrupted mid-write) is stale only once it
    is older than a full TTL — it carries no expiry of its own,
    so its mtime is the only staleness evidence, and a fresh
    partial file must never be treated as free.
    """
    data = _read_lease(path)
    if data is not None:
        tree_alive = _sandbox_tree_alive(data)
        if tree_alive:
            return False
        caller_alive = _pid_alive_strict(data["pid"])
        if caller_alive is None:
            return False
        has_namespaces = bool(data.get("pidns") or data.get("netns"))
        has_sandbox_pid = isinstance(data.get("sandbox_pid"), int)
        # R13: False here can only come from a bound lease whose
        # namespace scan completed with no member and whose
        # bootstrap is dead -- _sandbox_tree_alive never returns
        # False for an unbound lease (no namespaces + dead
        # bootstrap is None, handled below), so this branch
        # cannot reclaim an R11-format lease on a dead bootstrap
        # alone, whatever the expiry.
        if tree_alive is False:
            if caller_alive:
                return False
            # R14 (GPT R13 §四 R14-06): a provably dead tree is not
            # enough on its own -- a live process OUTSIDE the
            # recorded namespaces could still hold this identity
            # (a leaked holder from another run), and the namespace
            # scan cannot see it. STALE only when the strict
            # uid/gid scan confirms no live process holds the
            # identity; an unknown scan keeps the lease LIVE.
            return _lease_identity_holder_dead(path)
        # Tree liveness undeterminable: a lease bound to
        # namespaces is LIVE -- the tree may still be running in
        # them.
        if has_namespaces:
            return False
        if caller_alive:
            # R14 (GPT R13 §一.3/§四 R14-01, R14-02): a lease
            # that ever bound a sandbox -- a recorded
            # sandbox_pid -- is not a never-bound lease,
            # whatever the namespace fields say. With no
            # namespaces the tree can never be proven dead
            # (_sandbox_tree_alive returns None, never False,
            # for such a lease), so the R14-02 reclaim condition
            # (tree provably dead AND the strict scan confirming
            # no live holder) can never be met while the caller
            # lives: the caller may still be tearing the tree
            # down, and a live UID/GID holder may survive it.
            # Expiry+grace alone must not reclaim it -- LIVE.
            # Only a TRULY never-bound lease (no sandbox_pid, no
            # pidns, no netns: the run never started a sandbox)
            # may be reclaimed past expiry+grace while its caller
            # lives.
            if has_sandbox_pid:
                return False
            # R14 (GPT R13 §四 R14-06): even a truly never-bound
            # lease goes stale only when the strict scan confirms
            # no live process holds the identity -- a foreign
            # holder could hold it, and the lease judgement must
            # not be the only gate. An unknown scan keeps it LIVE.
            if now <= data["expires"] + _SANDBOX_LEASE_GRACE_SECONDS:
                return False
            return _lease_identity_holder_dead(path)
        sandbox_pid = data.get("sandbox_pid")
        if isinstance(sandbox_pid, int):
            # R15 (GPT R14 §一/§三 R15-01): _pid_alive_strict()
            # is tri-state -- True = alive -> LIVE, False =
            # provably dead -> continue to the expiry/holder
            # checks below, None = undeterminable -> LIVE. The
            # old code only tested truthiness, so None fell
            # through exactly like False and the lease went STALE
            # while its bootstrap might still be alive (a
            # bootstrap that has not dropped to the identity yet
            # is invisible to the holder scan). Only a
            # proven-dead bootstrap may continue.
            sandbox_alive = _pid_alive_strict(sandbox_pid)
            if sandbox_alive is not False:
                return False
        if now <= data["expires"]:
            return False
        return _lease_identity_holder_dead(path)
    try:
        mtime = os.stat(path).st_mtime
    except OSError:
        return True
    return mtime + _SANDBOX_LEASE_TTL_SECONDS <= now


def _release_lease_files(paths: list[str], run_id: str) -> None:
    """Best-effort release: unlink each lease file whose content
    still names this run_id. A file naming another run is never
    touched. All errors are swallowed: a leftover lease only
    blocks its identity until expiry, it never breaks a verdict.
    """
    if not paths:
        return
    try:
        lease_dir = _ensure_lease_dir()
    except RelayError:
        return
    try:
        lock_fd = _lease_dir_lock(lease_dir, shared=False)
    except RelayError:
        return
    try:
        for path in paths:
            data = _read_lease(path)
            if data is None or data.get("run_id") != run_id:
                continue
            try:
                os.unlink(path)
            except OSError:
                pass
    finally:
        _lease_dir_unlock(lock_fd)


def _write_lease_file(lease_dir: str, path: str,
                      content: dict[str, Any]) -> None:
    """Atomically replace a lease file (temp file + os.replace).

    The temp file is 0600 in the same directory, fsynced before the
    replace; the directory is fsynced after (best effort). A reader
    therefore always sees a complete lease or the previous one,
    never a torn write — a torn write would parse as unparsable and
    block the identity for up to a TTL.
    """
    raw = json.dumps(content, sort_keys=True).encode("utf-8")
    tmp = "%s.tmp-%d" % (path, os.getpid())
    fd = os.open(tmp, os.O_CREAT | os.O_WRONLY | os.O_TRUNC, 0o600)
    try:
        os.write(fd, raw)
        os.fsync(fd)
    except OSError:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    finally:
        os.close(fd)
    os.replace(tmp, path)
    try:
        dir_fd = os.open(lease_dir, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)
    except OSError:
        pass


class _SandboxLease:
    """A held per-run identity lease (R10, P1-R8-02).

    Created by _acquire_sandbox_outer_ids; the run must call
    release() when it ends ( _run_restricted does so in its
    finally blocks). Releasing twice is a no-op. The lease
    files hold only run_id / pid / expires — no secret — plus the
    R11 fields "sandbox_pid" (bound once the sandbox starts, see
    bind_sandbox_pid) and "renewals" (written by each renewal),
    plus the R12 fields "pidns" / "netns" (bound once the
    launcher reports them, see bind_sandbox_tree).

    R11: the lease also carries its lifetime bound: "deadline" is
    the acquire time plus _SANDBOX_LEASE_MAX_LIFETIME_SECONDS, and
    "max_renewals" is ceil(max_lifetime / renew_interval) — the
    renewal thread stops renewing at whichever comes first, so a
    lease can never be renewed without bound (see
    _lease_renewal_loop).
    """

    def __init__(self, run_id: str, pid: int, expires: float,
                 paths: list[str], deadline: float | None = None,
                 max_renewals: int | None = None) -> None:
        self.run_id = run_id
        self.pid = pid
        self.expires = expires
        self.paths = list(paths)
        self.sandbox_pid: int | None = None
        self.pidns: str | None = None
        self.netns: str | None = None
        self.renewals = 0
        self.deadline = (deadline if deadline is not None else expires)
        if max_renewals is None:
            interval = _SANDBOX_LEASE_RENEW_INTERVAL_SECONDS or 60
            if interval <= 0:
                interval = 60
            max_renewals = max(
                1, -(-_SANDBOX_LEASE_MAX_LIFETIME_SECONDS // interval))
        self.max_renewals = max_renewals
        self._released = False

    def _content(self, expires: float, renewals: int) -> dict[str, Any]:
        content: dict[str, Any] = {
            "run_id": self.run_id, "pid": self.pid,
            "expires": expires, "renewals": renewals}
        if self.sandbox_pid is not None:
            content["sandbox_pid"] = self.sandbox_pid
        if self.pidns is not None:
            content["pidns"] = self.pidns
        if self.netns is not None:
            content["netns"] = self.netns
        return content

    def bind_sandbox_tree(self, sandbox_pid: int,
                          pidns: str | None,
                          netns: str | None) -> None:
        """Bind the lease to the verifiable whole sandbox tree.

        R12 (P1-R8-02, GPT R11 §三 R12-03): records the bootstrap
        pid together with the run's PID and network namespace ids
        (written by the launcher, read by _run_restricted), so
        _lease_is_stale can judge the lease by whether any process
        is still in those namespaces instead of trusting one
        bootstrap pid. The binding itself is the same
        lock-and-rewrite as bind_sandbox_pid (a live foreign lease
        raises RelayError; a stale one is reclaimed); pidns is the
        primary identifier and netns is recorded when known (it
        may be None when the netns file could not be read).
        """
        self.pidns = pidns
        self.netns = netns
        self.bind_sandbox_pid(sandbox_pid)

    def bind_sandbox_pid(self, sandbox_pid: int) -> None:
        """Record the sandbox tree root pid in the lease files.

        Called by _run_restricted once _popen_sandbox has started
        the sandbox: from then on _lease_is_stale judges the lease
        by the tree's life, not just the caller's. Under the
        exclusive lock, rewrites each file whose run_id matches
        (keeping its expiry, adding sandbox_pid); a missing file is
        recreated (the directory was deleted between acquire and
        bind); a live foreign lease raises RelayError — the run is
        refused rather than run with a stolen identity.
        """
        self.sandbox_pid = sandbox_pid
        try:
            lease_dir = _ensure_lease_dir()
        except RelayError as exc:
            raise RelayError(
                "isolation_violation: cannot bind sandbox pid to "
                "lease: %s" % exc) from exc
        try:
            lock_fd = _lease_dir_lock(lease_dir, shared=False)
        except RelayError as exc:
            raise RelayError(
                "isolation_violation: cannot bind sandbox pid to "
                "lease: %s" % exc) from exc
        try:
            if self._released:
                raise RelayError(
                    "isolation_violation: cannot bind sandbox pid "
                    "to a released lease")
            now = time.time()
            for path in self.paths:
                data = _read_lease(path)
                if data is not None \
                        and data.get("run_id") != self.run_id:
                    if not _lease_is_stale(path, now):
                        raise RelayError(
                            "isolation_violation: sandbox identity "
                            "%s is held by a live lease (run %s); "
                            "refusing to run" % (
                                path, data.get("run_id")))
                    try:
                        os.unlink(path)
                    except OSError as exc:
                        raise RelayError(
                            "isolation_violation: cannot reclaim "
                            "stale lease file %s: %s"
                            % (path, exc)) from exc
                    data = None
                if data is None and os.path.exists(path):
                    if not _lease_is_stale(path, now):
                        raise RelayError(
                            "isolation_violation: unparsable lease "
                            "file %s in the way" % path)
                    try:
                        os.unlink(path)
                    except OSError as exc:
                        raise RelayError(
                            "isolation_violation: cannot remove "
                            "stale lease file %s: %s"
                            % (path, exc)) from exc
                expires = (data["expires"] if data is not None
                           else self.expires)
                try:
                    _write_lease_file(
                        lease_dir, path,
                        self._content(expires, self.renewals))
                except OSError as exc:
                    raise RelayError(
                        "isolation_violation: cannot write lease "
                        "file %s: %s" % (path, exc)) from exc
        finally:
            _lease_dir_unlock(lock_fd)

    def release(self) -> None:
        if self._released:
            return
        self._released = True
        _release_lease_files(self.paths, self.run_id)


def _renew_lease_files(lease: "_SandboxLease",
                       now: float) -> tuple[str, str]:
    """One renewal step for a held lease (R11, P1-R8-02).

    Under the exclusive lease-directory lock, for each lease file:
    missing -> recreate it (the lease directory was deleted:
    rebuild, same run_id); ours -> rewrite with a fresh expiry
    (capped at the lease deadline) and renewals + 1; another run's
    -> reclaim it if stale, else report "stolen" and touch nothing.
    Returns ("ok", ...) on success (lease.renewals / lease.expires
    updated), ("stolen", detail) when a live foreign lease holds the
    identity, ("released", ...) when the lease was already released,
    and ("failed", detail) for anything else (directory or lock
    failure, an unparsable file in the way): the caller retries on
    the next tick and fails the run after repeated failures. A live
    foreign lease is never overwritten.
    """
    if lease._released:
        return ("released", "lease already released")
    try:
        lease_dir = _ensure_lease_dir()
    except RelayError as exc:
        return ("failed", "cannot ensure lease directory: %s" % exc)
    try:
        lock_fd = _lease_dir_lock(lease_dir, shared=False)
    except RelayError as exc:
        return ("failed", "cannot lock lease directory: %s" % exc)
    try:
        if lease._released:
            return ("released", "lease already released")
        new_expires = min(now + _SANDBOX_LEASE_TTL_SECONDS,
                          lease.deadline)
        new_renewals = lease.renewals + 1
        content = lease._content(new_expires, new_renewals)
        for path in lease.paths:
            data = _read_lease(path)
            if data is None and os.path.exists(path):
                if not _lease_is_stale(path, now):
                    return ("failed",
                            "unparsable lease file %s in the way"
                            % path)
                try:
                    os.unlink(path)
                except OSError:
                    return ("failed",
                            "cannot remove stale lease file %s" % path)
                data = None
            if data is not None and data.get("run_id") != lease.run_id:
                if not _lease_is_stale(path, now):
                    return ("stolen",
                            "identity %s is held by a live lease "
                            "(run %s); refusing to overwrite it"
                            % (path, data.get("run_id")))
                try:
                    os.unlink(path)
                except OSError:
                    return ("failed",
                            "cannot remove stale lease file %s" % path)
            try:
                _write_lease_file(lease_dir, path, content)
            except OSError as exc:
                return ("failed", "cannot write lease file %s: %s"
                        % (path, exc))
        lease.renewals = new_renewals
        lease.expires = new_expires
        return ("ok", "renewed to %r" % new_expires)
    finally:
        _lease_dir_unlock(lock_fd)


def _lease_renewal_loop(lease: "_SandboxLease",
                        proc: subprocess.Popen,
                        stop: threading.Event,
                        error: dict[str, str]) -> None:
    """Heartbeat for one run's lease (R11, P1-R8-02).

    Runs in a daemon thread owned by _run_restricted: every
    _SANDBOX_LEASE_RENEW_INTERVAL_SECONDS it renews the lease (see
    _renew_lease_files) until the run ends (stop is set) or the
    lease can no longer be renewed. A renewal that reports the
    identity stolen, a run past its lifetime cap (deadline, or the
    renewal count cap derived from it), or three consecutive failed
    renewals terminates the run: the thread records the error and
    kills the sandbox process, and _run_restricted raises RelayError
    instead of returning a verdict — the run must not continue
    unprotected. A single failed renewal only retries on the next
    tick (the grace covers five missed renewals). The loop never
    kills the process once stop is set (the run already ended), and
    it never writes after the lease is released (the renewal checks
    lease._released under the same lock the release takes).
    """
    failures = 0
    while True:
        interval = _SANDBOX_LEASE_RENEW_INTERVAL_SECONDS or 60
        if interval <= 0:
            interval = 60
        if stop.wait(interval):
            return
        if not _SANDBOX_LEASE_RENEWAL_ENABLED:
            continue
        now = time.time()
        if now >= lease.deadline \
                or lease.renewals >= lease.max_renewals:
            error["error"] = (
                "sandbox lease maximum lifetime reached "
                "(acquired + %d s, %d renewals); terminating the run "
                "instead of running without lease protection"
                % (_SANDBOX_LEASE_MAX_LIFETIME_SECONDS,
                   lease.max_renewals))
            break
        status, detail = _renew_lease_files(lease, now)
        if status == "ok":
            failures = 0
            continue
        if status == "released":
            return
        if status == "stolen":
            error["error"] = (
                "sandbox lease identity stolen (%s); terminating "
                "the run instead of running with a conflicting "
                "identity" % detail)
            break
        failures += 1
        if failures >= 3:
            error["error"] = (
                "sandbox lease renewal failed %d times in a row "
                "(%s); terminating the run instead of running "
                "without lease protection" % (failures, detail))
            break
    if "error" in error and not stop.is_set():
        try:
            proc.kill()
        except OSError:
            pass


def _select_one_id(kind: str, residual: set[int] | None = None) -> tuple[int, str]:
    """Select one dedicated sandbox id (uid or gid), or refuse.

    Order (R9, P1-R8-02): first the calling user's configured
    subordinate range (/etc/subuid or /etc/subgid), then the first
    verified-free id in the reserved range. A candidate is accepted
    only if it is none of 0, 65534 (nobody) or 65535 (overflow), is
    not the invoking id, is not excluded by the residual scan
    (a file it owns, or a POSIX ACL naming it, under
    _SANDBOX_SCAN_ROOTS), is not in use by any account or live
    process, is mappable in this process's namespace (read from
    /proc/self/uid_map or gid_map: on this VM only 0..65535 are
    mappable, so a subordinate start of 100000 is correctly skipped
    here, while on a true-root host the whole range is mappable),
    and holds no live lease. No candidate anywhere means RelayError
    (isolation_violation): the run is refused, never run with a
    conflicting identity.

    This is a selection, not an allocation: it takes no lease, so
    two concurrent callers can still return the same id. The
    production path must use _acquire_sandbox_outer_ids, which
    re-checks every condition under the lease lock and creates the
    lease atomically. Direct callers (tests, inspection) use this
    function and must not treat its answer as reserved.
    """
    if kind == "uid":
        map_path = "/proc/self/uid_map"
    else:
        map_path = "/proc/self/gid_map"
    if residual is None:
        ids = [cand for cand, _ in _candidate_ids(kind)]
        if kind == "uid":
            residual, _ = _scan_residual_owners(ids, [])
        else:
            _, residual = _scan_residual_owners([], ids)
    ranges = _mappable_ranges(map_path)
    low, high = (_RESERVED_UID_RANGE if kind == "uid"
                 else _RESERVED_GID_RANGE)
    lease_dir = ""
    try:
        lease_dir = _ensure_lease_dir()
    except RelayError:
        # No trustworthy lease directory: no lease information is
        # available, so selection proceeds without it. Allocation
        # (_acquire_one_id) fails closed on the same condition
        # instead — selection is advisory, allocation is not.
        lease_dir = ""
    now = time.time()
    for candidate, source in _candidate_ids(kind):
        if not _id_usable(kind, candidate, residual, ranges):
            continue
        if lease_dir:
            path = _lease_path(lease_dir, kind, candidate)
            if os.path.exists(path) \
                    and not _lease_is_stale(path, now):
                continue
        return candidate, source
    raise RelayError(
        "isolation_violation: no safe sandbox %s available "
        "(no usable subordinate range and no free, mappable id in "
        "the reserved range %d-%d); refusing to run" % (kind, low, high))


def _select_sandbox_outer_ids(
        residual: tuple[set[int], set[int]] | None = None
) -> tuple[int, int, str, str]:
    """Select the dedicated sandbox (outer uid, outer gid) plus sources.

    The uid and gid are selected independently (each prefers its own
    subordinate range, else the reserved range); they often coincide
    numerically but need not. The residual scan runs once for both
    kinds. Raises RelayError when either side has no safe id: the
    caller must refuse the run, never fall back to another identity.
    As with _select_one_id, this is a selection, not an allocation:
    the production path uses _acquire_sandbox_outer_ids.
    """
    if residual is None:
        uid_ids = [cand for cand, _ in _candidate_ids("uid")]
        gid_ids = [cand for cand, _ in _candidate_ids("gid")]
        residual = _scan_residual_owners(uid_ids, gid_ids)
    uid, uid_source = _select_one_id("uid", residual[0])
    gid, gid_source = _select_one_id("gid", residual[1])
    return uid, gid, uid_source, gid_source


def _acquire_one_id(kind: str, residual: set[int], run_id: str,
                    now: float) -> tuple[int, str, str]:
    """Atomically lease one sandbox id, or refuse.

    Every _id_usable condition is re-checked under the exclusive
    lease-directory lock, and the lease file is created with
    O_CREAT|O_EXCL, so two concurrent runs can never be handed the
    same id: the loser sees the winner's live lease and moves to
    the next candidate. A stale lease (expired, or its pid dead)
    is reclaimed first (unlink under the lock, then the same
    O_EXCL create). With _SANDBOX_LEASE_ENABLED False no lease
    file is created at all (mutation seam — the concurrent-runs
    regression must then fail). Returns (id, source, lease path).
    """
    ranges = _mappable_ranges(
        "/proc/self/uid_map" if kind == "uid" else "/proc/self/gid_map")
    low, high = (_RESERVED_UID_RANGE if kind == "uid"
                 else _RESERVED_GID_RANGE)
    if not _SANDBOX_LEASE_ENABLED:
        for candidate, source in _candidate_ids(kind):
            if _id_usable(kind, candidate, residual, ranges):
                return candidate, source, ""
        raise RelayError(
            "isolation_violation: no safe sandbox %s available "
            "(no usable subordinate range and no free, mappable "
            "id in the reserved range %d-%d); refusing to run"
            % (kind, low, high))
    lease_dir = _ensure_lease_dir()
    lock_fd = _lease_dir_lock(lease_dir, shared=False)
    try:
        for candidate, source in _candidate_ids(kind):
            if not _id_usable(kind, candidate, residual, ranges):
                continue
            path = _lease_path(lease_dir, kind, candidate)
            if os.path.exists(path) and not _lease_is_stale(path, now):
                continue
            if os.path.exists(path):
                try:
                    os.unlink(path)
                except OSError:
                    continue
            try:
                fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY,
                             0o600)
            except FileExistsError:
                continue
            except OSError:
                continue
            try:
                content = json.dumps(
                    {"run_id": run_id, "pid": os.getpid(),
                     "expires": now + _SANDBOX_LEASE_TTL_SECONDS},
                    sort_keys=True).encode("utf-8")
                os.write(fd, content)
                os.fsync(fd)
            except OSError:
                try:
                    os.unlink(path)
                except OSError:
                    pass
                continue
            finally:
                os.close(fd)
            try:
                dir_fd = os.open(lease_dir, os.O_RDONLY | os.O_DIRECTORY)
                try:
                    os.fsync(dir_fd)
                finally:
                    os.close(dir_fd)
            except OSError:
                pass
            return candidate, source, path
    finally:
        _lease_dir_unlock(lock_fd)
    raise RelayError(
        "isolation_violation: no safe sandbox %s available "
        "(no usable subordinate range and no free, mappable id in "
        "the reserved range %d-%d); refusing to run" % (kind, low, high))


def _acquire_sandbox_outer_ids() -> tuple[int, int, str, str, _SandboxLease]:
    """Atomically lease the dedicated sandbox (outer uid, outer gid)
    for one run, plus sources and the lease to release afterwards.

    The residual scan runs once for both kinds; the uid is leased
    first and released again if the gid lease fails, so a failed
    allocation never holds half an identity. The caller must call
    lease.release() when the run ends (even on refusal paths);
    a lease that is never released still expires (TTL) or is
    reclaimed once its holder processes are dead (see
    _lease_is_stale). R11: the lease's lifetime is bounded — its
    deadline is acquire time plus _SANDBOX_LEASE_MAX_LIFETIME_SECONDS
    and its renewal count is capped (see _SandboxLease) — so a run
    can never renew without bound. Raises RelayError when either
    side has no safe id: the run is refused, never run with a
    conflicting identity.
    """
    uid_ids = [cand for cand, _ in _candidate_ids("uid")]
    gid_ids = [cand for cand, _ in _candidate_ids("gid")]
    residual_uid, residual_gid = _scan_residual_owners(uid_ids, gid_ids)
    run_id = uuid.uuid4().hex
    now = time.time()
    uid, uid_source, uid_path = _acquire_one_id(
        "uid", residual_uid, run_id, now)
    try:
        gid, gid_source, gid_path = _acquire_one_id(
            "gid", residual_gid, run_id, now)
    except BaseException:
        if uid_path:
            _release_lease_files([uid_path], run_id)
        raise
    deadline = now + _SANDBOX_LEASE_MAX_LIFETIME_SECONDS
    interval = _SANDBOX_LEASE_RENEW_INTERVAL_SECONDS or 60
    if interval <= 0:
        interval = 60
    max_renewals = max(
        1, -(-_SANDBOX_LEASE_MAX_LIFETIME_SECONDS // interval))
    lease = _SandboxLease(run_id, os.getpid(),
                          now + _SANDBOX_LEASE_TTL_SECONDS,
                          [p for p in (uid_path, gid_path) if p],
                          deadline=deadline, max_renewals=max_renewals)
    return uid, gid, uid_source, gid_source, lease


def _prepare_worktree_for_downgrade(cwd: str,
                                    outer_uid: int | None = None) -> None:
    """Make the worktree readable and writable by the downgraded command.

    The command runs as inner uid _DOWNGRADE_UID, which maps to the
    dedicated sandbox identity (outer_uid, R9, P1-R8-02 — never the
    invoking uid plus one) outside the sandbox. The worktree is a
    temporary copy (verify_code_task makes it), so it is chown'd to
    that uid and made world-readable (dirs 0755, files 0644): the
    command can read and write it exactly as it could as the invoking
    user, and the host can still read it. Symlinks are left alone.
    When outer_uid is None the identity is selected here (which
    raises RelayError when none is safe). Raises RelayError when the
    ownership change fails: the run is refused rather than run with a
    worktree the command cannot read.
    """
    if outer_uid is None:
        outer_uid, _, _, _ = _select_sandbox_outer_ids()
    outer = outer_uid
    try:
        for dirpath, dirnames, filenames in os.walk(cwd):
            os.chown(dirpath, outer, -1)
            os.chmod(dirpath, 0o755)
            for name in filenames:
                path = os.path.join(dirpath, name)
                if os.path.islink(path):
                    continue
                os.chown(path, outer, -1)
                os.chmod(path, 0o644)
            dirnames[:] = [d for d in dirnames
                           if not os.path.islink(os.path.join(dirpath, d))]
    except OSError as exc:
        raise RelayError(
            "isolation_violation: cannot hand the worktree to the "
            "downgraded uid: " + str(exc)) from exc


def _restore_worktree_owner(cwd: str, uid: int) -> None:
    """Best-effort restore of the worktree owner (see above).

    Returns the copy to the invoking uid AND gid, so the caller can
    inspect and remove it afterwards. Restoring the gid matters as
    much as the uid (R10, P1-R8-02): files a run creates inside the
    worktree are born owned by the outer (uid, gid), and restoring
    only the uid would leave them group-owned by a sandbox identity
    — the residual scan would then exclude that gid forever, and a
    suite that leaks a worktree per run would burn through the
    whole reserved gid range. Failures are ignored: a leftover
    temporary copy with the wrong owner is a cleanup nuisance, not
    a reason to fail the run's verdict.
    """
    gid = os.getgid()
    try:
        for dirpath, dirnames, filenames in os.walk(cwd):
            try:
                os.chown(dirpath, uid, gid)
            except OSError:
                pass
            for name in filenames:
                path = os.path.join(dirpath, name)
                if os.path.islink(path):
                    continue
                try:
                    os.chown(path, uid, gid)
                except OSError:
                    pass
            dirnames[:] = [d for d in dirnames
                           if not os.path.islink(os.path.join(dirpath, d))]
    except OSError:
        pass


def _run_restricted(argv: list[str], cwd: str, timeout_seconds: int) -> dict[str, Any]:
    """Run one trusted command in a scrubbed environment.

    Proxy and credential-shaped variables are dropped; a
    RELAYPATCH_NO_NETWORK marker is set; the whole command runs inside
    a restricted execution environment with kernel network isolation —
    a fresh user+network+IPC namespace (see _probe_sandbox_prefix), and, in
    the full tier, a mount namespace covering sensitive host paths
    (see _file_cover_targets). R10 (P1-R8-02): the run also holds a
    leased per-run identity (see _acquire_sandbox_outer_ids — never
    reused while a lease is live or a residual file/ACL names it)
    and a fresh empty /tmp and /dev/shm (tmpfs per run, with only
    the run's own worktree and run directory bound back), so a later
    run cannot read an earlier run's private files outside the
    worktree. R11 (P1-R8-02): the run also gets its own IPC namespace
    (CLONE_NEWIPC, "-i" in _SANDBOX_PREFIX_CANDIDATES), so a POSIX
    message queue or System V IPC object one run leaves behind is
    invisible to the next run even when the outer identity is reused
    — IPC objects are not files, so neither the per-run tmpfs nor the
    residual scan covers them. The launcher also remounts a fresh
    mqueue filesystem on /dev/mqueue, so the run's /dev/mqueue view
    shows its own IPC namespace instead of the host's (without the
    remount a run could list host queues and unlink a same-uid host
    queue by path, even though mq_open itself is namespaced).
    R11 (P1-R8-02): the run's identity lease is bound to the sandbox
    process tree, not just to the calling pid: the bootstrap, its
    user-namespace child and the launcher all carry PR_SET_PDEATHSIG
    (SIGKILL), so the caller's death kills the tree instead of
    orphaning it, and the lease is stale only once the caller AND
    the tree are dead (see _lease_is_stale). R12 (P1-R8-02, GPT R11
    §三): the binding is now to the verifiable whole tree — the
    lease records the run's PID and network namespace ids (written
    by the launcher, bound by bind_sandbox_tree), and stale is
    fail-closed: a live tree protects its identity past expiry and
    past grace, and an unreadable /proc never frees an identity.
    The command timeout is also enforced by the launcher inside
    the sandbox (the caller's timeout plus 10 s of grace), so an
    orphan is still bounded after the caller dies. The lease is
    renewed on
    a heartbeat for the run's whole life (see _lease_renewal_loop):
    a run whose lease cannot be renewed — identity stolen, maximum
    lifetime reached (3600 s, the TrustedConfig maximum), repeated
    renewal failures — is terminated and refused instead of
    continuing unprotected. The lease directory lives under the
    calling user's data home, not the temp dir (see _lease_dir_path),
    so no tmp cleaner can delete it mid-run.
    For Python commands a sitecustomize
    additionally blocks socket creation at startup and transitively
    for descendant Python processes (see _SOCKET_BLOCKER); that layer
    is defense in depth, the namespaces are the enforcement. Every
    process of the run is bound by resource limits (CPU and address
    space in _restricted_preexec, open files likewise, and the
    process-count limit applied inside by the launcher after the
    command is downgraded to a non-root uid — R8, P1-R7-01: the kernel
    does not enforce RLIMIT_NPROC for real uid 0, so the limit is only
    real for the downgraded uid). The launcher also sets
    PR_SET_NO_NEW_PRIVS on the command after the downgrade and before
    exec (R9, P1-R8-01), so no descendant can regain privileges by
    exec'ing a setuid-root binary through any spawn path; a failure to
    set it refuses the run instead of running unlocked. The run is one process group in a
    new session inside a fresh PID namespace, so a timeout kills every
    process in the run's PID namespace (killpg, then the
    launcher's exit as PID 1 makes the kernel SIGKILL every remaining
    process in the namespace, including setsid escapees and
    nested-netns descendants), and a normal completion does the same
    when the launcher exits after the command. R10 (GPT R9 §三): this
    guarantee does not depend on nested-netns creation being refused
    — a lone unshare(CLONE_NEWNET) is refused for the downgraded
    command, but a combined unshare(CLONE_NEWUSER | CLONE_NEWNET)
    succeeds and really creates a nested netns, and the PID namespace
    still kills its descendants (regressions
    test_combined_user_netns_escape_is_killed_on_normal_exit /
    test_combined_user_netns_escape_is_killed_on_timeout). A
    namespace sweep then kills anything left as a backup. If the restricted environment
    cannot be built, the command is refused with RelayError
    (isolation_violation) instead of running unisolated. The same
    refusal applies when the only tier available is the degraded one
    (filesystem.mode == "none": network isolation without any file
    isolation): an untrusted patch is never executed without file
    isolation, and the refusal happens before any run directory or
    launcher is built. A Python
    command carrying -S/-I/-E cannot be isolated, so it is refused
    with RelayError (isolation_violation) as well. Output is captured
    and capped. The call never raises for a non-zero exit: the exit
    code is part of the record. (A non-zero exit whose stderr begins
    with "unshare:" or contains "relaypatch-sandbox-setup-failed:"
    means sandbox setup itself failed, not the command, and is raised
    as RelayError.)
    """
    env = {k: v for k, v in os.environ.items()
           if "PROXY" not in k.upper()
           and not any(k.upper().endswith(s)
                       for s in ("_API_KEY", "_TOKEN", "_SECRET", "_PASSWORD"))}
    env["RELAYPATCH_NO_NETWORK"] = "1"
    env["PYTHONNOUSERSITE"] = "1"
    env.pop("PYTHONHOME", None)
    sandbox = _get_sandbox_prefix()
    if sandbox is None:
        raise RelayError(
            "isolation_violation: restricted execution environment "
            "unavailable (sandbox could not be built: unshare "
            "user+net namespace); refusing to run untrusted code "
            "unisolated")
    file_mode = _get_sandbox_file_mode()
    if file_mode is _UNSET:
        file_mode = "none"
    covers = _get_sandbox_covers() if file_mode == "mount_cover" else []
    if covers is _UNSET:
        covers = []
    if file_mode == "none":
        # R6 (P1-R5-01): degraded tier — network isolation only, no
        # file isolation. There is no "trusted command only" path
        # through here: _run_restricted's sole caller applies a
        # model-supplied patch before running, so the executed code
        # always contains untrusted content. Refuse before building
        # the run directory or the launcher, so nothing executes.
        raise RelayError(
            "isolation_violation: filesystem.mode == none (degraded "
            "tier: network isolation only, no file isolation); "
            "refusing to execute an untrusted patch without file "
            "isolation")
    network = "blocked_by_sandbox"
    # R8 (P1-R7-01): the worktree copy is handed to the downgraded uid
    # before the run and its owner restored afterwards (see
    # _prepare_worktree_for_downgrade). The restore runs even when the
    # run itself is refused below.
    # R10 (P1-R8-02): the outer identity is leased once here (see
    # _acquire_sandbox_outer_ids) and used for the worktree handover,
    # the bootstrap map, and the launcher environment alike, so one
    # run never mixes two identities — and two runs never share one
    # while a lease is live or a residual file names it. The lease
    # is released in the finally blocks below, after the run ends
    # and the worktree owner is restored. Leasing raises RelayError
    # when no safe identity exists: the run is refused before
    # anything executes.
    # R10: the worktree must live strictly under the temp dir: the
    # launcher binds it back into the fresh per-run /tmp tmpfs, and
    # a bare /tmp cwd (or one elsewhere) cannot be bound back — a
    # command inheriting such a cwd would keep the host /tmp as its
    # directory. verify_code_task always builds its worktree with
    # tempfile.mkdtemp, so this only refuses a misused direct call.
    worktree_uid = os.getuid()
    tmp_root = tempfile.gettempdir()
    if not _under(os.path.normpath(cwd), tmp_root) \
            or os.path.normpath(cwd) == os.path.normpath(tmp_root):
        raise RelayError(
            "isolation_violation: worktree must be a directory "
            "strictly under the temp dir %s (got %s); refusing to "
            "run" % (tmp_root, cwd))
    lease = None
    try:
        outer_uid, outer_gid, _, _, lease = _acquire_sandbox_outer_ids()
        _prepare_worktree_for_downgrade(cwd, outer_uid)
    except RelayError:
        if lease is not None:
            lease.release()
        _restore_worktree_owner(cwd, worktree_uid)
        raise
    # R11 (P1-R8-02): the lease renewal heartbeat (see
    # _lease_renewal_loop): started once the sandbox exists, stopped
    # in the finally below before the lease is released.
    # renewal_error carries a fatal renewal failure back to the
    # caller, which refuses the run instead of returning a verdict
    # for it.
    renewal_stop: threading.Event | None = None
    renewal_thread: threading.Thread | None = None
    renewal_error: dict[str, str] = {}
    run_dir = tempfile.mkdtemp(prefix="relaypatch-sandbox-")
    try:
        os.chmod(run_dir, 0o755)
        launcher = Path(run_dir, "launcher.py")
        launcher.write_text(_LAUNCHER_SOURCE, encoding="utf-8")
        os.chmod(launcher, 0o644)
        bootstrap = Path(run_dir, "bootstrap.py")
        bootstrap.write_text(_BOOTSTRAP_SOURCE, encoding="utf-8")
        os.chmod(bootstrap, 0o644)
        netns_file = Path(run_dir, "netns")
        env["RELAYPATCH_NETNS_FILE"] = str(netns_file)
        pidns_file = Path(run_dir, "pidns")
        env["RELAYPATCH_PIDNS_FILE"] = str(pidns_file)
        # R12 (P1-R8-02, GPT R11 §三 R12-03): the command timeout
        # also travels to the launcher, which enforces it inside
        # the sandbox — the caller's communicate(timeout=...) dies
        # with the caller, so it cannot bound an orphan; the
        # launcher adds 10 s of grace so the caller's timeout wins
        # while the caller is alive.
        env["RELAYPATCH_CMD_TIMEOUT_SECONDS"] = str(timeout_seconds)
        # R12 (P1-R8-02, GPT R11 §三 R12-01): the parent-death-pipe
        # fault seam travels to the bootstrap (tests only; unset in
        # production). A caller-set env value passes through when
        # the module seam is unset.
        if _SANDBOX_PARENT_PIPE_FAULT:
            env["RELAYPATCH_PARENT_PIPE_FAULT"] = str(
                _SANDBOX_PARENT_PIPE_FAULT)
        status_file = Path(run_dir, "cmd_status")
        env["RELAYPATCH_CMD_STATUS_FILE"] = str(status_file)
        # R10 (P1-R8-02): the fresh per-run /tmp tmpfs binds back
        # only the run's own directories — the worktree, the run
        # directory (launcher, bootstrap, sitecustomize, status and
        # netns files) and the _SANDBOX_TMP_BIND_BACKS seam extras.
        # The launcher validates every entry (directory strictly
        # under /tmp or $TMPDIR) and refuses the run on a bad one.
        # RELAYPATCH_TMP_ISOLATION carries the _SANDBOX_TMP_ISOLATION
        # mutation seam to the launcher ("0" disables the tmpfs).
        env["RELAYPATCH_TMP_BIND_BACKS"] = os.pathsep.join(
            [cwd, str(run_dir), *_SANDBOX_TMP_BIND_BACKS])
        env["RELAYPATCH_TMP_ISOLATION"] = (
            "1" if _SANDBOX_TMP_ISOLATION else "0")
        # R11 (P1-R8-02): RELAYPATCH_MQUEUE_REMOUNT carries the
        # _SANDBOX_MQUEUE_REMOUNT mutation seam to the launcher
        # ("0" skips the fresh /dev/mqueue mount).
        env["RELAYPATCH_MQUEUE_REMOUNT"] = (
            "1" if _SANDBOX_MQUEUE_REMOUNT else "0")
        # R11 (P1-R8-02): RELAYPATCH_PDEATHSIG carries the
        # _SANDBOX_PDEATHSIG seam to the bootstrap and the launcher
        # ("0" disables the parent-death signal; anything else is
        # the signal number, default SIGKILL).
        env["RELAYPATCH_PDEATHSIG"] = (
            "0" if _SANDBOX_PDEATHSIG is None
            else str(int(_SANDBOX_PDEATHSIG)))
        # R8 (P1-R7-01): the downgrade uid and the process-count limit
        # travel to the bootstrap and the launcher through the
        # environment. A None constant means "do not apply" (the test
        # seam for the mutation check): the launcher then runs the
        # command as the namespace root / without a process-count
        # limit, and the regression test must fail.
        if _DOWNGRADE_UID is not None:
            env["RELAYPATCH_DOWNGRADE_UID"] = str(_DOWNGRADE_UID)
            # R9 (P1-R8-02): the dedicated outer identity for the
            # bootstrap map (re-validated there before the write).
            env["RELAYPATCH_DOWNGRADE_OUTER_UID"] = str(outer_uid)
            env["RELAYPATCH_DOWNGRADE_OUTER_GID"] = str(outer_gid)
        if _RLIMIT_NPROC is not None:
            env["RELAYPATCH_RLIMIT_NPROC"] = str(_RLIMIT_NPROC)
        if _NO_NEW_PRIVS is not None:
            env["RELAYPATCH_NO_NEW_PRIVS"] = "1" if _NO_NEW_PRIVS else "0"
        if _is_python_command(argv):
            flag = _has_isolation_defeating_flag(argv)
            if flag is not None:
                raise RelayError(
                    "isolation_violation: python flag " + flag +
                    " skips the network blocker; refusing to run unisolated")
            Path(run_dir, "sitecustomize.py").write_text(
                _SOCKET_BLOCKER, encoding="utf-8")
            # The blocker is read by the downgraded command, so it
            # must be world-readable even under a restrictive umask
            # (this host's is 0007, which would otherwise make it
            # 0660 and unreadable by the downgrade uid).
            os.chmod(Path(run_dir, "sitecustomize.py"), 0o644)
            # The launcher (not this process) prepends the blocker
            # directory to PYTHONPATH for the command: the launcher
            # itself runs with -S and must not load the blocker.
            env["RELAYPATCH_BLOCKER_DIR"] = run_dir
            network = "blocked_for_python"
        else:
            env["RELAYPATCH_BLOCKER_DIR"] = ""
        run_argv = _sandbox_argv(list(sandbox), str(bootstrap),
                                 str(launcher), covers, list(argv), True)
        try:
            proc = _popen_sandbox(run_argv, env, cwd=cwd)
        except Exception as exc:
            raise RelayError(
                "isolation_violation: sandbox setup failed: " + str(exc)) from exc
        # R12 (P1-R8-02, GPT R11 §三 R12-03): bind the lease to
        # the verifiable whole sandbox tree, not one bootstrap pid.
        # The launcher writes its PID namespace id to the pidns
        # file as soon as it starts (before forking the command);
        # wait for it here, then bind the bootstrap pid together
        # with the pidns and netns ids. A live process that never
        # produces a pidns file is killed and the run refused — a
        # tree that cannot be identified cannot be protected. A
        # process that already exited leaves pidns None: the
        # setup-failure check below refuses on its marker. A bind
        # failure kills the sandbox and refuses the run: the lease
        # must name the tree it protects, or the run does not
        # start.
        try:
            pidns_id = _wait_for_pidns_file(str(pidns_file), proc,
                                            timeout=30)
            netns_id_early = _read_netns_id(str(netns_file), proc.pid)
            lease.bind_sandbox_tree(proc.pid, pidns_id, netns_id_early)
        except RelayError:
            try:
                proc.kill()
            except OSError:
                pass
            try:
                proc.wait(timeout=10)
            except Exception:
                pass
            raise
        renewal_stop = threading.Event()
        renewal_thread = threading.Thread(
            target=_lease_renewal_loop,
            args=(lease, proc, renewal_stop, renewal_error),
            daemon=True, name="relaypatch-lease-renewal")
        renewal_thread.start()
        netns_id: str | None = None
        stragglers_killed = 0
        try:
            stdout, stderr = proc.communicate(timeout=timeout_seconds)
            exit_code, timed_out = proc.returncode, False
            # R7: the launcher (PID 1) exits with the command's code,
            # or 128+signal for a signal death; the status file it
            # writes carries the exact wait status, so a signal death
            # is reported as a negative exit code (as before).
            mapped = _read_cmd_status(str(status_file))
            if mapped is not None:
                exit_code = mapped
        except subprocess.TimeoutExpired as exc:
            timed_out = True
            exit_code = None
            stdout = _decode_output(exc.stdout)
            stderr = _decode_output(exc.stderr)
            # The command has been running for the whole timeout, so
            # the launcher has written the id and the child has exec'd:
            # the namespace id read now is trustworthy.
            netns_id = _read_netns_id(str(netns_file), proc.pid)
            if _PROCESS_TREE_KILL:
                stragglers_killed += _terminate_process_tree(proc, netns_id)
            else:
                try:
                    proc.kill()
                except OSError:
                    pass
            try:
                stdout, stderr = proc.communicate(timeout=10)
            except subprocess.TimeoutExpired as exc2:
                stdout = _decode_output(exc2.stdout) or stdout
                stderr = _decode_output(exc2.stderr) or stderr
        if _PROCESS_TREE_KILL:
            if netns_id is None:
                netns_id = _read_netns_id(str(netns_file), proc.pid)
            stragglers_killed += _sweep_netns(netns_id)
            residual = _processes_in_netns(netns_id)
            if residual:
                raise RelayError(
                    "isolation_violation: could not terminate the "
                    "run; residual pids in the "
                    "run's network namespace: " +
                    ", ".join(str(p) for p in residual))
    finally:
        # R11 (P1-R8-02): stop the renewal heartbeat and wait for it
        # before releasing the lease: a renewal landing after the
        # release would recreate the lease file and block the
        # identity until its TTL. The join is bounded (15 s); the
        # thread is a daemon, so a stuck thread cannot hang the run
        # — and the renewal itself re-checks lease._released under
        # the same lock the release takes.
        if renewal_stop is not None:
            renewal_stop.set()
        if renewal_thread is not None:
            renewal_thread.join(timeout=15)
        _restore_worktree_owner(cwd, worktree_uid)
        shutil.rmtree(run_dir, ignore_errors=True)
        # R10 (P1-R8-02): release the identity lease now that the
        # run's processes are dead and the worktree is restored. A
        # later run may re-select this identity only if the residual
        # scan then proves no file or ACL names it.
        if lease is not None:
            lease.release()
    # R11 (P1-R8-02): a fatal renewal failure (identity stolen,
    # maximum lifetime reached, repeated renewal failures) means the
    # run lost its lease protection: refuse the verdict instead of
    # returning one for an unprotected run. The renewal thread
    # already killed the sandbox process.
    if renewal_error:
        raise RelayError(
            "isolation_violation: " + renewal_error["error"])
    if exit_code not in (None, 0) and (
            stderr.lstrip().startswith("unshare:")
            or "relaypatch-sandbox-setup-failed:" in stderr):
        raise RelayError(
            "isolation_violation: sandbox setup failed: " +
            stderr.strip().splitlines()[0])
    truncated = False
    if len(stdout.encode("utf-8")) > MAX_OUTPUT_BYTES:
        stdout = stdout.encode("utf-8")[:MAX_OUTPUT_BYTES].decode("utf-8", "replace")
        truncated = True
    if len(stderr.encode("utf-8")) > MAX_OUTPUT_BYTES:
        stderr = stderr.encode("utf-8")[:MAX_OUTPUT_BYTES].decode("utf-8", "replace")
        truncated = True
    return {"exit_code": exit_code, "stdout": stdout, "stderr": stderr,
            "timed_out": timed_out, "network": network,
            "network_note": _NETWORK_NOTES[network],
            "output_truncated": truncated,
            "sandbox_tier": "full" if file_mode == "mount_cover" else "degraded",
            # R10 (P1-R8-02): the leased outer identity this run used,
            # so callers (and regression tests) can prove two runs
            # did not share one without parsing the uid_map.
            "sandbox_outer_uid": outer_uid,
            "sandbox_outer_gid": outer_gid,
            "filesystem": {"mode": file_mode,
                           "covered": list(covers)},
            "resource_limits": {"cpu_seconds": _RLIMIT_CPU_SECONDS,
                                "address_space_bytes": _RLIMIT_AS_BYTES,
                                "max_processes": _RLIMIT_NPROC,
                                "max_open_files": _RLIMIT_NOFILE},
            "stragglers_killed": stragglers_killed}


class PatchVerifier:
    """Apply a patch to an isolated worktree and run a trusted command.

    Patch shape: {"files": [{"path": rel, "old": str, "new": str}]}.
    There is no delete operation: a patch can never remove a file, so
    deleting the tests cannot become the completion condition. The old
    block must occur exactly once in the file, or the patch is refused.
    """

    def __init__(self, config: TrustedConfig):
        self.config = config

    @staticmethod
    def _check_patch(patch: Any, allowed_dirs: list[str],
                     protected_dirs: list[str]) -> list[dict[str, str]]:
        if not isinstance(patch, dict) or set(patch) != {"files"} \
                or not isinstance(patch["files"], list) or not patch["files"]:
            raise RelayError("patch must carry a non-empty files list")
        seen: set[str] = set()
        for entry in patch["files"]:
            if not isinstance(entry, dict) or set(entry) != {"path", "old", "new"}:
                raise RelayError("each patch file needs path, old, new")
            path, old, new = entry["path"], entry["old"], entry["new"]
            if not isinstance(path, str) or not _is_relative(path):
                raise RelayError("patch path must be relative without ..")
            if path in seen:
                raise RelayError("patch must not repeat a path: " + path)
            seen.add(path)
            if not isinstance(old, str) or not old:
                raise RelayError("patch old block must be a non-empty string")
            if not isinstance(new, str):
                raise RelayError("patch new block must be a string")
            if not any(_under(path, d) for d in allowed_dirs):
                raise RelayError("patch path outside allowed directories: " + path)
            if any(_under(path, d) for d in protected_dirs):
                raise RelayError("patch touches a protected directory: " + path)
        return patch["files"]

    @staticmethod
    def apply_patch(worktree: str, patch: Any, allowed_dirs: list[str],
                    protected_dirs: list[str]) -> list[str]:
        files = PatchVerifier._check_patch(patch, allowed_dirs, protected_dirs)
        changed: list[str] = []
        for entry in files:
            target = Path(worktree) / entry["path"]
            if not target.is_file():
                raise RelayError("patch target does not exist: " + entry["path"])
            content = target.read_text(encoding="utf-8")
            if content.count(entry["old"]) != 1:
                raise RelayError("patch old block must occur exactly once: "
                                 + entry["path"])
            target.write_text(content.replace(entry["old"], entry["new"]),
                              encoding="utf-8")
            changed.append(entry["path"])
        return changed

    def verify_code_task(self, source_tree: str, patch: Any,
                         command_name: str) -> dict[str, Any]:
        """Copy the tree, apply the patch, run the trusted test command.

        Returns the scoped verdict plus the measured run record. The
        worktree is kept at its recorded path for inspection; the caller
        removes it when it is no longer needed. The command runs inside
        a restricted execution environment with kernel network
        isolation (fresh user+network namespace, no interfaces,
        loopback down), and, in the full tier, a mount namespace
        covering sensitive host paths, with per-process resource limits
        and PID-namespace termination: the run is a fresh PID namespace
        and the kernel kills all descendants when the run's PID 1
        exits, on normal completion and on timeout. The untrusted
        command runs as a non-root uid inside the sandbox (R8), so the
        process-count limit is enforced for it. Refuses with RelayError
        (isolation_violation) when the restricted environment cannot be
        built, when only the degraded tier (no file isolation) is
        available, when the worktree plants a Python startup file
        (sitecustomize.py / usercustomize.py), or when the trusted
        command itself carries an isolation-defeating Python flag.
        """
        spec = self.config.get(command_name)
        source = Path(source_tree)
        if not source.is_dir():
            raise RelayError("source tree does not exist: " + source_tree)
        worktree = tempfile.mkdtemp(prefix="relaypatch-verify-")
        try:
            shutil.copytree(source, worktree, dirs_exist_ok=True,
                            ignore=shutil.ignore_patterns(
                                "__pycache__", ".git", "*.pyc"))
            changed = self.apply_patch(worktree, patch, spec["allowed_dirs"],
                                       spec["protected_dirs"])
            planted = _find_startup_files(worktree)
            if planted:
                raise RelayError(
                    "isolation_violation: startup file in worktree must "
                    "not be present: " + ", ".join(planted))
            run = _run_restricted(spec["argv"], worktree, spec["timeout_seconds"])
        except BaseException:
            shutil.rmtree(worktree, ignore_errors=True)
            raise
        return {"passed": run["exit_code"] == 0 and not run["timed_out"],
                "command": command_name, "changed_files": changed,
                "worktree": worktree, "run": run}
