import type { DocumentTemplate } from '../../types/template.types';

export const mockTemplates: DocumentTemplate[] = [
  {
    id: 'template-001',
    name: 'Business Report',
    description: 'Professional business performance and insights report.',
    category: 'Business',
    isFeatured: true,
  },
  {
    id: 'template-002',
    name: 'Project Proposal',
    description: 'Structured project scope, objectives and deliverables.',
    category: 'Business',
    isFeatured: true,
  },
  {
    id: 'template-003',
    name: 'Technical Documentation',
    description: 'Technical specifications, architecture and implementation.',
    category: 'Technical',
    isFeatured: true,
  },
  {
    id: 'template-004',
    name: 'Meeting Summary',
    description: 'Meeting notes, decisions and action items.',
    category: 'Productivity',
    isFeatured: false,
  },
  {
    id: 'template-005',
    name: 'Financial Analysis',
    description: 'Financial performance, trends and recommendations.',
    category: 'Finance',
    isFeatured: false,
  },
  {
    id: 'template-006',
    name: 'Research Report',
    description: 'Research findings, evidence and conclusions.',
    category: 'Research',
    isFeatured: false,
  },
];
