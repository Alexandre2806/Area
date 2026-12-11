# Créer les apps OAuth (Google et Discord)

AREA agit pour l'utilisateur chez Google (envoyer un mail avec Gmail) et chez Discord (envoyer un message avec le bot). Pour ça, chaque fournisseur doit connaître l'application AREA : on y crée une « app OAuth » qui donne un identifiant et un secret.

Les identifiants vont dans `.env`, **jamais** dans le code ni dans un commit (SYS-SECRETS).

> **Adresse de retour (callback) :** `http://localhost:8080/oauth/<service>/callback` est une proposition, à confirmer avec Yohan qui écrit le flux OAuth2 commun (`server/app/oauth/`). Si elle change, il faut la changer aussi chez Google et chez Discord.

## Google

1. Aller sur https://console.cloud.google.com et se connecter avec un compte de l'équipe.
2. **Créer un projet :** menu du haut → « Nouveau projet » → nom `AREA` → Créer.
3. **Activer l'API Gmail :** « API et services » → « Bibliothèque » → chercher **Gmail API** → Activer.
4. **Google Auth Platform :** « Afficher tous les produits » → « Google Auth Platform » → « Premiers pas ». L'assistant a 4 étapes :
   - **Informations sur l'application :** nom `AREA`, adresse d'assistance : celle du compte ;
   - **Cible :** **Externe** ;
   - **Coordonnées :** l'adresse du compte (Google y envoie les alertes sur le projet) ;
   - **Terminer :** accepter le règlement, puis **Créer**.
5. **Audience** (menu de gauche) : laisser le statut **En test**, et dans **Utilisateurs test** ajouter l'adresse Gmail de chaque membre de l'équipe et celle de la démo.
6. **Accès aux données** (menu de gauche) → « Ajouter ou supprimer des champs d'application » : `openid`, `.../auth/userinfo.email`, `.../auth/userinfo.profile`, et ajouter à la main `https://www.googleapis.com/auth/gmail.send` → Enregistrer.
7. **Clients** (menu de gauche) → « Créer un client » :
   - Type : **Application Web**, nom `AREA server`.
   - URI de redirection autorisés : `http://localhost:8080/oauth/google/callback`.
   - Créer, puis copier tout de suite l'**ID client** et le **Code secret** (Google ne réaffiche plus le secret).
8. Dans votre `.env` :
   ```
   GOOGLE_CLIENT_ID=<ID client>
   GOOGLE_CLIENT_SECRET=<code secret>
   ```


## Discord

1. Aller sur https://discord.com/developers/applications et se connecter. Si l'A2F est activée sur le compte, « Reset Secret » et « Reset Token » la demandent : garder l'appli d'authentification ou les codes de secours sous la main.
2. **New Application** → nom `AREA` → accepter les conditions → Create.
3. **OAuth2** (menu de gauche) :
   - copier le **Client ID** ;
   - **Reset Secret**, puis copier le **Client Secret** (il ne s'affiche qu'une fois) ;
   - **Redirects** → Add Redirect : `http://localhost:8080/oauth/discord/callback` → Save Changes.
4. **Bot** (menu de gauche) :
   - **Reset Token**, puis copier le token du bot (il ne s'affiche qu'une fois) ;
   - décocher **Public Bot** : seul AREA ajoute le bot, via le lien OAuth2 ;
   - laisser les « Privileged Gateway Intents » désactivés (inutiles pour envoyer un message).
5. Dans votre `.env` :
   ```
   DISCORD_CLIENT_ID=<Client ID>
   DISCORD_CLIENT_SECRET=<Client Secret>
   DISCORD_BOT_TOKEN=<token du bot>
   ```

Le bot est ajouté au serveur Discord de l'utilisateur pendant la connexion OAuth2, avec le scope `bot` et les permissions **View Channels** et **Send Messages** (rien de plus).

## Partager les identifiants dans l'équipe

- Une seule app par fournisseur pour toute l'équipe : le premier qui la crée ajoute les autres (Google : « IAM » → Ajouter ; Discord : « Team »).
- Les secrets s'échangent par un canal privé (message direct, gestionnaire de mots de passe), jamais dans le dépôt, une issue ou une PR.
- Si un secret fuit : le régénérer tout de suite (« Reset Secret » / « Reset Token ») et prévenir l'équipe.
