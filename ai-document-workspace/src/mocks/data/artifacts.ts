import type { Artifact } from '../../types/artifact.types';

export const mockArtifacts: Artifact[] = [
  {
    id: 'artifact-001',
    title: 'Q3 Business Performance Report',
    type: 'pdf',
    status: 'completed',
    createdAt: '2026-11-05T08:30:00.000Z',
    templateId: 'template-001',
  },
  {
    id: 'artifact-002',
    title: 'Technical Architecture Proposal',
    type: 'docx',
    status: 'completed',
    createdAt: '2026-11-04T12:00:00.000Z',
    templateId: 'template-003',
  },
  {
    id: 'artifact-003',
    title: 'Financial Analysis',
    type: 'xlsx',
    status: 'generating',
    createdAt: '2026-11-05T10:00:00.000Z',
    templateId: 'template-005',
  },
  {
    id: 'artifact-004',
    title: 'Project Kickoff Presentation',
    type: 'pptx',
    status: 'failed',
    createdAt: '2026-11-03T09:00:00.000Z',
    templateId: 'template-002',
  },
];
