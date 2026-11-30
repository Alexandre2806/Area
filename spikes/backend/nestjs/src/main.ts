import 'reflect-metadata';
import { NestFactory } from '@nestjs/core';
import { AppModule } from './app.module';
import { setup } from './setup';

// Point d'entrée : crée l'application à partir du module principal, applique la
// configuration commune (validation, Swagger), puis écoute sur le port lu dans PORT
// (8080 par défaut), sur toutes les interfaces.
async function bootstrap() {
  const app = await NestFactory.create(AppModule);
  setup(app);
  await app.listen(Number(process.env.PORT ?? 8080), '0.0.0.0');
}
bootstrap();
