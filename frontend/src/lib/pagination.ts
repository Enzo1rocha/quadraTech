import type { Paged, PagedResponse } from '../types/api';

function extractPage(url: string | null): number | null {
  if (!url) return null;
  try {
    const parsed = new URL(url, 'http://localhost');
    const page = parsed.searchParams.get('page');
    return page ? parseInt(page, 10) : null;
  } catch {
    return null;
  }
}

/**
 * Normaliza `{count, next, previous, results}` em `Paged<T>`.
 *
 * - `next` presente: página atual = page(next) - 1
 * - só `previous` presente: página atual = page(previous) + 1
 * - ambos ausentes: página 1
 */
export function unwrapPage<T>(
  raw: PagedResponse<T>,
  pageSize = 20,
): Paged<T> {
  const nextPage = extractPage(raw.next);
  const prevPage = extractPage(raw.previous);

  let currentPage = 1;
  if (nextPage !== null) currentPage = nextPage - 1;
  else if (prevPage !== null) currentPage = prevPage + 1;

  return {
    items: raw.results,
    count: raw.count,
    page: currentPage,
    pageSize,
    hasNext: raw.next !== null,
    hasPrev: raw.previous !== null,
  };
}