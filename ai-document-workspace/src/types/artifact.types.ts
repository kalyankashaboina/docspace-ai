export type ArtifactStatus = 'generating' | 'completed' | 'failed';

export interface Artifact {
  id: string;
  title: string;
  type: 'pdf' | 'docx' | 'xlsx' | 'pptx';
  status: ArtifactStatus;
  createdAt: string;
  templateId?: string;
}
