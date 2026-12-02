# Prototype web · React + Vite + TypeScript

L'écran « Mes workflows » du client web, avec la stack choisie dans `docs/tech/frontend.md`. Les données sont inventées (les 9 workflows de `docs/planning/workflows.md`) : rien n'appelle le serveur.

- Filtres Tous / Actifs / En échec.
- Accessible : 0 problème axe (WCAG 2.1 A et AA), état de chaque workflow donné par un texte et pas seulement par la couleur.

```bash
cd prototype/web/react
npm install
npm run dev     # http://localhost:5173
npm run build   # types vérifiés puis build
```
