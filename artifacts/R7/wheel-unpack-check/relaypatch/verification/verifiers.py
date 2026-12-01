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
  fresh user+network namespace (``unshare -U -r -n``) with no network
  interfaces at all (loopback down), so no process inside — Python or
  native, however it was spawned — can reach any network; a mount
  namespace that covers sensitive host paths (user homes, host
  credentials) with empty filesystems; per-process resource limits
  (CPU, address space, process count, open files); and PID-namespace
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
isolation, not a complete OS sandbox: there is no seccomp, no cgroup,
and the mount cover reaches only the listed sensitive paths (files
elsewhere, including other files under /tmp outside the worktree,
stay visible). On a non-root host where the user-namespace mapping is
refused, only a degraded tier is available (network isolation without
the mount cover) — and that tier is refused outright: when
filesystem.mode == "none" the run is never executed, because there
is no file isolation for the untrusted patch. See _run_restricted.

A verification pass is a scoped verdict about the contract's stated
postcondition. It is not a claim about facts, intent, or safety.
"""
from __future__ import annotations

import os
import resource
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from ..canonical import RelayError, canonical, identifier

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
# Two tiers are probed in order. `-U -r -m -n` maps the invoking user
# to root inside the new user namespace, so mounts work and the
# worktree stays accessible: this is the full tier. On this VM,
# unprivileged users cannot write uid_map
# (apparmor_restrict_unprivileged_userns=1), so `-U -r` fails for them
# and the probe falls back to plain `-U -n`: the degraded tier. The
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
# when the `-r` mapping itself is refused; any other failure of the
# full tier (e.g. a mount that will not work) refuses the run outright
# instead of silently degrading.
#
# Resource limits are set in the forked child (preexec_fn, inherited
# across exec/fork) and bound each process of the run: CPU 120 s
# (SIGXCPU, then SIGKILL), address space 2 GiB (allocations fail),
# at most 256 processes for the invoking uid (counted host-wide by the
# kernel, so the effective headroom is the limit minus the host's
# current count for that uid), and 256 open files. The values are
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
# bwrap was measured as an alternative and rejected: on this VM it
# fails at loopback setup ("Failed RTM_NEWADDR: No child processes")
# before running anything, while unshare works.
#
# This is a restricted execution environment with kernel network
# isolation, not a complete OS sandbox: no seccomp, no cgroups, and the
# mount cover reaches only the listed paths.
_SANDBOX_PREFIX_CANDIDATES: tuple[tuple[str, ...], ...] = (
    ("unshare", "-U", "-r", "-m", "-n", "-p", "-f"),
    ("unshare", "-U", "-n", "-p", "-f"),
)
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
    # Deliberately NOT covered: /usr (the interpreter), /tmp (the
    # worktree lives there), /proc and /sys (namespace bookkeeping),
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


# Launcher run inside the namespaces, before the trusted command. A
# Python script (run as `python3 -S launcher.py`, so it never imports
# the sitecustomize blocker): it calls mount(2) through ctypes, so it
# needs no `mount`/`sh` binary for the covers — which matters because
# the launcher runs under the run's own RLIMIT_NPROC, and a shell
# launcher that forks for `mount` cannot even start when the process
# cap is already reached (verified live: `sh` reports "Cannot fork" at
# NPROC=16 while the host already has that many root processes).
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
_LAUNCHER_SOURCE = '''"""RelayPatch R5 sandbox launcher (inside the namespaces)."""
import ctypes
import os
import sys

_MS_NOSUID = 2
_MS_NODEV = 4
_MS_NOEXEC = 8
_MS_BIND = 4096
_MS_REC = 16384
_MS_PRIVATE = 262144
_libc = ctypes.CDLL(None, use_errno=True)


def _mount(source, target, fstype, flags):
    src = source.encode() if source is not None else None
    tgt = target.encode()
    fs = fstype.encode() if fstype is not None else None
    if _libc.mount(src, tgt, fs, flags, b"") != 0:
        err = ctypes.get_errno()
        raise OSError(err, "mount %s: %s" % (target, os.strerror(err)))


def _fail(msg):
    print("relaypatch-sandbox-setup-failed: %s" % msg, file=sys.stderr)
    sys.exit(125)


def _main():
    args = sys.argv[1:]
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
        try:
            os.execvpe(cmd[0], cmd, os.environ)
        except OSError as exc:
            print("relaypatch-sandbox-launcher: cannot exec %s: %s"
                  % (cmd[0], exc), file=sys.stderr)
            os._exit(127)
    cmd_status = None
    while cmd_status is None:
        try:
            pid, status = os.waitpid(-1, 0)
        except InterruptedError:
            continue
        except ChildProcessError:
            break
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


def _restricted_preexec() -> None:
    """Run in the forked child, before exec of `unshare`.

    New session (so the run starts as one process group, killable as a
    unit — a descendant may still leave the group with setsid; the run's
    PID namespace is the guarantee that nothing outlives the run),
    plus the four resource limits, inherited across exec/fork.
    Each limit is clamped to the host's hard limit when that is lower
    (lowering never needs privilege; raising would). A limit set to
    None is not applied (test seam for the mutation check).
    """
    os.setsid()
    for rlimit, value in (
            (resource.RLIMIT_CPU, _RLIMIT_CPU_SECONDS),
            (resource.RLIMIT_AS, _RLIMIT_AS_BYTES),
            (resource.RLIMIT_NPROC, _RLIMIT_NPROC),
            (resource.RLIMIT_NOFILE, _RLIMIT_NOFILE)):
        if value is None:
            continue
        _soft, hard = resource.getrlimit(rlimit)
        if hard != resource.RLIM_INFINITY and value > hard:
            value = hard
        resource.setrlimit(rlimit, (value, value))


def _probe_sandbox_prefix() -> list[str] | None:
    """Return the first unshare prefix that really sandboxes, else None.

    The full tier (``-U -r -m -n``) counts only if a process run under
    it, with the launcher covering a scratch directory plus the real
    cover targets, can neither see a secret file inside the cover nor
    lose the ability to write a marker outside it — and the interpreter
    itself still runs, which proves the covers do not hide it.
    Namespace creation alone is not enough. If the full tier fails
    because the ``-r`` mapping is refused (uid_map), the degraded tier
    (``-U -n``, network only) is tried. Any other failure of the full
    tier refuses the run outright instead of silently degrading: on a
    host where the mapping works, the mount cover is part of the
    contract. Probed once per process; the result (prefix, file mode,
    covers) is cached. The degraded tier is detected here so the
    failure is diagnosable, but _run_restricted refuses to execute in
    it (filesystem.mode == "none"): detection is not permission to run.
    """
    global _SANDBOX_FILE_MODE, _SANDBOX_COVERS
    if shutil.which("unshare") is None:
        _SANDBOX_FILE_MODE, _SANDBOX_COVERS = "none", []
        return None
    covers = _file_cover_targets()
    python = _sandbox_python()
    for candidate in _SANDBOX_PREFIX_CANDIDATES:
        full_tier = "-m" in candidate
        probe_dir = tempfile.mkdtemp(prefix="relaypatch-sandbox-probe-")
        try:
            cover = Path(probe_dir, "cover")
            cover.mkdir()
            secret = Path(cover, "secret")
            secret.write_text("probe-secret", encoding="utf-8")
            marker = Path(probe_dir, "marker")
            launcher = Path(probe_dir, "launcher.py")
            launcher.write_text(_LAUNCHER_SOURCE, encoding="utf-8")
            netns_file = Path(probe_dir, "netns")
            probe_env = dict(os.environ)
            probe_env["RELAYPATCH_NETNS_FILE"] = str(netns_file)
            probe_env["RELAYPATCH_BLOCKER_DIR"] = ""
            run_covers = [str(cover), *covers] if full_tier else []
            proc = subprocess.run(
                [*candidate, "--", python, "-S", str(launcher),
                 *run_covers, "--",
                 python, "-c", _SANDBOX_PROBE_CODE,
                 str(secret) if full_tier else "", str(marker)],
                capture_output=True, text=True, timeout=30, env=probe_env)
            if proc.returncode == 0 and marker.is_file() \
                    and marker.read_text(encoding="utf-8") == "sandbox-ok" \
                    and (not full_tier or "SECRET_HIDDEN" in proc.stdout):
                if full_tier:
                    _SANDBOX_FILE_MODE = "mount_cover"
                    _SANDBOX_COVERS = list(covers)
                else:
                    _SANDBOX_FILE_MODE = "none"
                    _SANDBOX_COVERS = []
                return list(candidate)
            if full_tier and "uid_map" in proc.stderr:
                continue
            _SANDBOX_FILE_MODE, _SANDBOX_COVERS = "none", []
            return None
        except (OSError, subprocess.SubprocessError):
            if full_tier:
                _SANDBOX_FILE_MODE, _SANDBOX_COVERS = "none", []
                return None
            continue
        finally:
            shutil.rmtree(probe_dir, ignore_errors=True)
    _SANDBOX_FILE_MODE, _SANDBOX_COVERS = "none", []
    return None


def _get_sandbox_prefix() -> list[str] | None:
    global _SANDBOX_PREFIX
    if _SANDBOX_PREFIX is _UNSET:
        _SANDBOX_PREFIX = _probe_sandbox_prefix()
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


def _read_netns_id(netns_file: str, pid: int | None) -> str | None:
    """Network-namespace id of the run, for the straggler sweep.

    Read from the file the launcher writes first: the launcher runs
    inside the new namespaces and records the id before exec'ing the
    command, so the file is authoritative and has no race with the
    child's exec. (Reading /proc/<pid>/ns/net right after Popen is
    racy: the child may not have exec'd `unshare` yet, and the read
    then returns the host's namespace — which must never be swept.)
    The /proc fallback is only used once the command has been running
    or finished, when the child has certainly exec'd. An id equal to
    this process's own namespace is never trusted: it is refused.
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

    The killpg SIGKILL hits the unshare parent, the launcher (PID 1)
    and the command's process group; the launcher's death as PID 1
    makes the kernel SIGKILL every remaining process in the PID
    namespace, including setsid/nested-netns escapees. Returns the
    number of stragglers the namespace sweep killed (the group kill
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
    unshare process's return code.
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


def _run_restricted(argv: list[str], cwd: str, timeout_seconds: int) -> dict[str, Any]:
    """Run one trusted command in a scrubbed environment.

    Proxy and credential-shaped variables are dropped; a
    RELAYPATCH_NO_NETWORK marker is set; the whole command runs inside
    a restricted execution environment with kernel network isolation —
    a fresh user+network namespace (see _probe_sandbox_prefix), and, in
    the full tier, a mount namespace covering sensitive host paths
    (see _file_cover_targets). For Python commands a sitecustomize
    additionally blocks socket creation at startup and transitively
    for descendant Python processes (see _SOCKET_BLOCKER); that layer
    is defense in depth, the namespaces are the enforcement. Every
    process of the run is bound by resource limits (CPU, address
    space, process count, open files; see _restricted_preexec). The
    run is one process group in a new session inside a fresh PID
    namespace, so a timeout kills every process in the run's PID
    namespace (killpg, then the
    launcher's exit as PID 1 makes the kernel SIGKILL every remaining
    process in the namespace, including setsid escapees and
    nested-netns descendants), and a normal completion does the same
    when the launcher exits after the command; a namespace sweep then
    kills anything left as a backup. If the restricted environment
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
    run_dir = tempfile.mkdtemp(prefix="relaypatch-sandbox-")
    try:
        launcher = Path(run_dir, "launcher.py")
        launcher.write_text(_LAUNCHER_SOURCE, encoding="utf-8")
        netns_file = Path(run_dir, "netns")
        env["RELAYPATCH_NETNS_FILE"] = str(netns_file)
        status_file = Path(run_dir, "cmd_status")
        env["RELAYPATCH_CMD_STATUS_FILE"] = str(status_file)
        if _is_python_command(argv):
            flag = _has_isolation_defeating_flag(argv)
            if flag is not None:
                raise RelayError(
                    "isolation_violation: python flag " + flag +
                    " skips the network blocker; refusing to run unisolated")
            Path(run_dir, "sitecustomize.py").write_text(
                _SOCKET_BLOCKER, encoding="utf-8")
            # The launcher (not this process) prepends the blocker
            # directory to PYTHONPATH for the command: the launcher
            # itself runs with -S and must not load the blocker.
            env["RELAYPATCH_BLOCKER_DIR"] = run_dir
            network = "blocked_for_python"
        else:
            env["RELAYPATCH_BLOCKER_DIR"] = ""
        run_argv = [*sandbox, "--", _sandbox_python(), "-S", str(launcher),
                    *covers, "--", *argv]
        try:
            proc = subprocess.Popen(
                run_argv, cwd=cwd, env=env, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, text=True,
                preexec_fn=_restricted_preexec)
        except Exception as exc:
            raise RelayError(
                "isolation_violation: sandbox setup failed: " + str(exc)) from exc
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
        shutil.rmtree(run_dir, ignore_errors=True)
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
        exits, on normal completion and on timeout. Refuses with RelayError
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
