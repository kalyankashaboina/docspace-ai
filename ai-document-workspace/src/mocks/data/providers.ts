import type { ProviderModel, ProviderOption } from '../../types/provider.types';

export const mockProviders: ProviderOption[] = [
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

export const mockModels: ProviderModel[] = [
  {
    id: 'gpt-4o',
    name: 'GPT-4o',
    provider: 'openai',
    description: 'General-purpose multimodal model.',
    contextWindow: 128000,
  },
  {
    id: 'gpt-4o-mini',
    name: 'GPT-4o mini',
    provider: 'openai',
    description: 'Smaller, cost-efficient model.',
    contextWindow: 128000,
  },
  {
    id: 'your-azure-deployment',
    name: 'Azure deployment',
    provider: 'azure-openai',
    description: 'Enter the deployment name from your Azure OpenAI resource.',
  },
  {
    id: 'gemini-2.5-pro',
    name: 'Gemini 2.5 Pro',
    provider: 'gemini',
    description: 'Advanced reasoning and multimodal capabilities.',
    contextWindow: 1000000,
  },
  {
    id: 'gemini-2.5-flash',
    name: 'Gemini 2.5 Flash',
    provider: 'gemini',
    description: 'Fast model for everyday tasks.',
    contextWindow: 1000000,
  },
  {
    id: 'claude-sonnet',
    name: 'Claude Sonnet',
    provider: 'anthropic',
    description: 'Balanced reasoning and writing model.',
    contextWindow: 200000,
  },
  {
    id: 'claude-haiku',
    name: 'Claude Haiku',
    provider: 'anthropic',
    description: 'Fast responses for simpler tasks.',
    contextWindow: 200000,
  },
];
