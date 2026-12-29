import json
import time
from pathlib import Path


class Tracer:
    def __init__(self, path: Path | None = None):
        self.path = path
        self.events = []
        self.start = time.time()
        if path is not None:
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.exists():
                self.reload()

    def reload(self):
        lines = self.path.read_text(encoding="utf-8").splitlines()
        self.events = [json.loads(line) for line in lines]
        if self.events:
            self.start -= self.events[-1]["t"]

    def log(self, node, event, **details):
        entry = {
            "t": round(time.time() - self.start, 3),
            "node": node,
            "event": event,
            **details,
        }
        self.events.append(entry)
        if self.path is not None:
            with open(self.path, "a", encoding="utf-8") as file:
                file.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")
        return entry
