import { BadRequestException, INestApplication, ValidationPipe } from '@nestjs/common';
import { DocumentBuilder, SwaggerModule } from '@nestjs/swagger';
import { WorkflowDto } from './workflow.dto';

// Configuration commune à l'application et aux tests.
// 1. Validation : chaque corps de requête est vérifié avec les décorateurs des DTO
//    (@IsString, @IsNotEmpty…). « whitelist » retire les champs inconnus.
//    En cas d'erreur, on répond 400 avec {error, details} ; l'erreur s'appelle
//    invalid_workflow pour un workflow, invalid_request sinon.
// 2. Swagger : génère la description OpenAPI (/openapi.json) et la page /docs
//    à partir des décorateurs @ApiProperty.
export function setup(app: INestApplication) {
  app.useGlobalPipes(
    new ValidationPipe({
      whitelist: true,
      validationError: { target: true },
      exceptionFactory: (errors) =>
        new BadRequestException({
          error: errors.some((e) => e.target instanceof WorkflowDto) ? 'invalid_workflow' : 'invalid_request',
          details: errors.map((e) => ({ field: e.property, message: Object.values(e.constraints ?? {}).join(', ') || 'invalid' })),
        }),
    }),
  );
  const config = new DocumentBuilder().setTitle('AREA spike').setVersion('0.1.0').build();
  SwaggerModule.setup('docs', app, SwaggerModule.createDocument(app, config), { jsonDocumentUrl: 'openapi.json' });
}
