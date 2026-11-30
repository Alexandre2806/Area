// Spike Go (bibliothèque standard) : /ping, port lu dans l'environnement, OpenAPI écrit à la main, validation, appel à un modèle.
package main

import (
	_ "embed"
	"encoding/json"
	"log"
	"net/http"
	"os"
)

// La description OpenAPI, écrite à la main dans openapi.json et intégrée au binaire
// à la compilation (go:embed). Rien ne garantit qu'elle reste à jour avec le code.
//
//go:embed openapi.json
var openapiSpec []byte

// Un nœud du workflow : un service (ex. "discord") et une de ses actions.
// Les balises `json:"..."` donnent le nom du champ dans le JSON.
type node struct {
	Service string `json:"service"`
	Action  string `json:"action"`
}

// Un workflow : un nom, un déclencheur et des réactions. Trigger est un pointeur
// pour savoir s'il est absent du JSON (il vaut alors nil).
type workflow struct {
	Name      string `json:"name"`
	Trigger   *node  `json:"trigger"`
	Reactions []node `json:"reactions"`
}

// Une erreur de validation : quel champ, et pourquoi il est refusé.
type fieldError struct {
	Field   string `json:"field"`
	Message string `json:"message"`
}

// Envoie une réponse JSON avec le code HTTP donné (200, 201, 400…).
func writeJSON(w http.ResponseWriter, status int, v any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(v)
}

// Vérifie un workflow à la main, règle par règle, et renvoie la liste des erreurs
// (vide si tout va bien). En Go, rien n'est automatique : chaque règle oubliée
// ici laisserait passer un workflow invalide.
func validate(wf workflow) []fieldError {
	var errs []fieldError
	if wf.Name == "" || len(wf.Name) > 100 {
		errs = append(errs, fieldError{"name", "must be between 1 and 100 characters"})
	}
	if wf.Trigger == nil || wf.Trigger.Service == "" || wf.Trigger.Action == "" {
		errs = append(errs, fieldError{"trigger", "service and action are required"})
	}
	if len(wf.Reactions) == 0 {
		errs = append(errs, fieldError{"reactions", "at least one reaction is required"})
	}
	for _, r := range wf.Reactions {
		if r.Service == "" || r.Action == "" {
			errs = append(errs, fieldError{"reactions", "service and action are required"})
			break
		}
	}
	return errs
}

// Crée le routeur : chaque route (méthode + chemin) est reliée à une fonction.
// Le fournisseur de modèle est passé en paramètre, ce qui permet aux tests
// d'en donner un faux.
func newMux(llm llmProvider) *http.ServeMux {
	mux := http.NewServeMux()
	// GET /ping : répond {"status": "ok"} pour montrer que le serveur tourne.
	mux.HandleFunc("GET /ping", func(w http.ResponseWriter, _ *http.Request) {
		writeJSON(w, http.StatusOK, map[string]string{"status": "ok"})
	})
	// POST /workflows : lit le JSON (les champs inconnus sont refusés), le valide,
	// puis le renvoie tel quel avec 201. Le spike n'enregistre et n'exécute rien.
	mux.HandleFunc("POST /workflows", func(w http.ResponseWriter, r *http.Request) {
		var wf workflow
		dec := json.NewDecoder(r.Body)
		dec.DisallowUnknownFields()
		if err := dec.Decode(&wf); err != nil {
			writeJSON(w, http.StatusBadRequest, map[string]any{"error": "invalid_workflow",
				"details": []fieldError{{"body", "invalid JSON"}}})
			return
		}
		if errs := validate(wf); len(errs) > 0 {
			writeJSON(w, http.StatusBadRequest, map[string]any{"error": "invalid_workflow", "details": errs})
			return
		}
		writeJSON(w, http.StatusCreated, wf)
	})
	// POST /summarize : vérifie le texte (1 à 5000 caractères), l'envoie au modèle et
	// renvoie le résumé. Si le modèle échoue, répond 502 « llm_unavailable ».
	mux.HandleFunc("POST /summarize", func(w http.ResponseWriter, r *http.Request) {
		var in struct {
			Text string `json:"text"`
		}
		if err := json.NewDecoder(r.Body).Decode(&in); err != nil || in.Text == "" || len(in.Text) > 5000 {
			writeJSON(w, http.StatusBadRequest, map[string]any{"error": "invalid_request",
				"details": []fieldError{{"text", "must be between 1 and 5000 characters"}}})
			return
		}
		summary, err := llm.Summarize(r.Context(), in.Text)
		if err != nil {
			writeJSON(w, http.StatusBadGateway, map[string]string{"error": "llm_unavailable"})
			return
		}
		writeJSON(w, http.StatusOK, map[string]string{"summary": summary, "provider": llm.Name()})
	})
	// GET /openapi.json : sert la description OpenAPI écrite à la main.
	mux.HandleFunc("GET /openapi.json", func(w http.ResponseWriter, _ *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write(openapiSpec)
	})
	// GET /docs : une page HTML qui charge l'interface Swagger depuis un CDN
	// et l'alimente avec /openapi.json.
	mux.HandleFunc("GET /docs", func(w http.ResponseWriter, _ *http.Request) {
		w.Header().Set("Content-Type", "text/html")
		_, _ = w.Write([]byte(`<!doctype html><html><head><link rel="stylesheet" href="https://unpkg.com/swagger-ui-dist@5/swagger-ui.css"></head>
<body><div id="ui"></div><script src="https://unpkg.com/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
<script>SwaggerUIBundle({url: "/openapi.json", dom_id: "#ui"})</script></body></html>`))
	})
	return mux
}

// Point d'entrée : lit le port dans PORT (8080 par défaut), choisit le fournisseur
// de modèle selon LLM_PROVIDER, puis lance le serveur.
func main() {
	port := os.Getenv("PORT")
	if port == "" {
		port = "8080"
	}
	log.Printf("listening on :%s", port)
	log.Fatal(http.ListenAndServe(":"+port, newMux(providerFromEnv())))
}
