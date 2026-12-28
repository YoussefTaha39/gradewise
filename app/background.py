"""Do slow work with a model in one background thread, so that no page has to wait."""

import logging
from queue import Queue
from threading import Lock, Thread

from flask import Flask

log = logging.getLogger(__name__)


class BackgroundDesk:
    """Holds a waiting line of IDs, the model and the last problem. Subclasses say what to do."""

    name = "background"
    missing_message = ""
    problem_message = ""

    def __init__(self, app: Flask, model=None, in_background: bool = True):
        self.app, self.model, self.in_background = app, model, in_background
        self.waiting: Queue[int] = Queue()
        self.listed: set[int] = set()  # IDs that are waiting or being worked on
        self.problem = ""
        self.lock = Lock()
        self.thread: Thread | None = None

    def handle(self, number: int) -> None:
        """Do the work for one ID, inside an app context."""
        raise NotImplementedError

    def failed(self, number: int) -> None:
        """Clean up after a problem, inside a new app context."""

    def load_model(self):
        raise NotImplementedError

    def load(self):
        """Load the model when it is needed for the first time."""
        if self.model is None:
            self.model = self.load_model()
        return self.model

    def add(self, numbers) -> None:
        """Put IDs in the waiting line. Call this after the database commit."""
        with self.lock:
            new = [n for n in dict.fromkeys(numbers) if n not in self.listed]
            self.listed.update(new)
            if self.in_background and new and self.thread is None:
                self.thread = Thread(target=self.work, name=self.name, daemon=True)
                self.thread.start()
        for number in new:
            if self.in_background:
                self.waiting.put(number)
            else:
                self.handle_safely(number)

    def work(self) -> None:
        while True:
            self.handle_safely(self.waiting.get())

    def handle_safely(self, number: int) -> None:
        """One problem must not stop the work that comes after it."""
        try:
            with self.app.app_context():
                self.handle(number)
            self.problem = ""
        except Exception as error:
            log.exception("%s failed for %s", self.name, number)
            missing = isinstance(error, FileNotFoundError)
            self.problem = self.missing_message if missing else self.problem_message
            try:
                with self.app.app_context():
                    self.failed(number)
            except Exception:
                log.exception("%s could not clean up after %s", self.name, number)
        finally:
            with self.lock:
                self.listed.discard(number)
