import AxeBuilder from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

// Les mêmes tests pour React, Vue et Svelte : chaque test vérifie une étape du spike.
// L'étape 1 (le build, types vérifiés) est vérifiée par run-spikes.sh avant les tests.

const reaction = (page: Page, n: number) => page.getByRole('group', { name: `Réaction ${n}` })
const trigger = (page: Page) => page.getByRole('group', { name: 'Déclencheur' })
const add = (page: Page) => page.getByRole('button', { name: 'Ajouter une réaction' }).click()

test.beforeEach(async ({ page }) => {
  await page.goto('/')
})

test('2. le client typé appelle GET /ping sur le spike FastAPI', async ({ page }) => {
  await expect(page.getByText('Serveur : ok')).toBeVisible()
})

test('3. ajouter et supprimer une réaction', async ({ page }) => {
  await add(page)
  await expect(reaction(page, 2)).toBeVisible()
  await reaction(page, 2).getByRole('button', { name: 'Supprimer' }).click()
  await expect(reaction(page, 2)).toHaveCount(0)
  // Le focus ne se perd pas : il va sur « Ajouter une réaction ».
  await expect(page.getByRole('button', { name: 'Ajouter une réaction' })).toBeFocused()
})

test('4. déplacer une réaction au clavier, sans perdre le focus', async ({ page }) => {
  await add(page)
  await reaction(page, 1).getByLabel('Message', { exact: true }).fill('A')
  await reaction(page, 2).getByLabel('Message', { exact: true }).fill('B')
  await reaction(page, 1).getByRole('button', { name: 'Descendre' }).focus()
  await page.keyboard.press('Enter')
  await expect(reaction(page, 1).getByLabel('Message', { exact: true })).toHaveValue('B')
  await expect(reaction(page, 2).getByLabel('Message', { exact: true })).toHaveValue('A')
  await expect(reaction(page, 2).getByRole('button', { name: 'Descendre' })).toBeFocused()
})

test('5. insérer une donnée : seulement les clés des nœuds précédents', async ({ page }) => {
  await trigger(page).getByLabel('Action', { exact: true }).selectOption('github/new_issue')
  await reaction(page, 1).getByLabel('Action', { exact: true }).selectOption('discord/send_message')
  await add(page)

  // La réaction 1 ne voit que le déclencheur ; la réaction 2 voit aussi la réaction 1.
  const first = await reaction(page, 1).getByLabel('Insérer une donnée').locator('option').allTextContents()
  expect(first).toEqual(['— Choisir —', 'trigger.title', 'trigger.author', 'trigger.url'])
  const second = await reaction(page, 2).getByLabel('Insérer une donnée').locator('option').allTextContents()
  expect(second.slice(1, 4)).toEqual(['trigger.title', 'trigger.author', 'trigger.url'])
  expect(second[4]).toMatch(/^node_\d+\.message_id$/)

  await reaction(page, 2).getByLabel('Insérer une donnée').selectOption('trigger.title')
  await expect(reaction(page, 2).getByLabel('Message', { exact: true })).toHaveValue('{{ trigger.title }}')
  await expect(reaction(page, 2).getByLabel('Insérer une donnée')).toHaveValue('')
})

test('6. l’erreur 400 du serveur s’affiche sur le bon nœud', async ({ page }) => {
  await page.getByLabel('Nom du workflow').fill('démo')
  await trigger(page).getByLabel('Action', { exact: true }).selectOption('timer/every_day')
  await reaction(page, 1).getByLabel('Action', { exact: true }).selectOption('discord/send_message')
  await add(page)
  await page.getByRole('button', { name: 'Enregistrer' }).click()

  // Le serveur refuse "reactions.1.service" : l'erreur est sur la réaction 2, et seulement elle.
  await expect(reaction(page, 2).getByText('Choisissez une action.')).toBeVisible()
  await expect(reaction(page, 2).getByLabel('Action', { exact: true })).toHaveAttribute('aria-invalid', 'true')
  await expect(reaction(page, 1).getByText('Choisissez une action.')).toHaveCount(0)

  await reaction(page, 2).getByLabel('Action', { exact: true }).selectOption('gmail/send_email')
  await page.getByRole('button', { name: 'Enregistrer' }).click()
  await expect(page.getByRole('status')).toHaveText('Workflow enregistré.')
})

test('7. changer de langue sans recharger la page', async ({ page }) => {
  await page.getByLabel('Nom du workflow').fill('démo')
  await page.getByRole('button', { name: 'English' }).click()
  await expect(page.getByRole('heading', { name: 'New workflow' })).toBeVisible()
  await expect(page.locator('html')).toHaveAttribute('lang', 'en')
  // La saisie est toujours là : la page n'a pas été rechargée.
  await expect(page.getByLabel('Workflow name')).toHaveValue('démo')
})

test('8. aucun problème d’accessibilité détecté par axe (WCAG 2.1 A et AA)', async ({ page }) => {
  // On vérifie l'écran le plus chargé : deux réactions et des erreurs affichées.
  await add(page)
  await page.getByRole('button', { name: 'Enregistrer' }).click()
  await expect(page.getByText('Donnez un nom au workflow.')).toBeVisible()
  const result = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']).analyze()
  expect(result.violations).toEqual([])
})
