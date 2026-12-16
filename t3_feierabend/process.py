"""One detached process per installation, with a cooperative stop signal."""

import fcntl
import os
import subprocess
import sys
import time
from pathlib import Path

HOME = Path(os.environ.get("T3CODE_HOME", Path.home() / ".t3")).expanduser().resolve()


class Worker:
    def __init__(self, program):
        self.program = program
        self.lock = program.parent / "worker.lock"
        self.stopping = program.parent / "stop"
        self.log = program.parent / "worker.log"

    def run(self, fn):
        with self.lock.open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return False
            fn()
            return True

    def running(self):
        return not self.run(lambda: None)

    def start(self):
        if self.running():
            return
        self.stopping.unlink(missing_ok=True)
        with self.log.open("a") as log:
            proc = subprocess.Popen(
                [sys.executable, str(self.program), "run"],
                cwd=self.program.parent,
                start_new_session=True,
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=log,
            )
        for _ in range(50):
            time.sleep(0.1)
            if proc.poll() is not None:
                break
            if self.running():
                return
        raise RuntimeError(f"Could not start worker. See {self.log}")

    def stop(self):
        self.stopping.touch()
        for _ in range(80):
            if not self.running():
                return
            time.sleep(0.1)
        raise RuntimeError("Worker is still running")
