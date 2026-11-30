package main

import (
	"context"
	"encoding/json"
	"errors"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
)

// Envoie une requête au routeur avec le fournisseur donné, sans lancer de vrai
// serveur, et renvoie la réponse enregistrée (code + corps).
func doWith(t *testing.T, llm llmProvider, method, path, body string) *httptest.ResponseRecorder {
	t.Helper()
	req := httptest.NewRequest(method, path, strings.NewReader(body))
	rec := httptest.NewRecorder()
	newMux(llm).ServeHTTP(rec, req)
	return rec
}

// Pareil que doWith, avec le faux modèle déterministe.
func do(t *testing.T, method, path, body string) *httptest.ResponseRecorder {
	t.Helper()
	return doWith(t, fakeProvider{}, method, path, body)
}

// /ping répond 200 et {"status":"ok"}.
func TestPing(t *testing.T) {
	rec := do(t, http.MethodGet, "/ping", "")
	if rec.Code != http.StatusOK || strings.TrimSpace(rec.Body.String()) != `{"status":"ok"}` {
		t.Fatalf("got %d %s", rec.Code, rec.Body.String())
	}
}

// Un workflow complet (1 déclencheur, 1 réaction) est accepté avec 201.
func TestValidWorkflow(t *testing.T) {
	body := `{"name":"demo","trigger":{"service":"timer","action":"every_day"},"reactions":[{"service":"discord","action":"send_message"}]}`
	if rec := do(t, http.MethodPost, "/workflows", body); rec.Code != http.StatusCreated {
		t.Fatalf("got %d", rec.Code)
	}
}

// Un workflow sans réaction est refusé : 400 et l'erreur « invalid_workflow ».
func TestWorkflowWithoutReactionIsRejected(t *testing.T) {
	body := `{"name":"demo","trigger":{"service":"timer","action":"every_day"},"reactions":[]}`
	rec := do(t, http.MethodPost, "/workflows", body)
	var res map[string]any
	_ = json.Unmarshal(rec.Body.Bytes(), &res)
	if rec.Code != http.StatusBadRequest || res["error"] != "invalid_workflow" {
		t.Fatalf("got %d %v", rec.Code, res)
	}
}

// La description OpenAPI est servie et contient bien la route /ping.
func TestOpenAPIIsServed(t *testing.T) {
	rec := do(t, http.MethodGet, "/openapi.json", "")
	if !strings.Contains(rec.Body.String(), `"/ping"`) {
		t.Fatal("/ping missing from the OpenAPI description")
	}
}

// Avec le faux modèle, le résumé est toujours le même : les 12 premiers mots + « … ».
func TestSummarizeWithDeterministicProvider(t *testing.T) {
	rec := do(t, http.MethodPost, "/summarize", `{"text":"un deux trois quatre cinq six sept huit neuf dix onze douze treize"}`)
	want := `{"provider":"fake","summary":"un deux trois quatre cinq six sept huit neuf dix onze douze…"}`
	if rec.Code != http.StatusOK || strings.TrimSpace(rec.Body.String()) != want {
		t.Fatalf("got %d %s", rec.Code, rec.Body.String())
	}
}

// Un texte vide est refusé : 400 et l'erreur « invalid_request ».
func TestSummarizeRejectsEmptyText(t *testing.T) {
	rec := do(t, http.MethodPost, "/summarize", `{"text":""}`)
	if rec.Code != http.StatusBadRequest || !strings.Contains(rec.Body.String(), `"invalid_request"`) {
		t.Fatalf("got %d %s", rec.Code, rec.Body.String())
	}
}

// Un faux fournisseur qui échoue toujours, pour simuler un modèle en panne.
type brokenProvider struct{}

func (brokenProvider) Name() string { return "broken" }
func (brokenProvider) Summarize(context.Context, string) (string, error) {
	return "", errors.New("timeout")
}

// Si le modèle plante, /summarize répond 502 « llm_unavailable ».
func TestSummarizeReturns502WhenModelFails(t *testing.T) {
	rec := doWith(t, brokenProvider{}, http.MethodPost, "/summarize", `{"text":"bonjour"}`)
	if rec.Code != http.StatusBadGateway || strings.TrimSpace(rec.Body.String()) != `{"error":"llm_unavailable"}` {
		t.Fatalf("got %d %s", rec.Code, rec.Body.String())
	}
}
