import { Ollama } from 'ollama';

// Le nom sous lequel Nest range le fournisseur de modèle, pour l'injecter dans le contrôleur.
export const LLM_PROVIDER = 'LLM_PROVIDER';
// La consigne envoyée au modèle, suivie du texte à résumer.
const PROMPT = 'Résume ce texte en une phrase, en français :\n\n';

// Le « contrat » d'un fournisseur de modèle : un nom et summarize(texte) -> résumé.
// Le contrôleur ne connaît que ce contrat, donc on change de modèle sans le toucher.
export interface LlmProvider {
  name: string;
  summarize(text: string): Promise<string>;
}

// Faux modèle : renvoie les 12 premiers mots du texte (avec « … » s'il y en a plus).
export class FakeProvider implements LlmProvider {
  name = 'fake';
  // Découpe le texte en mots, garde les 12 premiers et ajoute « … » s'il en reste.
  async summarize(text: string) {
    const words = text.split(/\s+/).filter(Boolean);
    return words.slice(0, 12).join(' ') + (words.length > 12 ? '…' : '');
  }
}

// Vrai modèle, via le client officiel d'Ollama (un serveur de modèles local).
// L'adresse et le modèle se règlent avec OLLAMA_HOST et OLLAMA_MODEL.
export class OllamaProvider implements LlmProvider {
  name = 'ollama';
  private client = new Ollama({ host: process.env.OLLAMA_HOST ?? 'http://127.0.0.1:11434' });
  private model = process.env.OLLAMA_MODEL ?? 'llama3.2';

  // Envoie la consigne + le texte au modèle et renvoie sa réponse, sans les espaces autour.
  async summarize(text: string) {
    const res = await this.client.generate({ model: this.model, prompt: PROMPT + text, stream: false });
    return (res.response ?? '').trim();
  }
}

// Choisit le fournisseur selon LLM_PROVIDER : « ollama » pour le vrai modèle,
// sinon la version déterministe.
export function providerFromEnv(): LlmProvider {
  return process.env.LLM_PROVIDER === 'ollama' ? new OllamaProvider() : new FakeProvider();
}
