import type { ProviderOption } from '../types/provider.types';

export const providerOptions: ProviderOption[] = [
  {
    id: 'openai',
    name: 'OpenAI',
    description: 'GPT models for general-purpose AI tasks.',
    comingSoon: true,
  },
  {
    id: 'azure-openai',
    name: 'Azure OpenAI',
    description: 'Enterprise AI deployments through Azure.',
  },
  {
    id: 'gemini',
    name: 'Google Gemini',
    description: 'Gemini models for reasoning and multimodal tasks.',
    comingSoon: true,
  },
  {
    id: 'anthropic',
    name: 'Anthropic',
    description: 'Claude models for reasoning and document analysis.',
    comingSoon: true,
  },
];
