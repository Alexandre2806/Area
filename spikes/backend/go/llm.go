package main

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"net/http"
	"os"
	"strings"
	"time"
)

// La consigne envoyée au modèle, suivie du texte à résumer.
const prompt = "Résume ce texte en une phrase, en français :\n\n"

// Le « contrat » d'un fournisseur de modèle : un nom et Summarize(texte) -> résumé.
// La route /summarize ne connaît que ce contrat, donc on change de modèle sans la toucher.
type llmProvider interface {
	Name() string
	Summarize(ctx context.Context, text string) (string, error)
}

// fakeProvider renvoie toujours la même sortie pour la même entrée : tests et démos sans modèle.
type fakeProvider struct{}

func (fakeProvider) Name() string { return "fake" }

// Découpe le texte en mots, garde les 12 premiers et ajoute « … » s'il en reste.
func (fakeProvider) Summarize(_ context.Context, text string) (string, error) {
	words := strings.Fields(text)
	if len(words) <= 12 {
		return strings.Join(words, " "), nil
	}
	return strings.Join(words[:12], " ") + "…", nil
}

// ollamaProvider appelle l'API REST d'Ollama avec net/http (voir SPIKE.md pour le client officiel).
type ollamaProvider struct {
	host, model string
	client      *http.Client
}

func (ollamaProvider) Name() string { return "ollama" }

// Envoie une requête POST /api/generate à Ollama avec le modèle et la consigne,
// vérifie que la réponse est 200, lit le champ "response" et renvoie le texte.
// ctx permet d'annuler l'appel si le client HTTP se déconnecte.
func (p ollamaProvider) Summarize(ctx context.Context, text string) (string, error) {
	body, _ := json.Marshal(map[string]any{"model": p.model, "prompt": prompt + text, "stream": false})
	req, err := http.NewRequestWithContext(ctx, http.MethodPost, p.host+"/api/generate", bytes.NewReader(body))
	if err != nil {
		return "", err
	}
	req.Header.Set("Content-Type", "application/json")
	res, err := p.client.Do(req)
	if err != nil {
		return "", err
	}
	defer res.Body.Close()
	if res.StatusCode != http.StatusOK {
		return "", fmt.Errorf("ollama: status %d", res.StatusCode)
	}
	var out struct {
		Response string `json:"response"`
	}
	if err := json.NewDecoder(res.Body).Decode(&out); err != nil {
		return "", err
	}
	return strings.TrimSpace(out.Response), nil
}

// Lit une variable d'environnement, ou renvoie la valeur par défaut si elle est vide.
func getenv(key, fallback string) string {
	if v := os.Getenv(key); v != "" {
		return v
	}
	return fallback
}

// Choisit le fournisseur selon LLM_PROVIDER : « ollama » pour le vrai modèle
// (30 s maximum par appel), sinon la version déterministe.
func providerFromEnv() llmProvider {
	if os.Getenv("LLM_PROVIDER") == "ollama" {
		return ollamaProvider{
			host:   getenv("OLLAMA_HOST", "http://127.0.0.1:11434"),
			model:  getenv("OLLAMA_MODEL", "llama3.2"),
			client: &http.Client{Timeout: 30 * time.Second},
		}
	}
	return fakeProvider{}
}
