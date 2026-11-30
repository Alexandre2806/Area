import { ApiProperty } from '@nestjs/swagger';
import { Type } from 'class-transformer';
import { ArrayMinSize, IsNotEmpty, IsString, MaxLength, ValidateNested } from 'class-validator';

// Un nœud du workflow : un service (ex. "discord") et une de ses actions.
// Chaque champ porte deux sortes de décorateurs : @ApiProperty pour Swagger,
// @IsString / @IsNotEmpty pour la validation.
export class NodeDto {
  @ApiProperty() @IsString() @IsNotEmpty() service: string;
  @ApiProperty() @IsString() @IsNotEmpty() action: string;
}

// La forme attendue d'un workflow : un nom de 1 à 100 caractères, un déclencheur
// et au moins une réaction (@ArrayMinSize(1)). @ValidateNested et @Type demandent
// de valider aussi chaque nœud à l'intérieur.
export class WorkflowDto {
  @ApiProperty() @IsString() @IsNotEmpty() @MaxLength(100) name: string;

  @ApiProperty({ type: NodeDto })
  @ValidateNested() @Type(() => NodeDto)
  trigger: NodeDto;

  @ApiProperty({ type: [NodeDto] })
  @ArrayMinSize(1) @ValidateNested({ each: true }) @Type(() => NodeDto)
  reactions: NodeDto[];
}
