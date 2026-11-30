import 'reflect-metadata';
import { INestApplication } from '@nestjs/common';
import { Test } from '@nestjs/testing';
import request from 'supertest';
import { AppModule } from '../src/app.module';
import { LLM_PROVIDER } from '../src/llm';
import { setup } from '../src/setup';

describe('spike NestJS', () => {
  let app: INestApplication;

  // Avant les tests : démarre l'application en mémoire, avec la même configuration
  // que le vrai serveur (setup), mais sans ouvrir de port.
  beforeAll(async () => {
    const moduleRef = await Test.createTestingModule({ imports: [AppModule] }).compile();
    app = moduleRef.createNestApplication();
    setup(app);
    await app.init();
  });

  // Après les tests : arrête l'application.
  afterAll(() => app.close());

  // /ping répond 200 et {"status": "ok"}.
  it('GET /ping', () => request(app.getHttpServer()).get('/ping').expect(200, { status: 'ok' }));

  // Un workflow complet (1 déclencheur, 1 réaction) est accepté avec 201.
  it('accepts a valid workflow', () =>
    request(app.getHttpServer())
      .post('/workflows')
      .send({ name: 'demo', trigger: { service: 'timer', action: 'every_day' }, reactions: [{ service: 'discord', action: 'send_message' }] })
      .expect(201));

  // Un workflow sans réaction est refusé : 400 et l'erreur « invalid_workflow ».
  it('rejects a workflow without reaction', async () => {
    const res = await request(app.getHttpServer())
      .post('/workflows')
      .send({ name: 'demo', trigger: { service: 'timer', action: 'every_day' }, reactions: [] });
    expect(res.status).toBe(400);
    expect(res.body.error).toBe('invalid_workflow');
  });

  // La description OpenAPI est servie et contient bien la route /ping.
  it('serves the OpenAPI description', async () => {
    const res = await request(app.getHttpServer()).get('/openapi.json');
    expect(Object.keys(res.body.paths)).toContain('/ping');
  });

  // Avec le faux modèle, le résumé est toujours le même : les 12 premiers mots + « … ».
  it('summarizes with the deterministic provider', () =>
    request(app.getHttpServer())
      .post('/summarize')
      .send({ text: 'un deux trois quatre cinq six sept huit neuf dix onze douze treize' })
      .expect(200, { summary: 'un deux trois quatre cinq six sept huit neuf dix onze douze…', provider: 'fake' }));

  // Un texte vide est refusé : 400 et l'erreur « invalid_request ».
  it('rejects an empty text', async () => {
    const res = await request(app.getHttpServer()).post('/summarize').send({ text: '' });
    expect(res.status).toBe(400);
    expect(res.body.error).toBe('invalid_request');
  });

  // Si le modèle plante, /summarize répond 502 « llm_unavailable ».
  // On crée une 2e application où le fournisseur est remplacé (overrideProvider)
  // par un faux qui échoue toujours.
  it('returns 502 when the model fails', async () => {
    const moduleRef = await Test.createTestingModule({ imports: [AppModule] })
      .overrideProvider(LLM_PROVIDER)
      .useValue({ name: 'broken', summarize: () => Promise.reject(new Error('timeout')) })
      .compile();
    const broken = moduleRef.createNestApplication();
    setup(broken);
    await broken.init();
    const res = await request(broken.getHttpServer()).post('/summarize').send({ text: 'bonjour' });
    await broken.close();
    expect(res.status).toBe(502);
    expect(res.body).toEqual({ error: 'llm_unavailable' });
  });
});
