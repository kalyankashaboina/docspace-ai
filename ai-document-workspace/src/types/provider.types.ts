import type { AIProvider } from '../store/slices/providerSlice';

export interface ProviderModel {
  id: string;
  name: string;
  provider: AIProvider;
  description?: string;
  contextWindow?: number;
}

export interface ProviderOption {
  id: AIProvider;
  name: string;
  description: string;
  logo?: string;
  comingSoon?: boolean;
}
