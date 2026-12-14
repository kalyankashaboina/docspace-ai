import type { AIProvider } from '../store/slices/providerSlice';

export interface ProviderOption {
  id: AIProvider;
  name: string;
  description: string;
  logo?: string;
  comingSoon?: boolean;
}
