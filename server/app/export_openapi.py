import json
from pathlib import Path

from app.main import app

CONTRACT_PATH = Path(__file__).resolve().parents[2] / "docs" / "api" / "openapi.json"


def contract_text() -> str:
    return json.dumps(app.openapi(), indent=2, ensure_ascii=False) + "\n"


if __name__ == "__main__":
    CONTRACT_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONTRACT_PATH.write_text(contract_text(), encoding="utf-8", newline="\n")
    print(f"Contrat écrit dans {CONTRACT_PATH}")
