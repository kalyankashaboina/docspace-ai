import type { ProviderOption } from '../types/provider.types';
import type { AIProvider } from '../store/slices/providerSlice';

export interface ProviderDefaults {
  endpoint: string;
  modelName?: string;
  modelPlaceholder: string;
}

export const providerDefaults: Record<AIProvider, ProviderDefaults> = {
  openai: {
    endpoint: 'https://api.openai.com/v1',
    modelName: 'gpt-4o-mini',
    modelPlaceholder: 'gpt-4o-mini',
  },
  'azure-openai': {
    endpoint: '',
    modelPlaceholder: 'your-deployment-name',
  },
  grok: {
    endpoint: 'https://api.x.ai/v1',
    modelName: 'grok-4.7',
    modelPlaceholder: 'grok-4.7',
  },
  groq: {
    endpoint: 'https://api.groq.com/openai/v1',
    modelName: 'llama-3.3-70b-versatile',
    modelPlaceholder: 'llama-3.3-70b-versatile',
  },
  gemini: {
    endpoint: 'https://generativelanguage.googleapis.com/v1beta/openai/',
    modelName: 'gemini-4-hydrogen',
    modelPlaceholder: 'gemini-4-hydrogen',
  },
  anthropic: {
    endpoint: 'https://api.anthropic.com/v1',
    modelName: 'claude-sonnet-5-5',
    modelPlaceholder: 'claude-sonnet-5-5',
  },
};

export const providerOptions: ProviderOption[] = [
  {
    id: 'openai',
    name: 'OpenAI',
    description: 'GPT models through the OpenAI API.',
  },
  {
    id: 'azure-openai',
    name: 'Azure OpenAI',
    description: 'Enterprise AI deployments through Azure.',
  },
  {
    id: 'grok',
    name: 'Grok (xAI)',
    description: 'Grok models through the xAI API.',
  },
  {
    id: 'groq',
    name: 'Groq',
    description: 'Fast hosted open models through GroqCloud.',
  },
  {
    id: 'gemini',
    name: 'Google Gemini',
    description: 'Gemini models for reasoning and multimodal tasks.',
  },
  {
    id: 'anthropic',
    name: 'Claude (Anthropic)',
    description: 'Claude models through the Anthropic API.',
  },
];
