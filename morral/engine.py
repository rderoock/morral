"""Run the model with llamafile, on this computer only.

llamafile serves HTTP on a Unix socket in a folder only this user can open, so there is no
network port and Tails' firewall doesn't come into it. Its server mode sandboxes itself: no
outgoing connections, no writing files, no starting programs, and with --confine-reads no
reading outside its own folders. Spoken to with the standard library.
"""

from __future__ import annotations

import http.client
import json
import os
import shutil
import socket
import subprocess
import tempfile
import time
from pathlib import Path

from comun.prompts import ThinkFilter


class EngineError(Exception):
    pass


class UnixHTTPConnection(http.client.HTTPConnection):
    def __init__(self, path: str, timeout: float):
        super().__init__("localhost", timeout=timeout)
        self.path = path

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect(self.path)


def memory_available() -> int:
    """Bytes of memory available, or 0 if unknown."""
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) * 1024
    except OSError:
        pass
    return 0


def noexec(path: Path) -> bool:
    try:
        return bool(os.statvfs(path).f_flag & os.ST_NOEXEC)
    except OSError:
        return False


class Engine:
    def __init__(self, root: Path, config: dict, log=lambda *_: None):
        self.root = Path(root)
        self.config = config
        self.log = log
        self.proc: subprocess.Popen | None = None
        self.socket = ""
        self._private: Path | None = None
        self._ram_copy: Path | None = None
        self._addons: Path | None = None
        self.addons: list[Path] = []      # translation add-ons loaded switched off; a request can switch one on

    @property
    def model(self) -> Path:
        return self.root / "models" / self.config["model"]

    @property
    def program(self) -> Path:
        return self.root / "engine" / self.config["engine"]

    def check(self) -> list[str]:
        """Problems that will stop the model from starting, in plain words (es / en)."""
        out = []
        if not self.program.exists():
            out.append(f"Falta el programa {self.program.name}. / {self.program.name} is missing.")
        if not self.model.exists():
            out.append(f"Falta el modelo {self.model.name}. / The model {self.model.name} is missing.")
        return out

    def low_memory(self) -> bool:
        free = memory_available()
        return bool(free) and self.model.exists() and free < self.model.stat().st_size + 1_000_000_000

    def _runnable(self) -> Path:
        # A USB stick mounted noexec can't run programs; Tails' home folder is in memory and can.
        if not noexec(self.program.parent):
            return self.program
        ram = Path(tempfile.mkdtemp(prefix="morral-"))
        copy = ram / self.program.name
        shutil.copyfile(self.program, copy)
        copy.chmod(0o700)
        self._ram_copy = ram
        return copy

    @property
    def base(self) -> str | None:
        """The Hugging Face model this stick's model was made from: an add-on must have been trained on it."""
        return self.config.get("base")

    def start(self, timeout: float = 300, addons: dict[str, bytes] | None = None) -> None:
        """Start the model. `addons` (name -> GGUF bytes) are written to a private folder in memory and
        loaded switched off."""
        if addons:
            self._addons = Path(tempfile.mkdtemp(prefix="morral-addons-"))     # mode 0700: this user only
            for name, data in addons.items():
                path = self._addons / f"{len(self.addons)}.gguf"
                fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                with os.fdopen(fd, "wb") as f:
                    f.write(data)
                self.addons.append(path)
        problems = self.check()
        if problems:
            raise EngineError(" ".join(problems))
        self._private = Path(tempfile.mkdtemp(prefix="morral-sock-"))   # mode 0700: this user only
        self.socket = str(self._private / "llamafile.sock")
        threads = str(max(1, (os.cpu_count() or 2) - 1))
        # `sh` runs llamafile even where its file isn't marked executable.
        cmd = ["sh", str(self._runnable()), "--server", "--confine-reads", "-m", str(self.model),
               "--host", self.socket, "-c", str(self.config.get("context", 8192)), "-t", threads,
               *self.config.get("args", [])]
        if self.addons:
            cmd += ["--lora-scaled", ",".join(f"{p}:0.0" for p in self.addons)]
        self.log("starting: " + " ".join(cmd))
        self.proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                     stderr=subprocess.PIPE, start_new_session=True)
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if self.proc.poll() is not None:
                err = self.proc.stderr.read().decode(errors="replace")[-800:] if self.proc.stderr else ""
                raise EngineError(f"El modelo no arrancó. / The model did not start.\n{err}")
            if self.healthy():
                return
            time.sleep(0.5)
        self.stop()
        raise EngineError("El modelo tardó demasiado en cargar. / The model took too long to load.")

    def _request(self, method: str, path: str, body: bytes | None = None, timeout: float = 600):
        conn = UnixHTTPConnection(self.socket, timeout)
        conn.request(method, path, body=body, headers={"Content-Type": "application/json"} if body else {})
        return conn.getresponse()

    def healthy(self) -> bool:
        try:
            return self._request("GET", "/health", timeout=2).status == 200
        except OSError:
            return False

    def chat(self, system: str, user: str, max_tokens: int = 1500, temperature: float = 0.3, stop=None,
             addon: int | None = None):
        """Stream the reply, piece by piece. `stop()` returning True ends it early. `addon` is the position
        of a loaded translation add-on to switch on for this request alone."""
        if self.config.get("no_think"):
            system += " /no_think"
        request = {
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "temperature": temperature, "max_tokens": max_tokens, "stream": True,
        }
        if addon is not None and 0 <= addon < len(self.addons):
            request["lora"] = [{"id": addon, "scale": 1.0}]
        body = json.dumps(request).encode()
        resp = self._request("POST", "/v1/chat/completions", body)
        if resp.status != 200:
            raise EngineError(f"El modelo respondió con un error {resp.status}. / The model answered {resp.status}.")
        think = ThinkFilter()
        with resp:
            for raw in resp:
                if stop and stop():
                    break
                line = raw.decode("utf-8", errors="replace").strip()
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                delta = json.loads(data)["choices"][0].get("delta", {}).get("content") or ""
                piece = think.feed(delta)
                if piece:
                    yield piece

    def stop(self) -> None:
        if self.proc and self.proc.poll() is None:
            try:
                os.killpg(self.proc.pid, 15)
                self.proc.wait(timeout=10)
            except (ProcessLookupError, subprocess.TimeoutExpired):
                try:
                    os.killpg(self.proc.pid, 9)
                except ProcessLookupError:
                    pass
        self.proc = None
        if self._private:
            shutil.rmtree(self._private, ignore_errors=True)
            self._private = None
        if self._ram_copy:
            shutil.rmtree(self._ram_copy, ignore_errors=True)
            self._ram_copy = None
        if self._addons:
            shutil.rmtree(self._addons, ignore_errors=True)
            self._addons, self.addons = None, []
