/** Résultat du test de connexion, affiché tel quel à l'écran. */
export const PingResult = {
  ok: 'Connecté au serveur',
  invalidUrl: 'Adresse invalide : elle doit commencer par http:// ou https://',
  unexpected: 'Réponse inattendue du serveur',
  unreachable: 'Serveur injoignable',
} as const;
export type PingResult = (typeof PingResult)[keyof typeof PingResult];

type Fetch = (url: string, init?: {signal?: AbortSignal}) => Promise<{status: number; text(): Promise<string>}>;

/** Appelle GET <adresse>/ping. Le client HTTP est passé en paramètre pour être remplacé dans les tests. */
export async function checkServer(address: string, fetchFn: Fetch = fetch): Promise<PingResult> {
  const base = address.trim().replace(/\/+$/, '');
  if (!base.startsWith('http://') && !base.startsWith('https://')) {
    return PingResult.invalidUrl;
  }
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 5000);
  try {
    const response = await fetchFn(`${base}/ping`, {signal: controller.signal});
    if (response.status !== 200) {
      return PingResult.unexpected;
    }
    try {
      const body = JSON.parse(await response.text());
      return body?.status === 'ok' ? PingResult.ok : PingResult.unexpected;
    } catch {
      return PingResult.unexpected;
    }
  } catch {
    return PingResult.unreachable;
  } finally {
    clearTimeout(timer);
  }
}
