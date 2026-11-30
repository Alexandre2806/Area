import { Module } from '@nestjs/common';
import { AppController } from './app.controller';
import { LLM_PROVIDER, providerFromEnv } from './llm';

// Le module principal : il déclare le contrôleur (les routes) et le fournisseur de
// modèle. Nest crée le fournisseur avec providerFromEnv() puis le « donne » au
// contrôleur (injection de dépendances) sous le nom LLM_PROVIDER.
@Module({
  controllers: [AppController],
  providers: [{ provide: LLM_PROVIDER, useFactory: providerFromEnv }],
})
export class AppModule {}
