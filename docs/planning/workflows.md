# Services et workflows

## Services

| Service | OAuth2 | Actions (déclencheurs) | Réactions |
|---|---|---|---|
| GitHub | oui | Nouvelle issue · Nouvelle PR · Push sur une branche | Créer une issue · Commenter une PR |
| Gmail | oui | Email reçu | Envoyer un email · Récupérer les emails |
| Google Calendar | oui | Événement qui commence | Créer un événement |
| Discord | oui | Nouveau message · Nouveau membre | Envoyer un message dans un salon · Envoyer un message privé (DM) |
| Spotify | oui | Titre liké · Titre ajouté à une playlist | Ajouter un titre à une playlist · Mettre en pause / relancer la musique |
| Timer | non | Toutes les X minutes · Chaque jour à X h | — |
| HTTP | non | — | Envoyer une requête HTTP |
| Ollama (IA) | non | — | Générer du texte |

**Total :** 8 services (dont 5 en OAuth2), 11 actions, 12 réactions.

## Workflows

**Équipe de dev**

1. Nouvelle issue GitHub → message Discord dans `#dev`
2. Nouvelle PR GitHub → email récapitulatif Gmail à l'équipe
3. Push sur `main` → message Discord dans `#releases`
4. Email reçu avec « bug » dans l'objet → créer une issue GitHub

**Communauté Discord**

5. Événement Calendar qui commence dans 5 min → message Discord dans `#event`
6. Nouveau membre Discord → message de bienvenue avec les règles du serveur

**Musique**

7. Titre ajouté à la playlist commune Spotify → message Discord dans `#music`

**Automatisations**

8. Chaque jour à 9 h → récupérer les 10 derniers emails → résumé par l'IA (Ollama)
9. Toutes les heures → requête HTTP de health check → message Discord dans `#health`
