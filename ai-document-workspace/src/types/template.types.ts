export interface DocumentTemplate {
  id: string;
  name: string;
  description: string;
  category: string;
  thumbnail?: string;
  isFeatured: boolean;
  prompt?: string;
}
