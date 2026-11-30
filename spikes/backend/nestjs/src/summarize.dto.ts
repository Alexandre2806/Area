import { ApiProperty } from '@nestjs/swagger';
import { IsNotEmpty, IsString, MaxLength } from 'class-validator';

// Ce que /summarize attend : un texte non vide, de 5000 caractères au plus.
export class SummarizeDto {
  @ApiProperty() @IsString() @IsNotEmpty() @MaxLength(5000) text: string;
}
