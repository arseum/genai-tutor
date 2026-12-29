from pathlib import Path

from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseModel):
    provider: str = "ollama"
    model: str = "qwen3:8b"
    embedding_model: str = "nomic-embed-text"
    ollama_url: str = "http://localhost:11434"
    request_timeout: int = 120
    max_tokens: int = Field(default=800, ge=1)
    max_steps: int = Field(default=12, ge=1)
    max_retries: int = Field(default=2, ge=0)
    max_failures: int = Field(default=3, ge=1)
    max_answer_chars: int = Field(default=4000, ge=1)
    diagnostic_count: int = Field(default=3, ge=0)
    lesson_sections: int = Field(default=2, ge=1)
    generate_exercises: bool = True
    sandbox_timeout: int = 5
    mastery_threshold: float = Field(default=0.7, gt=0.5, lt=1)
    data_dir: Path = ROOT / "data"
    profiles_dir: Path = ROOT / "data" / "profiles"
    checkpoint_path: Path = ROOT / "data" / "checkpoints.sqlite"
    traces_dir: Path = ROOT / "traces"
