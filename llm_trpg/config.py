from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import tomllib


@dataclass
class OpenAIConfig:
    host: str = "127.0.0.1"
    port: int = 8000
    base_url: str = "http://127.0.0.1:8000/v1"
    model: str | None = None
    api_key: str | None = None
    timeout: float = 60.0
    temperature: float = 0.7


@dataclass
class GameConfig:
    rules_csv: Path = Path("kyukyu_kosha_en_jp_by_section.csv")
    save_dir: Path = Path("saves")
    prompts_dir: Path = Path("prompts")
    language: str = "en"
    rating: str = "scary-pg"
    safety_filter: bool = True
    auto_save: bool = True


@dataclass
class AppConfig:
    openai: OpenAIConfig
    game: GameConfig


def load_config(path: str | Path | None) -> AppConfig:
    data = _read_toml(path)
    openai_data = data.get("openai", {})
    game_data = data.get("game", {})

    host = str(openai_data.get("host", "127.0.0.1"))
    port = int(openai_data.get("port", 8000))
    base_url = str(openai_data.get("base_url", f"http://{host}:{port}/v1")).rstrip("/")

    openai = OpenAIConfig(
        host=host,
        port=port,
        base_url=base_url,
        model=openai_data.get("model"),
        api_key=openai_data.get("api_key"),
        timeout=float(openai_data.get("timeout", 60.0)),
        temperature=float(openai_data.get("temperature", 0.7)),
    )
    game = GameConfig(
        rules_csv=Path(game_data.get("rules_csv", "kyukyu_kosha_en_jp_by_section.csv")),
        save_dir=Path(game_data.get("save_dir", "saves")),
        prompts_dir=Path(game_data.get("prompts_dir", "prompts")),
        language=str(game_data.get("language", "en")),
        rating=str(game_data.get("rating", "scary-pg")),
        safety_filter=bool(game_data.get("safety_filter", True)),
        auto_save=bool(game_data.get("auto_save", True)),
    )
    return AppConfig(openai=openai, game=game)


def _read_toml(path: str | Path | None) -> dict:
    if path is None:
        return {}

    config_path = Path(path)
    if not config_path.exists():
        raise FileNotFoundError(config_path)
    with config_path.open("rb") as handle:
        payload = tomllib.load(handle)
    if not isinstance(payload, dict):
        raise ValueError(f"Config file {config_path} did not contain a TOML table")
    return payload
