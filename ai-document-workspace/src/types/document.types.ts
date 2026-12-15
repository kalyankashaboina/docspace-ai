export type DocumentStatus =
  | 'uploading'
  | 'processing'
  | 'extracting'
  | 'chunking'
  | 'embedding'
  | 'indexing'
  | 'ready'
  | 'failed'
  | 'archived';

export interface WorkspaceDocument {
  id: string;
  name: string;
  originalFilename: string;
  mimeType: string;
  fileSize: number;
  status: DocumentStatus;
  uploadedAt: string;
  pageCount?: number;
  error?: string;
}
