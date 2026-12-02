import { test } from '@playwright/test'

// Vitesse d'exécution, mesurée de la même façon pour les 3 spikes (même machine, même navigateur).
// Affiche une ligne de tableau Markdown, à coller dans spikes/web/DISTANCE.md.

const median = (values: number[]) => values.sort((a, b) => a - b)[Math.floor(values.length / 2)]

test('mesures', async ({ page }) => {
  test.setTimeout(180_000)

  // 1. Affichage : instant où le formulaire est peint à l'écran (LCP), médiane de 5 chargements.
  const paint: number[] = []
  for (let i = 0; i < 5; i++) {
    await page.goto('/')
    await page.getByRole('heading').waitFor()
    paint.push(
      await page.evaluate(
        () =>
          new Promise<number>((resolve) =>
            new PerformanceObserver((list) => resolve(list.getEntries().at(-1)!.startTime)).observe({
              type: 'largest-contentful-paint',
              buffered: true,
            }),
          ),
      ),
    )
  }

  // 2. Ajouter 200 réactions une par une, puis 3. descendre 100 fois la première : médiane de 3 essais.
  const adds: number[] = []
  const moves: number[] = []
  for (let i = 0; i < 3; i++) {
    await page.goto('/')
    await page.getByRole('heading').waitFor()
    const [add, move] = await page.evaluate(async () => {
      // Attend que le framework ait affiché le changement avant le clic suivant.
      const rendered = () =>
        new Promise<void>((resolve) => {
          const channel = new MessageChannel()
          channel.port1.onmessage = () => resolve()
          channel.port2.postMessage(null)
        })
      const start = performance.now()
      for (let n = 0; n < 200; n++) {
        document.getElementById('add')!.click()
        await rendered()
      }
      const added = performance.now()
      const down = document.querySelector<HTMLButtonElement>('[id^="down-"]')!
      for (let n = 0; n < 100; n++) {
        down.click()
        await rendered()
      }
      // Vérifie que tout a vraiment été affiché, sinon la mesure ne vaut rien.
      const items = document.querySelectorAll('li')
      if (items.length !== 201 || !items[100].contains(down)) throw new Error('affichage incomplet')
      return [added - start, performance.now() - added]
    })
    adds.push(add)
    moves.push(move)
  }

  const ms = (values: number[]) => `${Math.round(median(values))} ms`
  console.log(`| ${process.env.SPIKE ?? 'react'} | ${ms(paint)} | ${ms(adds)} | ${ms(moves)} |`)
})
