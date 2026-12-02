# Features additionnelles

16 features choisies dans le catalogue du sujet, en 3 niveaux de priorité.

| Priorité | Règle | Features | Points |
|---|---|---|---|
| 🔴 **Élevée** | faites d'office | 8 | 15 |
| 🟠 **Moyenne** | faites si les élevées sont finies | 4 | 7 |
| 🟢 **Faible** | faites si les moyennes sont finies | 4 | 9 |

Taille (catégorie du sujet, tests et doc compris) : **1** = petite, **2** = moyenne, **3** = grande. Une feature ne rapporte ses points que si **tous** ses critères sont démontrables.

## 🔴 Priorité élevée · faites d'office

| Feature | Sujet | Besoin du client | Taille | Responsable |
|---|---|---|---|---|
| **ENG-ADR** | Décisions d'architecture | Garder les raisons des choix importants | 1 | Julien |
| **ENG-ASYNC** | Exécution asynchrone | Un partenaire lent ne bloque pas le produit et ne fait rien perdre | 3 | Thomas |
| **ENG-EXT** | Connecteurs extensibles | Ajouter un service sans réécrire le moteur | 2 | Yohan |
| **AI-NODE** | Nœud IA | Un modèle d'IA dans les workflows, sans dépendre d'un seul fournisseur | 3 | Thomas |
| **SYS-SECRETS** | Gestion des secrets | Aucun secret dans le code, les images ou les logs | 1 | Alex |
| **SEC-AUTH** | Authentification renforcée | Callback de connexion protégé, tentatives de mot de passe limitées | 2 | Yohan |
| **SEC-CRYPTO** | Chiffrement au repos | Une copie de la base ne révèle pas les tokens | 2 | Yohan |
| **SEC-DEPS** | Scan des dépendances | Les dépendances vulnérables sont détectées et bloquent la PR | 1 | Alex |

## 🟠 Priorité moyenne · si on a le temps

| Feature | Sujet | Besoin du client | Taille | Responsable |
|---|---|---|---|---|
| **ENG-RETRY** | Relances et idempotence | Les erreurs passagères se rattrapent, sans refaire l'action 4 fois | 2 | Thomas |
| **AI-EVAL** | Évaluation du modèle | Mesurer ce que fait l'IA au lieu de la dire intelligente (demande AI-NODE) | 2 | Thomas |
| **SYS-HEALTH** | Santé du système | Savoir quelle dépendance est en panne | 1 | Alex |
| **SEC-GDPR** | Conformité RGPD | Voir, exporter et supprimer ses données sans développeur | 2 | Julien |

## 🟢 Priorité faible · si on a encore le temps

| Feature | Sujet | Besoin du client | Taille | Responsable |
|---|---|---|---|---|
| **AI-GUARD** | Défense contre l'injection de prompt | Un texte extérieur ne pilote pas l'IA, les noms ne partent pas chez le fournisseur | 2 | Yohan |
| **AI-REVIEW** | Validation humaine | Un humain approuve ce que l'IA propose avant l'envoi | 2 | Yohan |
| **SYS-OBS** | Observabilité | Comprendre une exécution après coup et suivre le produit dans le temps | 3 | Julien |
| **SYS-RELEASE** | Releases automatiques | Savoir quelle version tourne et revenir à celle d'hier en quelques minutes | 2 | Alex |

## Charge par personne

| Personne | 🔴 Élevée | 🟠 Moyenne | 🟢 Faible | Total |
|---|---|---|---|---|
| Thomas | ENG-ASYNC, AI-NODE (6) | ENG-RETRY, AI-EVAL (4) | — | 10 |
| Yohan | ENG-EXT, SEC-AUTH, SEC-CRYPTO (6) | — | AI-GUARD, AI-REVIEW (4) | 10 |
| Julien | ENG-ADR (1) | SEC-GDPR (2) | SYS-OBS (3) | 6 |
| Alex | SYS-SECRETS, SEC-DEPS (2) | SYS-HEALTH (1) | SYS-RELEASE (2) | 5 |

Détail des critères de chaque feature : document `area-additional_features.pdf` du sujet. Preuves des features SEC : `docs/security/`.
