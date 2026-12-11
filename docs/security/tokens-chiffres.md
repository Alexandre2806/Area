# Tokens tiers chiffrés au repos

| Élément | Choix |
|---|---|
| Colonnes | `subscriptions.access_token`, `subscriptions.refresh_token` |
| Algorithme | AES-256-GCM (chiffrement authentifié), nonce aléatoire de 12 octets par valeur |
| Clé | `TOKEN_ENCRYPTION_KEY` (32 octets en base64), lue dans l'environnement : jamais dans le code, le dépôt ou la base |
| Format en base | `v1:` + base64(nonce + texte chiffré + tag) |
| Token modifié, mauvaise clé ou token en clair | refusé (`TokenDecryptionError`), l'exécution du workflow échoue |
| Logs | aucun token : seuls le service et l'id utilisateur sont écrits |
| Code | `server/app/db/encryption.py`, migration `0003_encrypt_tokens.py` |

## Preuve

Commande : `docker exec area-pg pg_dump -U area -d area --data-only --table=subscriptions --inserts` (token de démo factice).

Avant :

```sql
INSERT INTO public.subscriptions VALUES (2, 3, 'google', 'ya29.FAUX-access-token-demo', '1//FAUX-refresh-token-demo', '2026-12-11 13:28:30.419941+00', 'https://www.googleapis.com/auth/gmail.send', '2026-12-07 15:51:24.67773+00');
```

Après la migration 0003 :

```sql
INSERT INTO public.subscriptions VALUES (2, 3, 'google', 'v1:xk5-HR4YjNpGpFYxJ7L4Gw2dh7n5RrahHpNPLD5Xlpf90DVz8CBEn8cTeyGXyY1Gkpjpslcsug==', 'v1:SxNCUkT1-CHCbrAMhK2x0MZSKYGkYd_Z-lbMz5-Y0DAvzPnwwy0D1Qi4GyC020KHcnr2yacR', '2026-12-11 13:28:30.419941+00', 'https://www.googleapis.com/auth/gmail.send', '2026-12-07 15:51:24.67773+00');
```

Tests : `server/tests/test_token_encryption.py` (octet modifié refusé, autre clé refusée, token en clair refusé, aucun token dans les logs, migration aller-retour).
