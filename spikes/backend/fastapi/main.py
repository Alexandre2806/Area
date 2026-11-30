"""Spike FastAPI : /ping, port lu dans l'environnement, OpenAPI, validation, appel à un modèle."""
import os

import uvicorn
from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from llm import LLMProvider, provider_from_env

# L'application. FastAPI génère tout seul la description OpenAPI (/openapi.json)
# et la page Swagger (/docs) à partir des routes et des modèles déclarés plus bas.
app = FastAPI(title="AREA spike", version="0.1.0")


# Un nœud du workflow : un service (ex. "discord") et une de ses actions
# (ex. "send_message"). Field(min_length=1) interdit le texte vide.
class Node(BaseModel):
    service: str = Field(min_length=1)
    action: str = Field(min_length=1)


# La forme attendue d'un workflow : un nom de 1 à 100 caractères, un seul
# déclencheur et au moins une réaction. Si le JSON reçu ne respecte pas ce
# modèle, FastAPI le refuse avant même d'appeler la route.
class Workflow(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    trigger: Node
    reactions: list[Node] = Field(min_length=1)


# Appelée automatiquement quand un corps de requête ne respecte pas son modèle.
# Par défaut FastAPI répond 422 ; ici on répond 400 avec un format clair :
# {"error": "...", "details": [{"field": "reactions", "message": "..."}]}.
# Le nom de l'erreur dépend de la route : invalid_workflow ou invalid_request.
@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    errors = [{"field": ".".join(str(p) for p in e["loc"][1:]), "message": e["msg"]} for e in exc.errors()]
    error = "invalid_workflow" if request.url.path.startswith("/workflows") else "invalid_request"
    return JSONResponse(status_code=400, content={"error": error, "details": errors})


# GET /ping : répond {"status": "ok"} pour montrer que le serveur tourne.
@app.get("/ping")
def ping() -> dict:
    return {"status": "ok"}


# POST /workflows : reçoit un workflow en JSON. Si on arrive ici, il a déjà été
# validé par le modèle Workflow. Le spike n'enregistre et n'exécute rien :
# il renvoie le workflow tel quel avec le code 201 (créé).
@app.post("/workflows", status_code=201)
def create_workflow(workflow: Workflow) -> Workflow:
    return workflow


# Ce que /summarize attend : un texte de 1 à 5000 caractères.
class SummarizeIn(BaseModel):
    text: str = Field(min_length=1, max_length=5000)


# Ce que /summarize renvoie : le résumé et le fournisseur qui l'a produit.
class SummarizeOut(BaseModel):
    summary: str
    provider: str


# Donne le fournisseur de modèle à utiliser (version déterministe ou Ollama).
# Passer par une fonction permet aux tests de la remplacer par un faux
# fournisseur (app.dependency_overrides), sans toucher à la route.
def get_provider() -> LLMProvider:
    return provider_from_env()


# POST /summarize : envoie le texte au modèle et renvoie son résumé.
# Depends(get_provider) demande à FastAPI d'appeler get_provider() et de
# passer le résultat dans « provider ». Si le modèle plante ou ne répond pas,
# on renvoie 502 {"error": "llm_unavailable"} au lieu de faire planter le serveur.
@app.post("/summarize", response_model=SummarizeOut, responses={502: {"description": "Model unavailable"}})
def summarize(body: SummarizeIn, provider: LLMProvider = Depends(get_provider)):
    try:
        summary = provider.summarize(body.text)
    except Exception:
        return JSONResponse(status_code=502, content={"error": "llm_unavailable"})
    return SummarizeOut(summary=summary, provider=provider.name)


# Lancement avec « python main.py » : écoute sur toutes les interfaces,
# sur le port lu dans la variable d'environnement PORT (8080 par défaut).
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8080")))
