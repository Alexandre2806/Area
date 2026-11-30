import { Body, Controller, Get, HttpCode, HttpException, Inject, Post } from '@nestjs/common';
import { ApiResponse } from '@nestjs/swagger';
import { LLM_PROVIDER, LlmProvider } from './llm';
import { SummarizeDto } from './summarize.dto';
import { WorkflowDto } from './workflow.dto';

// Le contrôleur regroupe les routes HTTP du spike.
@Controller()
export class AppController {
  // Nest passe ici le fournisseur de modèle déclaré dans AppModule (LLM_PROVIDER).
  // Les tests peuvent le remplacer par un faux, sans toucher au contrôleur.
  constructor(@Inject(LLM_PROVIDER) private readonly llm: LlmProvider) {}

  // GET /ping : répond {"status": "ok"} pour montrer que le serveur tourne.
  @Get('ping')
  ping() {
    return { status: 'ok' };
  }

  // POST /workflows : reçoit un workflow déjà validé par WorkflowDto. Le spike
  // n'enregistre et n'exécute rien : il le renvoie tel quel avec 201 (créé).
  @Post('workflows')
  @HttpCode(201)
  createWorkflow(@Body() workflow: WorkflowDto) {
    return workflow;
  }

  // POST /summarize : envoie le texte au modèle et renvoie son résumé.
  // Si le modèle plante ou ne répond pas, on répond 502 « llm_unavailable »
  // au lieu de laisser une erreur 500.
  @Post('summarize')
  @HttpCode(200)
  @ApiResponse({ status: 502, description: 'Model unavailable' })
  async summarize(@Body() body: SummarizeDto) {
    try {
      return { summary: await this.llm.summarize(body.text), provider: this.llm.name };
    } catch {
      throw new HttpException({ error: 'llm_unavailable' }, 502);
    }
  }
}
