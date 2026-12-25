import { api } from '../lib/api';
import { unwrapPage } from '../lib/pagination';
import type { Paged, PagedResponse } from '../types/api';

export interface Venue {
  id: string;
  name: string;
  description: string | null;
  icon: string;
  venue_type: string;
  venue_status: string;
  created_at: string;
  updated_at: string;
}

export interface VenueFilters {
  name?: string;
  venue_type?: string;
  venue_status?: string;
  page?: number;
  page_size?: number;
}

export const venuesService = {
  async list(filters: VenueFilters = {}): Promise<Paged<Venue>> {
    const { data } = await api.get<PagedResponse<Venue>>('/api/venues/', {
      params: filters,
    });
    return unwrapPage(data, filters.page_size ?? 20);
  },

  async get(id: string): Promise<Venue> {
    const { data } = await api.get<Venue>(`/api/venues/${id}/`);
    return data;
  },
};