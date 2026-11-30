"""Fournisseurs de modèle pour /summarize : une version déterministe et Ollama (SDK officiel)."""
import os
from typing import Protocol

import ollama

# La consigne envoyée au modèle, suivie du texte à résumer.
PROMPT = "Résume ce texte en une phrase, en français :\n\n"


# Le « contrat » qu'un fournisseur de modèle doit respecter : un nom et une
# méthode summarize(texte) -> résumé. La route /summarize ne connaît que ce
# contrat, donc on peut changer de modèle sans toucher à la route.
class LLMProvider(Protocol):
    name: str

    def summarize(self, text: str) -> str: ...


# Faux modèle : renvoie les 12 premiers mots du texte (avec « … » s'il y en a
# plus). Même entrée, même sortie : les tests sont reproductibles et n'ont
# besoin ni d'internet ni d'un vrai modèle.
class FakeProvider:
    """Toujours la même sortie pour la même entrée : tests et démos sans modèle."""

    name = "fake"

    # Découpe le texte en mots, garde les 12 premiers et ajoute « … » s'il en reste.
    def summarize(self, text: str) -> str:
        words = text.split()
        return " ".join(words[:12]) + ("…" if len(words) > 12 else "")


# Vrai modèle, via Ollama (un serveur de modèles qui tourne en local).
# L'adresse et le modèle se règlent avec OLLAMA_HOST et OLLAMA_MODEL.
class OllamaProvider:
    name = "ollama"

    # Crée le client Ollama officiel, avec 30 s maximum par appel.
    def __init__(self) -> None:
        self.client = ollama.Client(host=os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434"), timeout=30)
        self.model = os.getenv("OLLAMA_MODEL", "llama3.2")

    # Envoie la consigne + le texte au modèle et renvoie sa réponse, sans les espaces autour.
    def summarize(self, text: str) -> str:
        return self.client.generate(model=self.model, prompt=PROMPT + text)["response"].strip()


# Choisit le fournisseur selon la variable d'environnement LLM_PROVIDER :
# « ollama » pour le vrai modèle, sinon la version déterministe.
def provider_from_env() -> LLMProvider:
    return OllamaProvider() if os.getenv("LLM_PROVIDER") == "ollama" else FakeProvider()
