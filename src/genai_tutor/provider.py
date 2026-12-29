import json
from urllib.request import Request, urlopen

from pydantic import BaseModel, ValidationError

from .config import Settings


class ProviderError(Exception):
    pass


class MockProvider:
    def __init__(self, answers=None):
        self.answers = list(answers or [])
        self.calls = []

    def generate(self, system_prompt, user_prompt):
        self.calls.append(user_prompt)
        if self.answers:
            return self.answers.pop(0)
        return "Réponse simulée."

    def generate_json(self, system_prompt, user_prompt, schema):
        self.calls.append(user_prompt)
        if not self.answers:
            raise ProviderError("MockProvider n'a plus de réponse")
        try:
            return schema.model_validate(self.answers.pop(0))
        except ValidationError as error:
            raise ProviderError(f"Sortie JSON invalide : {error}") from error

    def embed(self, texts):
        raise ProviderError("MockProvider ne calcule pas d'embeddings")


class OllamaProvider:
    def __init__(self, settings: Settings):
        self.model = settings.model
        self.embedding_model = settings.embedding_model
        self.url = settings.ollama_url
        self.timeout = settings.request_timeout
        self.max_tokens = settings.max_tokens
        self.max_retries = settings.max_retries

    def call(self, system_prompt, user_prompt, response_format=None):
        body = {
            "model": self.model,
            "stream": False,
            "think": False,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "options": {"temperature": 0.2, "num_predict": self.max_tokens},
        }
        if response_format is not None:
            body["format"] = response_format
        payload = self.post("/api/chat", body)
        return payload["message"]["content"].strip()

    def embed(self, texts):
        payload = self.post("/api/embed", {"model": self.embedding_model, "input": texts})
        return payload["embeddings"]

    def post(self, path, body):
        request = Request(
            self.url + path,
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except OSError as error:
            raise ProviderError(f"Ollama injoignable : {error}") from error

    def generate(self, system_prompt, user_prompt):
        return self.call(system_prompt, user_prompt)

    def generate_json(self, system_prompt, user_prompt, schema: type[BaseModel]):
        last_error = None
        for _ in range(self.max_retries + 1):
            text = self.call(system_prompt, user_prompt, schema.model_json_schema())
            try:
                return schema.model_validate_json(text)
            except ValidationError as error:
                last_error = error
        raise ProviderError(f"Sortie JSON invalide après {self.max_retries + 1} essais : {last_error}")


def make_provider(settings: Settings):
    if settings.provider == "mock":
        return MockProvider()
    if settings.provider == "ollama":
        return OllamaProvider(settings)
    raise ValueError(f"Provider inconnu : {settings.provider}")
