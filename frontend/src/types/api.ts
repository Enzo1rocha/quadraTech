/** Resposta paginada exatamente como o backend devolve. */
export interface PagedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

/** Estrutura normalizada que o frontend consome (esconde next/previous). */
export interface Paged<T> {
  items: T[];
  count: number;
  page: number;
  pageSize: number;
  hasNext: boolean;
  hasPrev: boolean;
}

/** Erro padronizado independente da origem (axios, rede, etc). */
export interface ApiError {
  status: number;
  code?: string;
  detail: string;
  canOverride?: boolean;
  fieldErrors?: Record<string, string[]>;
}