import sqlite3
from datetime import datetime

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

from .config import Settings
from .graph import Services, build_graph, new_state
from .profile import clean_name
from .provider import make_provider
from .tracer import Tracer

MAX_NODES_PER_TURN = 25


class TutorSession:
    def __init__(self, settings=None, provider=None):
        self.settings = settings or Settings()
        self.services = Services(self.settings, provider or make_provider(self.settings), Tracer())
        self.settings.checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(self.settings.checkpoint_path, check_same_thread=False)
        self.graph = build_graph(self.services, SqliteSaver(self.connection))
        self.config = None

    def start(self, learner_name):
        name = clean_name(learner_name)
        self.config = {"configurable": {"thread_id": name}, "recursion_limit": MAX_NODES_PER_TURN}
        snapshot = self.graph.get_state(self.config)
        if snapshot.next:
            self.open_trace(snapshot.values["session_id"])
            self.services.tracer.log("session", "resume")
            if not snapshot.interrupts:
                self.graph.invoke(None, self.config)
        else:
            session_id = f"{name}-{datetime.now():%Y%m%d-%H%M%S-%f}"
            self.open_trace(session_id)
            self.services.tracer.log("session", "start", settings=self.settings.model_dump(mode="json", exclude={"data_dir", "profiles_dir", "checkpoint_path", "traces_dir"}))
            profile = self.services.store.load(name)
            self.graph.invoke(new_state(session_id, profile, self.services), self.config)
        return self.result()

    def answer(self, text):
        if self.config is None:
            raise RuntimeError("Appelle start avant answer.")
        if not self.graph.get_state(self.config).interrupts:
            raise RuntimeError("Aucun exercice en attente : appelle start pour continuer.")
        self.graph.invoke(Command(resume=text), self.config)
        return self.result()

    def result(self):
        snapshot = self.graph.get_state(self.config)
        state = snapshot.values
        exercise = {key: value for key, value in state["exercise"].items() if key != "solution"}
        return {
            "type": state["message_type"],
            "text": state["message"],
            "finished": not snapshot.next,
            "exercise": exercise or None,
            "profile": state["profile"],
            "trace": list(self.services.tracer.events),
        }

    def open_trace(self, session_id):
        self.services.tracer = Tracer(self.settings.traces_dir / f"{session_id}.jsonl")

    def close(self):
        self.connection.close()
