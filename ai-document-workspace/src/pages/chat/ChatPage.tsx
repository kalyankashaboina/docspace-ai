import {
  useEffect,
  useMemo,
  useRef,
  useState,
  type ChangeEvent,
  type KeyboardEvent,
  type ReactNode,
} from 'react';

import ReactMarkdown from 'react-markdown';

import remarkGfm from 'remark-gfm';

import {
  Alert,
  Box,
  Button,
  Chip,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Divider,
  IconButton,
  Paper,
  Skeleton,
  Stack,
  TextField,
  Tooltip,
  Typography,
} from '@mui/material';

import {
  Add,
  AttachFile,
  AutoAwesomeRounded,
  Close,
  ContentCopy,
  DeleteOutlined,
  Description,
  EditOutlined,
  CheckCircleOutlineRounded,
  InsertDriveFile,
  PictureAsPdf,
  Send,
  TableChart,
  HourglassEmpty,
  RefreshRounded,
} from '@mui/icons-material';

import Sidebar from '../../components/layout/Sidebar/Sidebar';

import { useNavigate, useSearchParams } from 'react-router-dom';

import ApiErrorAlert from '../../components/common/ApiErrorAlert/ApiErrorAlert';
import env from '../../config/env';
import { providerOptions } from '../../config/providerCatalog';
import {
  useGetDocumentsQuery,
  type BackendDocument,
} from '../../store/api/documentApi';

import {
  useUploadDocumentMutation,
  useGetConversationsQuery,
  useGetConversationMessagesQuery,
  useLazyGetConversationMessagesQuery,
  useCreateConversationMutation,
  useUpdateMessageMutation,
  useDeleteMessageMutation,
  type BackendMessage,
} from '../../store/api/conversationApi';

import type { ChatMessage, MessageAttachment } from '../../types/message.types';
import { useGetProviderConfigQuery } from '../../store/api/providerApi';
import './ChatPage.scss';

const MAX_FILE_SIZE = 20 * 1024 * 1024;

const SUPPORTED_EXTENSIONS = [
  'pdf',

  'doc',

  'docx',

  'txt',

  'md',

  'csv',

  'xls',

  'xlsx',

  'ppt',

  'pptx',
];

const ACCEPTED_FILE_TYPES = SUPPORTED_EXTENSIONS.map(
  (extension) => `.${extension}`,
).join(',');

const SUGGESTIONS = [
  {
    title: 'Summarize a document',

    description: 'Get the key points from a document.',

    prompt: 'Help me summarize a document.',
  },

  {
    title: 'Analyze information',

    description: 'Understand complex information.',

    prompt: 'Help me analyze the information in my documents.',
  },

  {
    title: 'Compare documents',

    description: 'Find similarities and differences.',

    prompt: 'Compare the information in my documents.',
  },

  {
    title: 'Ask a question',

    description: 'Get answers from your documents.',

    prompt: 'I have a question about my documents.',
  },
];

interface PendingAttachment {
  id: string;

  file: File;

  status: 'uploading' | 'uploaded';

  documentId?: string;
}

type AttachmentIngestionStatus =
  'uploading' | 'queued' | 'processing' | 'ready' | 'failed';

function getAttachmentIngestionStatus(
  attachment: PendingAttachment,
  documentsById: Map<string, BackendDocument>,
): AttachmentIngestionStatus {
  if (attachment.status === 'uploading') return 'uploading';

  const document = attachment.documentId
    ? documentsById.get(attachment.documentId)
    : undefined;
  const status = document?.ingestion_status;

  if (status === 'completed') return 'ready';
  if (status === 'failed' || status === 'skipped') return 'failed';
  if (status === 'processing') return 'processing';
  return 'queued';
}

function getAttachmentStatusLabel(
  attachment: PendingAttachment,
  documentsById: Map<string, BackendDocument>,
): string {
  if (attachment.status === 'uploading') return 'Uploading file';

  const document = attachment.documentId
    ? documentsById.get(attachment.documentId)
    : undefined;
  if (!document) return 'Upload received · waiting for status';

  if (
    document.ingestion_status === 'failed' ||
    document.ingestion_status === 'skipped'
  ) {
    return 'Indexing failed';
  }
  if (document.ingestion_status === 'completed') {
    return `Ready · ${formatFileSize(attachment.file.size)}`;
  }
  if (document.ingestion_status === 'queued') {
    return 'Queued · waiting for worker';
  }

  switch (document.ingestion_stage) {
    case 'queued':
      return 'Worker started · preparing document';
    case 'loading':
      return 'Reading document';
    case 'chunking':
      return 'Preparing searchable sections';
    case 'embedding':
      return 'Creating search vectors';
    case 'indexing':
      return 'Saving vectors to Qdrant';
    default:
      return 'Indexing document';
  }
}

function getIngestionProgressMessage(
  document: BackendDocument | undefined,
): string {
  if (!document) {
    return 'Your upload was accepted. Refresh status to see its indexing progress.';
  }

  if (document.ingestion_status === 'queued') {
    return 'Your file is uploaded and waiting for the ingestion worker to pick it up.';
  }
  if (
    document.ingestion_status === 'failed' ||
    document.ingestion_status === 'skipped'
  ) {
    return 'Indexing did not complete. Remove this attachment and upload it again.';
  }

  switch (document.ingestion_stage) {
    case 'queued':
      return 'The worker has picked up your document and is preparing it.';
    case 'loading':
      return 'The worker is reading your document.';
    case 'chunking':
      return 'The document is being split into searchable sections.';
    case 'embedding':
      return 'Search vectors are being created for the document.';
    case 'indexing':
      return 'Search vectors are being saved to your document index.';
    default:
      return 'The worker is preparing your document for chat.';
  }
}

function isStorageHashFilename(filename: string): boolean {
  const basename = filename.replace(/\\/g, '/').split('/').pop() ?? filename;
  return /^[a-f\d]{32,64}(?:\.[\w-]{1,10})?$/i.test(basename);
}

function getCitationDocumentName(
  sourceName: string | undefined,
  document: BackendDocument | undefined,
): string {
  const candidates = [document?.original_filename, document?.name, sourceName];

  for (const candidate of candidates) {
    if (typeof candidate !== 'string') continue;
    const trimmed = candidate.trim();
    if (trimmed && !isStorageHashFilename(trimmed)) return trimmed;
  }

  return 'Uploaded document';
}

function createId(prefix: string): string {
  return `${prefix}-${Date.now()}-${Math.random().toString(36).slice(2, 9)}`;
}

function getUploadErrorMessage(error: unknown): string {
  if (error && typeof error === 'object') {
    if ('data' in error && error.data && typeof error.data === 'object') {
      if ('detail' in error.data && typeof error.data.detail === 'string') {
        return error.data.detail;
      }

      if ('message' in error.data && typeof error.data.message === 'string') {
        return error.data.message;
      }
    }

    if ('error' in error && typeof error.error === 'string') {
      return error.error;
    }
  }

  return 'Unable to upload this file. Please try again.';
}

function mapBackendMessageToChatMessage(message: BackendMessage): ChatMessage {
  return {
    id: message.id,
    conversationId: message.conversation_id,
    role: message.role,
    content: message.content,
    createdAt: message.created_at,
    status: 'completed',
    citations: [],
    attachments: [],
  };
}

function getFileExtension(filename: string): string {
  return filename.split('.').pop()?.toLowerCase() ?? '';
}

function isSupportedFile(file: File): boolean {
  return SUPPORTED_EXTENSIONS.includes(getFileExtension(file.name));
}

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;

  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }

  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function getFileIcon(filename: string) {
  const extension = getFileExtension(filename);

  if (extension === 'pdf') {
    return <PictureAsPdf color="error" />;
  }

  if (['doc', 'docx', 'txt', 'md'].includes(extension)) {
    return <Description color="primary" />;
  }

  if (['xls', 'xlsx', 'csv'].includes(extension)) {
    return <TableChart color="success" />;
  }

  return <InsertDriveFile color="action" />;
}

function formatMessageDate(value: string): string {
  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return '';

  return new Intl.DateTimeFormat('en-IN', {
    hour: 'numeric',

    minute: '2-digit',
  }).format(date);
}

interface MarkdownContentProps {
  content: string;
  onCopy: (content: string) => void;
}

function splitMarkdownTableRow(line: string): string[] | null {
  const trimmed = line.trim();
  const cells: string[] = [];
  let cell = '';

  for (let index = 0; index < trimmed.length; index += 1) {
    const character = trimmed[index];
    if (character === '\\' && trimmed[index + 1] === '|') {
      cell += '|';
      index += 1;
    } else if (character === '|') {
      cells.push(cell.trim());
      cell = '';
    } else {
      cell += character;
    }
  }

  cells.push(cell.trim());
  if (trimmed.startsWith('|')) cells.shift();
  if (trimmed.endsWith('|')) cells.pop();

  return cells.length >= 2 ? cells : null;
}

function isMarkdownTableSeparator(cells: string[]): boolean {
  return cells.every((cell) => /^:?-{3,}:?$/.test(cell.replace(/\s/g, '')));
}

function normalizeAssistantMarkdown(content: string): string {
  const lines = content.replace(/\r\n?/g, '\n').split('\n');
  const normalized: string[] = [];
  let inCodeFence = false;

  for (let index = 0; index < lines.length;) {
    const line = lines[index];
    if (/^\s*(?:`{3,}|~{3,})/.test(line)) {
      inCodeFence = !inCodeFence;
      normalized.push(line);
      index += 1;
      continue;
    }

    if (inCodeFence) {
      normalized.push(line);
      index += 1;
      continue;
    }

    const firstRow = splitMarkdownTableRow(line);
    if (!firstRow || isMarkdownTableSeparator(firstRow)) {
      normalized.push(line.replace(/<br\s*\/?>/gi, '  \n'));
      index += 1;
      continue;
    }

    const rows = [firstRow];
    let cursor = index + 1;
    while (cursor < lines.length) {
      if (!lines[cursor].trim()) {
        let nextRowIndex = cursor;
        while (nextRowIndex < lines.length && !lines[nextRowIndex].trim()) {
          nextRowIndex += 1;
        }
        if (
          nextRowIndex < lines.length &&
          splitMarkdownTableRow(lines[nextRowIndex])
        ) {
          cursor = nextRowIndex;
        } else {
          break;
        }
      }

      const nextRow = splitMarkdownTableRow(lines[cursor]);
      if (!nextRow || nextRow.length !== firstRow.length) break;
      rows.push(nextRow);
      cursor += 1;
    }

    if (rows.length < 2) {
      normalized.push(line.replace(/<br\s*\/?>/gi, '  \n'));
      index += 1;
      continue;
    }

    if (normalized.length && normalized[normalized.length - 1].trim()) {
      normalized.push('');
    }

    const tableRows = rows.map(
      (row) =>
        `| ${row
          .map((cell) => cell.replace(/<br\s*\/?>/gi, ' ').trim())
          .join(' | ')} |`,
    );
    if (!isMarkdownTableSeparator(rows[1])) {
      tableRows.splice(1, 0, `| ${firstRow.map(() => '---').join(' | ')} |`);
    }
    normalized.push(...tableRows);
    index = cursor;
  }

  return normalized.join('\n');
}

function getNodeText(node: ReactNode): string {
  if (typeof node === 'string' || typeof node === 'number') {
    return String(node);
  }

  if (Array.isArray(node)) {
    return node.map(getNodeText).join('');
  }

  if (node && typeof node === 'object' && 'props' in node) {
    return getNodeText(
      (node as { props: { children?: ReactNode } }).props.children,
    );
  }

  return '';
}

function MarkdownContent({ content, onCopy }: MarkdownContentProps) {
  const markdown = useMemo(
    () => normalizeAssistantMarkdown(content),
    [content],
  );

  return (
    <Box
      className="chat-markdown"

      sx={{
        minWidth: 0,

        overflowWrap: 'anywhere',

        lineHeight: 1.7,

        '& > :first-of-type': {
          mt: 0,
        },

        '& > :last-child': {
          mb: 0,
        },

        '& p': {
          my: 1.25,
          '&:first-of-type': { mt: 0 },
        },

        '& h1, & h2, & h3, & h4': {
          fontWeight: 700,

          lineHeight: 1.35,

          mt: 2,

          mb: 1,
        },

        '& h1': { fontSize: '1.5rem' },

        '& h2': { fontSize: '1.3rem' },

        '& h3': { fontSize: '1.12rem' },

        '& h4': { fontSize: '1rem' },

        '& ul, & ol': {
          pl: 2.75,
          my: 1.25,
        },

        '& li': {
          mb: 0.5,
        },

        '& blockquote': {
          m: 0,

          my: 1.5,

          pl: 2,

          borderLeft: '3px solid',

          borderColor: 'primary.main',

          color: 'text.secondary',
        },

        '& a': {
          color: 'primary.main',

          textDecoration: 'underline',

          overflowWrap: 'anywhere',
        },

        '& hr': {
          border: 0,

          borderTop: '1px solid',

          borderColor: 'divider',

          my: 2,
        },

        '& table': {
          display: 'block',
          width: '100%',
          maxWidth: '100%',
          overflowX: 'auto',
          borderCollapse: 'collapse',
          my: 2,
          borderRadius: 1.5,
        },

        '& th, & td': {
          border: '1px solid',

          borderColor: 'divider',

          p: { xs: 0.75, sm: 1 },

          textAlign: 'left',

          minWidth: 100,
        },

        '& th': {
          bgcolor: 'action.hover',

          fontWeight: 700,
        },

        '& :not(pre) > code': {
          px: 0.7,

          py: 0.25,

          borderRadius: 1,

          bgcolor: 'action.hover',

          fontFamily: 'monospace',

          fontSize: '0.875em',
        },

        '& pre': {
          position: 'relative',
          maxWidth: '100%',
          overflowX: 'auto',
          p: 1.75,
          my: 0,
          borderRadius: '0 0 12px 12px',
          bgcolor: 'action.hover',
          border: 0,
          fontFamily: 'monospace',

          fontSize: '0.85rem',

          lineHeight: 1.65,

          '& code': {
            p: 0,

            bgcolor: 'transparent',

            fontFamily: 'inherit',

            fontSize: 'inherit',

            whiteSpace: 'pre',
          },
        },
      }}
    >
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          a: ({ href, children }) => (
            <a href={href} target="_blank" rel="noopener noreferrer">
              {children}
            </a>
          ),

          pre: ({ children }) => {
            const codeNode = Array.isArray(children) ? children[0] : children;
            const codeClass =
              codeNode && typeof codeNode === 'object' && 'props' in codeNode
                ? (codeNode.props as { className?: string }).className
                : undefined;
            const language =
              codeClass?.match(/language-([\w+#.-]+)/)?.[1]?.toUpperCase() ??
              'CODE';

            return (
              <Box
                className="chat-code-block"
                sx={{
                  my: 2,
                  border: 1,
                  borderColor: 'divider',
                  borderRadius: 1.5,
                  bgcolor: 'background.paper',
                }}
              >
                <Stack
                  className="chat-code-block__toolbar"
                  direction="row"
                  sx={{
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    px: 1.5,
                    py: 0.25,
                    borderBottom: 1,
                    borderColor: 'divider',
                    bgcolor: 'action.hover',
                  }}
                >
                  <Typography
                    variant="caption"
                    className="chat-code-block__language"
                  >
                    {language}
                  </Typography>
                  <Tooltip title="Copy code">
                    <IconButton
                      size="small"
                      aria-label={`Copy ${language.toLowerCase()} code`}
                      onClick={() => onCopy(getNodeText(children))}
                    >
                      <ContentCopy fontSize="inherit" />
                    </IconButton>
                  </Tooltip>
                </Stack>
                <pre>{children}</pre>
              </Box>
            );
          },
        }}
      >
        {markdown}
      </ReactMarkdown>
    </Box>
  );
}

function ChatPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const navigate = useNavigate();
  const activeConversationId = searchParams.get('conversationId');
  const isNewConversation = !activeConversationId;
  const {
    data: providerConfigResponse,
    isLoading: isProviderConfigLoading,
    error: providerConfigError,
    refetch: refetchProviderConfig,
  } = useGetProviderConfigQuery();
  const hasProviderConfig = Boolean(providerConfigResponse?.data);
  const providerName =
    providerOptions.find(
      ({ id }) => id === providerConfigResponse?.data?.provider,
    )?.name ?? 'AI provider';

  const {
    data: conversationsResponse,

    isLoading: isConversationsLoading,

    isError: isConversationsError,

    error: conversationsError,

    refetch: refetchConversations,
  } = useGetConversationsQuery();

  const conversations = useMemo(
    () => conversationsResponse?.data ?? [],
    [conversationsResponse?.data],
  );

  const [createConversationMutation] = useCreateConversationMutation();
  const [uploadDocument] = useUploadDocumentMutation();

  const {
    data: documentsResponse,
    isLoading: isDocumentsLoading,
    isFetching: isDocumentsFetching,
    error: documentsError,
    refetch: refetchDocuments,
  } = useGetDocumentsQuery(undefined, {
    refetchOnMountOrArgChange: true,
  });
  const documents = useMemo(
    () => documentsResponse?.data ?? [],
    [documentsResponse?.data],
  );
  const documentsById = useMemo(
    () =>
      new Map(
        documents.map((document): [string, BackendDocument] => [
          document.id,
          document,
        ]),
      ),
    [documents],
  );

  const [updateMessageMutation] = useUpdateMessageMutation();

  const [deleteMessageMutation] = useDeleteMessageMutation();

  const [fetchConversationMessages] = useLazyGetConversationMessagesQuery();

  const [input, setInput] = useState('');

  const [pendingAttachments, setPendingAttachments] = useState<
    PendingAttachment[]
  >([]);

  const attachmentStatuses = useMemo(
    () =>
      pendingAttachments.map((attachment) => ({
        attachment,
        status: getAttachmentIngestionStatus(attachment, documentsById),
      })),
    [pendingAttachments, documentsById],
  );
  const hasUnreadyAttachment = attachmentStatuses.some(
    ({ status }) => status !== 'ready',
  );
  const hasFailedAttachment = attachmentStatuses.some(
    ({ status }) => status === 'failed',
  );
  const hasDocumentsIngestionWork = documents.some(
    (document) =>
      document.status === 'active' &&
      (document.ingestion_status === 'queued' ||
        document.ingestion_status === 'processing'),
  );
  const activeIngestionDocument = documents.find(
    (document) =>
      document.status === 'active' &&
      (document.ingestion_status === 'queued' ||
        document.ingestion_status === 'processing'),
  );
  const attachedIngestionDocument = pendingAttachments
    .map((attachment) =>
      attachment.documentId
        ? documentsById.get(attachment.documentId)
        : undefined,
    )
    .find(
      (document) =>
        document?.ingestion_status === 'queued' ||
        document?.ingestion_status === 'processing',
    );
  const statusDocument = attachedIngestionDocument ?? activeIngestionDocument;
  const isAttachmentUploadInProgress = attachmentStatuses.some(
    ({ status }) => status === 'uploading',
  );
  const isDocumentStatusLoading = isDocumentsLoading && !documentsResponse;
  const isDocumentReadinessBlocked =
    hasDocumentsIngestionWork ||
    hasUnreadyAttachment ||
    isDocumentStatusLoading;

  const [attachmentError, setAttachmentError] = useState<string | null>(null);

  const [copyError, setCopyError] = useState<string | null>(null);

  const [isSending, setIsSending] = useState(false);

  const [streamError, setStreamError] = useState<string | null>(null);

  const [optimisticMessages, setOptimisticMessages] = useState<ChatMessage[]>(
    [],
  );

  const [streamingContent, setStreamingContent] = useState('');
  const streamingBufferRef = useRef('');
  const streamingRenderFrameRef = useRef<number | null>(null);

  const queueStreamingToken = (token: string) => {
    streamingBufferRef.current += token;
    if (streamingRenderFrameRef.current !== null) return;

    streamingRenderFrameRef.current = requestAnimationFrame(() => {
      streamingRenderFrameRef.current = null;
      setStreamingContent(streamingBufferRef.current);
    });
  };

  const flushStreamingContent = (content?: string) => {
    if (content !== undefined) streamingBufferRef.current = content;
    if (streamingRenderFrameRef.current !== null) {
      cancelAnimationFrame(streamingRenderFrameRef.current);
      streamingRenderFrameRef.current = null;
    }
    setStreamingContent(streamingBufferRef.current);
  };

  const resetStreamingContent = () => {
    streamingBufferRef.current = '';
    if (streamingRenderFrameRef.current !== null) {
      cancelAnimationFrame(streamingRenderFrameRef.current);
      streamingRenderFrameRef.current = null;
    }
    setStreamingContent('');
  };

  const [editingMessageId, setEditingMessageId] = useState<string | null>(null);

  const [messageToDelete, setMessageToDelete] = useState<ChatMessage | null>(
    null,
  );

  const fileInputRef = useRef<HTMLInputElement>(null);

  const messagesEndRef = useRef<HTMLDivElement>(null);

  const composerRef = useRef<HTMLDivElement>(null);

  const activeConversation = useMemo(
    () =>
      conversations.find(
        (conversation) => conversation.id === activeConversationId,
      ),

    [conversations, activeConversationId],
  );

  // Only fetch messages for conversations returned by the backend.

  // Local-only draft conversations do not trigger a backend messages query.

  const {
    currentData: messagesResponse,
    isFetching: isMessagesFetching,
    isError: isMessagesError,
    error: messagesError,
    refetch: refetchMessages,
  } = useGetConversationMessagesQuery(activeConversationId ?? '', {
    // The conversation ID alone is sufficient to load its messages.
    // Do not wait for the conversations list to contain this conversation.
    skip: !activeConversationId,
    // Fetch again whenever the user selects a conversation, even if cached.
    refetchOnMountOrArgChange: true,
  });

  const fetchedMessages = useMemo(
    () => (messagesResponse?.data ?? []).map(mapBackendMessageToChatMessage),
    [messagesResponse],
  );

  const messages = useMemo(() => {
    if (!activeConversationId) return [];

    if (activeConversation) {
      const mergedMessages = [...fetchedMessages];

      optimisticMessages.forEach((optimisticMessage) => {
        const existingIndex = mergedMessages.findIndex(
          (message) =>
            message.role === optimisticMessage.role &&
            message.content.trim() === optimisticMessage.content.trim(),
        );

        if (existingIndex >= 0) {
          if ((optimisticMessage.citations?.length ?? 0) > 0) {
            mergedMessages[existingIndex] = {
              ...mergedMessages[existingIndex],

              citations: optimisticMessage.citations,
            };
          }

          return;
        }

        mergedMessages.push(optimisticMessage);
      });

      return mergedMessages;
    }

    return fetchedMessages;
  }, [
    activeConversationId,

    activeConversation,

    fetchedMessages,

    optimisticMessages,
  ]);

  const isWelcomeScreen = isNewConversation || !activeConversationId;
  const isWorkspaceLoading = isProviderConfigLoading || isConversationsLoading;

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: 'smooth',

      block: 'end',
    });
  }, [messages.length, activeConversationId, streamingContent]);

  useEffect(
    () => () => {
      if (streamingRenderFrameRef.current !== null) {
        cancelAnimationFrame(streamingRenderFrameRef.current);
      }
    },
    [],
  );

  const handleOpenFilePicker = () => {
    setAttachmentError(null);

    fileInputRef.current?.click();
  };

  const handleFileSelection = async (event: ChangeEvent<HTMLInputElement>) => {
    const selectedFiles = Array.from(event.target.files ?? []);

    if (!selectedFiles.length) return;
    event.target.value = '';

    const validFiles: PendingAttachment[] = [];

    const errors: string[] = [];
    const uploadErrors: string[] = [];

    selectedFiles.forEach((file) => {
      if (!isSupportedFile(file)) {
        errors.push(`${file.name}: unsupported file format.`);

        return;
      }

      if (file.size > MAX_FILE_SIZE) {
        errors.push(`${file.name}: exceeds the 20 MB file size limit.`);

        return;
      }

      if (file.size === 0) {
        errors.push(`${file.name}: empty files cannot be uploaded.`);
        return;
      }

      const isDuplicate =
        pendingAttachments.some(
          (attachment) =>
            attachment.file.name === file.name &&
            attachment.file.size === file.size &&
            attachment.file.lastModified === file.lastModified,
        ) ||
        validFiles.some(
          (attachment) =>
            attachment.file.name === file.name &&
            attachment.file.size === file.size &&
            attachment.file.lastModified === file.lastModified,
        );

      if (isDuplicate) return;

      validFiles.push({
        id: createId('attachment'),
        file,
        status: 'uploading',
      });
    });

    if (validFiles.length) {
      setPendingAttachments((current) => [...current, ...validFiles]);

      await Promise.all(
        validFiles.map(async (attachment) => {
          try {
            const response = await uploadDocument({
              file: attachment.file,
            }).unwrap();
            setPendingAttachments((current) =>
              current.map((item) =>
                item.id === attachment.id
                  ? {
                      ...item,
                      status: 'uploaded',
                      documentId: response.data.document.id,
                    }
                  : item,
              ),
            );
          } catch (error) {
            setPendingAttachments((current) =>
              current.filter((item) => item.id !== attachment.id),
            );
            uploadErrors.push(
              `${attachment.file.name}: ${getUploadErrorMessage(error)}`,
            );
          }
        }),
      );
    }

    const allErrors = [...errors, ...uploadErrors];
    setAttachmentError(allErrors.length ? allErrors.join(' ') : null);
  };

  const handleRemoveAttachment = (attachmentId: string) => {
    setPendingAttachments((current) =>
      current.filter((attachment) => attachment.id !== attachmentId),
    );

    setAttachmentError(null);
  };

  const handleNewChat = () => {
    setOptimisticMessages([]);

    resetStreamingContent();

    setStreamError(null);

    setSearchParams({});

    setInput('');

    setPendingAttachments([]);

    setAttachmentError(null);

    setCopyError(null);

    setEditingMessageId(null);
  };

  const handleCopyMessage = async (content: string) => {
    try {
      await navigator.clipboard.writeText(content);

      setCopyError(null);
    } catch {
      setCopyError('Unable to copy this message.');
    }
  };

  const handleEditMessage = (message: ChatMessage) => {
    if (message.role !== 'user') return;

    setEditingMessageId(message.id);

    setInput(message.content);

    setPendingAttachments([]);

    setAttachmentError(null);

    requestAnimationFrame(() => {
      composerRef.current?.scrollIntoView({
        behavior: 'smooth',

        block: 'nearest',
      });
    });
  };

  const handleCancelEdit = () => {
    setEditingMessageId(null);

    setInput('');

    setPendingAttachments([]);

    setAttachmentError(null);
  };

  const handleDeleteMessage = async () => {
    if (!messageToDelete) return;

    const target = messageToDelete;

    try {
      await deleteMessageMutation({
        conversationId: target.conversationId,

        messageId: target.id,
      }).unwrap();

      await refetchMessages();

      if (editingMessageId === target.id) {
        handleCancelEdit();
      }

      setMessageToDelete(null);
    } catch (error) {
      setStreamError(
        error instanceof Error
          ? error.message
          : 'Unable to delete this message. Please try again.',
      );
    }
  };

  const handleSend = async () => {
    const content = input.trim();

    if (!content) return;
    if (isSending) return;
    if (isProviderConfigLoading) return;
    if (!hasProviderConfig) {
      setStreamError(
        'Configure a model provider and credentials before starting an AI chat.',
      );
      return;
    }

    if (!editingMessageId && isDocumentReadinessBlocked) {
      return;
    }

    setIsSending(true);

    setStreamError(null);

    setCopyError(null);

    resetStreamingContent();

    setOptimisticMessages([]);

    setInput('');

    try {
      // Editing is a persisted PATCH operation; it does not start a new stream.

      if (editingMessageId) {
        if (!activeConversationId) {
          throw new Error('No active conversation was selected.');
        }

        await updateMessageMutation({
          conversationId: activeConversationId,

          messageId: editingMessageId,

          body: { content },
        }).unwrap();

        setEditingMessageId(null);

        setInput('');

        setOptimisticMessages([]);

        await fetchConversationMessages(activeConversationId).unwrap();

        await refetchConversations();

        return;
      }

      // A new chat is created on the backend before its first message is streamed.

      let conversationId = activeConversationId;

      if (!conversationId || isNewConversation || !activeConversation) {
        const createdConversation = await createConversationMutation({
          title: content.length > 45 ? `${content.slice(0, 45)}...` : content,
        }).unwrap();

        conversationId = createdConversation.data.id;

        setSearchParams({ conversationId });
      }

      setOptimisticMessages([
        {
          id: createId('optimistic-user'),

          conversationId,

          role: 'user',

          content,

          createdAt: new Date().toISOString(),

          status: 'completed',

          citations: [],

          attachments: [],
        },
      ]);

      const baseUrl = env.API_BASE_URL.replace(/\/+$/, '');

      const streamUrl = `${baseUrl}/conversations/${encodeURIComponent(conversationId)}/messages/stream`;

      const response = await fetch(streamUrl, {
        method: 'POST',

        credentials: 'include',

        headers: {
          Accept: 'text/event-stream',

          'Content-Type': 'application/json',

          'Cache-Control': 'no-cache',
        },

        // Assumption: the FastAPI request model accepts {"content": "..."}.

        body: JSON.stringify({ content }),
      });

      if (!response.ok) {
        let detail = `Message request failed (${response.status}).`;

        if (response.status === 409) {
          await refetchProviderConfig();
        }

        try {
          const errorBody = await response.json();

          const apiDetail =
            errorBody?.detail ?? errorBody?.message ?? errorBody?.error;

          if (typeof apiDetail === 'string') detail = apiDetail;
          else if (apiDetail !== undefined) detail = JSON.stringify(apiDetail);
        } catch {
          // Keep the status-based message when the error body isn't JSON.
        }

        if (response.status === 401) {
          throw new Error(
            'Your session has expired. Sign in again to continue.',
          );
        }

        if (response.status === 403) {
          throw new Error(
            'You do not have permission to send messages in this conversation.',
          );
        }

        throw new Error(detail);
      }

      const contentType = response.headers.get('content-type') ?? '';

      if (!contentType.includes('text/event-stream')) {
        throw new Error(
          `Expected text/event-stream but received "${contentType || 'unknown'}".`,
        );
      }

      if (!response.body)
        throw new Error('The server returned an empty response stream.');

      const reader = response.body.getReader();

      const decoder = new TextDecoder();

      let buffer = '';

      let receivedText = false;

      let receivedDoneEvent = false;

      let finalAnswer = '';

      let finalSources: Array<{
        document_id: string;

        document_version?: number;

        chunk_id?: string;

        file_name?: string;

        score?: number;
      }> = [];

      const processFrame = (frame: string) => {
        const dataLines: string[] = [];

        for (const line of frame.split(/\r?\n/)) {
          if (!line || line.startsWith(':')) continue;

          // The current FastAPI implementation emits `event: message`.

          // The semantic event type is inside the JSON data as `type`.

          if (line.startsWith('data:')) {
            dataLines.push(line.slice(5).replace(/^ /, ''));
          }
        }

        if (!dataLines.length) return;

        const rawData = dataLines.join('\n').trim();

        if (!rawData || rawData === '[DONE]') return;

        let payload: Record<string, unknown>;

        try {
          const parsed: unknown = JSON.parse(rawData);

          if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
            throw new Error('The SSE data payload must be a JSON object.');
          }

          payload = parsed as Record<string, unknown>;
        } catch (error) {
          if (error instanceof SyntaxError) {
            throw new Error(
              `Invalid JSON in SSE message: ${rawData.slice(0, 160)}`,
              { cause: error },
            );
          }

          throw error;
        }

        const eventType = payload.type;

        if (eventType === 'start') {
          return;
        }

        if (eventType === 'token') {
          const token = payload.content;

          if (typeof token !== 'string') {
            throw new Error(
              'Received a token event without a string "content" field.',
            );
          }

          receivedText = true;

          queueStreamingToken(token);

          return;
        }

        if (eventType === 'done') {
          receivedDoneEvent = true;

          if (typeof payload.answer === 'string') {
            finalAnswer = payload.answer;

            receivedText = receivedText || finalAnswer.length > 0;

            // Use the backend's authoritative final answer. This also protects

            // against any discrepancy between concatenated tokens and answer.

            flushStreamingContent(finalAnswer);
          }

          if (Array.isArray(payload.sources)) {
            finalSources = payload.sources.filter(
              (
                source,
              ): source is {
                document_id: string;

                document_version?: number;

                chunk_id?: string;

                file_name?: string;

                score?: number;
              } =>
                Boolean(source) &&
                typeof source === 'object' &&
                !Array.isArray(source),
            );
          }

          return;
        }

        if (eventType === 'error') {
          const errorMessage =
            typeof payload.message === 'string'
              ? payload.message
              : typeof payload.error === 'string'
                ? payload.error
                : 'The server reported a streaming error.';

          throw new Error(errorMessage);
        }

        // Do not silently interpret unknown event types as assistant text.

        throw new Error(
          `Unsupported SSE event type: ${String(eventType ?? 'missing')}`,
        );
      };

      while (true) {
        const { value, done } = await reader.read();

        if (done) {
          buffer += decoder.decode();

          break;
        }

        buffer += decoder.decode(value, { stream: true });

        // SSE frames are separated by an empty line. This handles both LF and CRLF.

        const frames = buffer.split(/\r?\n\r?\n/);

        buffer = frames.pop() ?? '';

        for (const frame of frames) {
          processFrame(frame);
        }
      }

      if (buffer.trim()) {
        processFrame(buffer);
      }

      if (!receivedDoneEvent) {
        throw new Error(
          'The stream closed without a "done" event. The backend should emit type="done" after the final token.',
        );
      }

      if (!receivedText || !finalAnswer.trim()) {
        throw new Error('The stream completed without a final answer.');
      }

      // Convert the backend source objects into the citation shape already

      // consumed by this ChatPage. The backend does not currently send page numbers.

      const uniqueSources = new Map<string, (typeof finalSources)[number]>();
      finalSources.forEach((source) => {
        if (
          typeof source.document_id === 'string' &&
          source.document_id.trim() &&
          !uniqueSources.has(source.document_id)
        ) {
          uniqueSources.set(source.document_id, source);
        }
      });

      const assistantCitations = [...uniqueSources].map(
        ([documentId, source]) => {
          const documentName = getCitationDocumentName(
            source.file_name,
            documentsById.get(documentId),
          );
          return {
            id: documentId,
            documentId,
            documentName,
            excerpt: '',
          };
        },
      );

      const refreshedResponse =
        await fetchConversationMessages(conversationId).unwrap();

      const refreshedMessages = (refreshedResponse.data ?? []).map(
        mapBackendMessageToChatMessage,
      );

      const userAlreadyInServerHistory = refreshedMessages.some(
        (message) =>
          message.role === 'user' && message.content.trim() === content,
      );

      // Keep one local assistant record with citations. The messages selector

      // merges it into server history by role/content, so it cannot create a

      // second bubble if the GET response already contains the final answer.

      const completedOptimisticMessages: ChatMessage[] = [];

      if (!userAlreadyInServerHistory) {
        completedOptimisticMessages.push({
          id: createId('optimistic-user'),

          conversationId,

          role: 'user',

          content,

          createdAt: new Date().toISOString(),

          status: 'completed',

          citations: [],

          attachments: [],
        });
      }

      completedOptimisticMessages.push({
        id: createId('optimistic-assistant'),

        conversationId,

        role: 'assistant',

        content: finalAnswer,

        createdAt: new Date().toISOString(),

        status: 'completed',

        citations: assistantCitations,

        attachments: [],
      });

      setOptimisticMessages(completedOptimisticMessages);

      resetStreamingContent();

      setPendingAttachments([]);

      setAttachmentError(null);
    } catch (error) {
      setStreamError(
        error instanceof Error
          ? error.message
          : 'Unable to send the message. Please try again.',
      );

      setInput(content);

      setOptimisticMessages([]);

      resetStreamingContent();
    } finally {
      setIsSending(false);
    }
  };

  const handleInputKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();

      handleSend();
    }
  };

  const handleSuggestionClick = (prompt: string) => {
    setInput(prompt);
  };

  const renderAttachmentPreview = (attachment: PendingAttachment) => {
    const ingestionStatus = getAttachmentIngestionStatus(
      attachment,
      documentsById,
    );
    const isWorking =
      ingestionStatus === 'uploading' ||
      ingestionStatus === 'queued' ||
      ingestionStatus === 'processing';
    const statusLabel = getAttachmentStatusLabel(attachment, documentsById);

    return (
      <Paper
        key={attachment.id}

        variant="outlined"

        sx={{
          display: 'flex',

          alignItems: 'center',

          gap: 1,

          p: 1,

          minWidth: 0,

          maxWidth: 260,

          borderRadius: 2,
        }}
      >
        {getFileIcon(attachment.file.name)}

        <Box sx={{ minWidth: 0, flex: 1 }}>
          <Typography
            variant="body2"

            noWrap

            title={attachment.file.name}

            sx={{ fontWeight: 600 }}
          >
            {attachment.file.name}
          </Typography>

          <Stack direction="row" spacing={0.75} sx={{ alignItems: 'center' }}>
            {isWorking && <CircularProgress size={12} />}
            <Typography
              variant="caption"
              color={
                ingestionStatus === 'failed' ? 'error.main' : 'text.secondary'
              }
            >
              {statusLabel}
            </Typography>
          </Stack>
        </Box>

        <Tooltip title="Remove attachment">
          <IconButton
            size="small"

            aria-label={`Remove ${attachment.file.name}`}

            onClick={() => handleRemoveAttachment(attachment.id)}
          >
            <Close fontSize="small" />
          </IconButton>
        </Tooltip>
      </Paper>
    );
  };

  const renderSentAttachment = (attachment: MessageAttachment) => (
    <Paper
      key={attachment.id}

      variant="outlined"

      sx={{
        display: 'flex',

        alignItems: 'center',

        gap: 1,

        p: 1,

        minWidth: 0,

        maxWidth: 260,

        borderRadius: 2,

        bgcolor: 'background.paper',

        color: 'text.primary',
      }}
    >
      {getFileIcon(attachment.name)}

      <Box sx={{ minWidth: 0 }}>
        <Typography
          variant="body2"

          noWrap

          title={attachment.name}

          sx={{ fontWeight: 600 }}
        >
          {attachment.name}
        </Typography>

        <Typography variant="caption" color="text.secondary">
          {formatFileSize(attachment.size)}
        </Typography>
      </Box>
    </Paper>
  );

  const renderMessageActions = (message: ChatMessage) => {
    const isUser = message.role === 'user';

    return (
      <Stack
        className={`chat-message-actions${isUser ? ' chat-message-actions--user' : ''}`}
        direction="row"
        spacing={0.5}
        sx={{
          justifyContent: isUser ? 'flex-end' : 'flex-start',

          alignItems: 'center',
          color: 'text.secondary',
        }}
      >
        <Tooltip title="Copy message">
          <IconButton
            size="small"

            onClick={() => handleCopyMessage(message.content)}

            aria-label="Copy message"
          >
            <ContentCopy fontSize="small" />
          </IconButton>
        </Tooltip>

        {isUser && (
          <Tooltip title="Edit message">
            <IconButton
              size="small"

              onClick={() => handleEditMessage(message)}

              aria-label="Edit message"
            >
              <EditOutlined fontSize="small" />
            </IconButton>
          </Tooltip>
        )}

        <Tooltip title="Delete message">
          <IconButton
            size="small"

            color="error"

            onClick={() => setMessageToDelete(message)}

            aria-label="Delete message"
          >
            <DeleteOutlined fontSize="small" />
          </IconButton>
        </Tooltip>
      </Stack>
    );
  };

  const renderMessage = (message: ChatMessage) => {
    const isUser = message.role === 'user';
    const isSystem = message.role === 'system';
    const citationsByDocument = new Map<
      string,
      NonNullable<ChatMessage['citations']>[number]
    >();
    message.citations?.forEach((citation) => {
      if (
        !citation.documentId ||
        citationsByDocument.has(citation.documentId)
      ) {
        return;
      }

      citationsByDocument.set(citation.documentId, {
        ...citation,
        documentName: getCitationDocumentName(
          citation.documentName,
          documentsById.get(citation.documentId),
        ),
      });
    });
    const citations = [...citationsByDocument.values()];

    return (
      <Box
        key={message.id}
        className={`chat-message chat-message--${message.role}`}
        sx={{
          display: 'flex',
          justifyContent: isUser ? 'flex-end' : 'flex-start',

          width: '100%',
        }}
      >
        <Box
          className="chat-message__content"
          sx={{
            maxWidth: isUser
              ? { xs: '92%', sm: '78%', md: '72%' }
              : { xs: '100%', sm: '100%', md: '96%' },
            minWidth: 0,
            width: isUser || isSystem ? 'fit-content' : '100%',
          }}
        >
          {!isUser && !isSystem && (
            <Stack
              className="chat-message__identity"
              direction="row"
              spacing={0.75}
              sx={{ alignItems: 'center', color: 'text.secondary' }}
            >
              <AutoAwesomeRounded color="primary" sx={{ fontSize: 17 }} />
              <Typography variant="caption" sx={{ fontWeight: 700 }}>
                DocSpace
              </Typography>
              <Typography variant="caption" color="text.secondary">
                {formatMessageDate(message.createdAt)}
              </Typography>
            </Stack>
          )}
          <Paper
            className={`chat-message__surface${isUser ? ' chat-message__surface--user' : ''}`}
            elevation={0}
            sx={{
              p: isUser ? { xs: 1.25, sm: 1.5 } : { xs: 1.5, sm: 2 },
              borderRadius: isUser
                ? '20px 20px 6px 20px'
                : '6px 20px 20px 20px',
              bgcolor: isUser ? 'action.selected' : 'background.paper',
              color: 'text.primary',
              border: 1,
              borderColor: isUser ? 'transparent' : 'divider',
              minWidth: 0,
              boxShadow: isUser ? 'none' : '0 2px 12px rgba(20, 32, 54, 0.045)',
            }}
          >
            {message.content && (
              <MarkdownContent
                content={message.content}

                onCopy={handleCopyMessage}
              />
            )}

            {!!message.attachments?.length && (
              <Stack spacing={1} sx={{ mt: message.content ? 1.5 : 0 }}>
                {message.attachments.map(renderSentAttachment)}
              </Stack>
            )}

            <Typography
              variant="caption"
              className="chat-message__timestamp"
              sx={{
                display: isUser ? 'block' : 'none',
                mt: 0.75,
                textAlign: 'right',
                color: 'text.secondary',
              }}
            >
              {formatMessageDate(message.createdAt)}
            </Typography>
          </Paper>

          {!!citations.length && (
            <Stack
              className="chat-message__sources"
              direction="row"
              sx={{ gap: 0.75, flexWrap: 'wrap' }}
            >
              {citations.map((citation) => {
                const label = citation.pageNumber
                  ? `${citation.documentName} · Page ${citation.pageNumber}`
                  : citation.documentName;
                return (
                  <Tooltip key={citation.documentId} title={`Source: ${label}`}>
                    <Chip
                      size="small"
                      icon={<InsertDriveFile fontSize="small" />}
                      aria-label={`Source document: ${label}`}
                      label={label}
                      sx={{
                        maxWidth: { xs: 240, sm: 340 },
                        height: 28,
                        borderRadius: 2,
                        bgcolor: 'action.hover',
                        borderColor: 'divider',
                        color: 'text.secondary',
                        '&:hover': {
                          bgcolor: 'action.selected',
                          borderColor: 'primary.light',
                        },
                        '& .MuiChip-icon': {
                          color: 'text.secondary',
                        },
                        '& .MuiChip-label': {
                          overflow: 'hidden',
                          textOverflow: 'ellipsis',
                        },
                      }}
                    />
                  </Tooltip>
                );
              })}
            </Stack>
          )}

          {message.status === 'error' && (
            <Chip
              size="small"

              color="error"

              label="Response failed"

              sx={{ mt: 0.5 }}
            />
          )}

          {renderMessageActions(message)}
        </Box>
      </Box>
    );
  };

  return (
    <Box
      className="chat-page"
      sx={{
        display: 'flex',

        height: '100dvh',

        width: '100%',

        overflow: 'hidden',

        bgcolor: 'background.default',
      }}
    >
      <Sidebar />

      <Box
        component="main"
        className="chat-page__main"
        sx={{
          display: 'flex',

          flexDirection: 'column',

          flex: 1,

          minWidth: 0,

          height: '100%',
        }}
      >
        <Box
          className="chat-page__header"
          sx={{
            height: 64,

            px: { xs: 2, md: 3 },

            display: 'flex',

            alignItems: 'center',

            justifyContent: 'space-between',

            borderBottom: 1,

            borderColor: 'divider',

            flexShrink: 0,
            bgcolor: 'background.paper',
          }}
        >
          <Box sx={{ minWidth: 0 }}>
            <Typography variant="subtitle1" noWrap sx={{ fontWeight: 600 }}>
              {activeConversation?.title || 'New chat'}
            </Typography>

            <Typography variant="caption" color="text.secondary">
              Answers grounded in your documents
            </Typography>
          </Box>

          <Stack direction="row" spacing={1} sx={{ alignItems: 'center' }}>
            {hasProviderConfig && (
              <Tooltip
                title={`Connected to ${providerName}. Open settings to change it.`}
              >
                <Chip
                  size="small"
                  color="success"
                  variant="outlined"
                  icon={<CheckCircleOutlineRounded />}
                  label="AI ready"
                  onClick={() => navigate('/settings')}
                  clickable
                  sx={{ display: { xs: 'none', sm: 'inline-flex' } }}
                />
              </Tooltip>
            )}

            {!isWelcomeScreen &&
              !hasProviderConfig &&
              !isProviderConfigLoading &&
              !providerConfigError && (
                <Tooltip title="Choose and verify a model provider">
                  <Button
                    size="small"
                    variant="outlined"
                    onClick={() => navigate('/setup/provider')}
                  >
                    Connect AI
                  </Button>
                </Tooltip>
              )}

            <Tooltip title="Start a new conversation">
              <Button
                size="small"
                variant="outlined"
                startIcon={<Add />}
                onClick={handleNewChat}
              >
                New chat
              </Button>
            </Tooltip>
          </Stack>
        </Box>

        <Box
          className="chat-scroll-area"
          sx={{
            flex: 1,

            minHeight: 0,

            overflowY: 'auto',

            px: { xs: 2, sm: 3, md: 4 },

            py: 2,
          }}
        >
          {isConversationsError && (
            <Box sx={{ maxWidth: 960, mx: 'auto', mb: 2 }}>
              <ApiErrorAlert
                error={conversationsError}

                onRetry={refetchConversations}
              />
            </Box>
          )}

          {isWorkspaceLoading ? (
            <Box
              className="chat-state chat-state--loading"
              role="status"
              aria-live="polite"
            >
              <Box className="chat-state__loader">
                <CircularProgress size={30} />
              </Box>
              <Typography variant="h6" sx={{ fontWeight: 700 }}>
                Preparing your workspace
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Loading your conversations and model settings…
              </Typography>
            </Box>
          ) : isWelcomeScreen && providerConfigError ? (
            <Box sx={{ maxWidth: 680, mx: 'auto', my: 'auto', width: '100%' }}>
              <ApiErrorAlert
                error={providerConfigError}
                onRetry={() => {
                  void refetchProviderConfig();
                }}
              />
            </Box>
          ) : isWelcomeScreen && !hasProviderConfig ? (
            <Box className="chat-welcome chat-welcome--setup">
              <Paper
                className="chat-welcome__setup-card"
                variant="outlined"
                sx={{
                  width: '100%',
                  maxWidth: 680,
                  mx: 'auto',
                  p: { xs: 3, sm: 4 },
                  borderRadius: 4,
                  textAlign: 'center',
                  bgcolor: 'background.paper',
                  boxShadow: '0 12px 40px rgba(20, 32, 54, 0.06)',
                }}
              >
                <Box className="chat-welcome__setup-icon">
                  <AutoAwesomeRounded color="primary" />
                </Box>
                <Chip
                  label="One-time setup"
                  color="primary"
                  variant="outlined"
                  size="small"
                  sx={{ mb: 2 }}
                />
                <Typography
                  variant="h4"
                  sx={{
                    mb: 1.25,
                    fontWeight: 750,
                    letterSpacing: '-0.035em',
                  }}
                >
                  Connect a model to start chatting
                </Typography>
                <Typography
                  variant="body1"
                  color="text.secondary"
                  sx={{ maxWidth: 520, mx: 'auto', mb: 3 }}
                >
                  Choose a provider and verify your credentials. Then ask
                  questions about your files or upload documents while
                  processing continues in the background.
                </Typography>
                <Stack
                  direction={{ xs: 'column', sm: 'row' }}
                  spacing={1.25}
                  sx={{ justifyContent: 'center' }}
                >
                  <Button
                    variant="contained"
                    startIcon={<AutoAwesomeRounded />}
                    onClick={() => navigate('/setup/provider')}
                  >
                    Configure model
                  </Button>
                  <Button
                    variant="outlined"
                    startIcon={<AttachFile />}
                    onClick={handleOpenFilePicker}
                  >
                    Upload a document
                  </Button>
                </Stack>
                <Typography
                  variant="caption"
                  color="text.secondary"
                  sx={{ display: 'block', mt: 2.5 }}
                >
                  Your provider key is encrypted before it is saved.
                </Typography>
              </Paper>
            </Box>
          ) : isWelcomeScreen ? (
            <Box
              className="chat-welcome"
              sx={{
                maxWidth: 960,

                minHeight: '100%',

                mx: 'auto',

                display: 'flex',

                flexDirection: 'column',

                justifyContent: 'center',

                pb: 4,
              }}
            >
              <Typography
                variant="h4"

                sx={{
                  mb: 1,

                  fontWeight: 700,

                  textAlign: 'center',
                }}
              >
                What would you like to discover?
              </Typography>

              <Typography
                variant="body1"

                color="text.secondary"

                sx={{
                  mb: 4,

                  textAlign: 'center',
                }}
              >
                Ask questions grounded in your files, summarize key ideas, or
                compare information across documents.
              </Typography>

              <Box
                sx={{
                  display: 'grid',

                  gridTemplateColumns: {
                    xs: '1fr',

                    sm: 'repeat(2, 1fr)',
                  },

                  gap: 2,
                }}
              >
                {SUGGESTIONS.map((suggestion) => (
                  <Tooltip key={suggestion.title} title="Use this prompt">
                    <Paper
                      component="button"
                      type="button"
                      className="chat-welcome__suggestion"
                      aria-label={`Use suggestion: ${suggestion.title}`}
                      variant="outlined"
                      onClick={() => handleSuggestionClick(suggestion.prompt)}
                      sx={{
                        width: '100%',
                        p: 2,
                        borderRadius: 3,
                        bgcolor: 'background.paper',
                        font: 'inherit',
                        cursor: 'pointer',
                        '&:hover': {
                          borderColor: 'primary.main',
                          bgcolor: 'action.hover',
                        },
                      }}
                    >
                      <Typography sx={{ mb: 0.5, fontWeight: 600 }}>
                        {suggestion.title}
                      </Typography>

                      <Typography variant="body2" color="text.secondary">
                        {suggestion.description}
                      </Typography>
                    </Paper>
                  </Tooltip>
                ))}
              </Box>
            </Box>
          ) : (
            <Stack
              className="chat-message-list"
              spacing={3}
              sx={{
                maxWidth: 960,
                mx: 'auto',
              }}
            >
              {activeConversationId && isMessagesFetching ? (
                <Box
                  sx={{
                    width: '100%',
                    maxWidth: 820,
                    mx: 'auto',
                    py: 2,
                  }}
                  role="status"
                  aria-label="Loading conversation"
                >
                  <Stack spacing={2.5}>
                    <Skeleton
                      variant="rounded"
                      width="68%"
                      height={84}
                      sx={{ borderRadius: 3 }}
                    />
                    <Skeleton
                      variant="rounded"
                      width="42%"
                      height={54}
                      sx={{ ml: 'auto', borderRadius: 3 }}
                    />
                    <Skeleton
                      variant="rounded"
                      width="82%"
                      height={112}
                      sx={{ borderRadius: 3 }}
                    />
                  </Stack>
                </Box>
              ) : activeConversationId && isMessagesError ? (
                <ApiErrorAlert
                  error={messagesError}

                  onRetry={refetchMessages}
                />
              ) : activeConversationId && messages.length === 0 ? (
                <Typography
                  color="text.secondary"

                  sx={{ py: 5, textAlign: 'center' }}
                >
                  No messages in this conversation yet.
                </Typography>
              ) : (
                <>
                  {messages.map(renderMessage)}

                  {isSending && (
                    <Box
                      sx={{
                        display: 'flex',

                        justifyContent: 'flex-start',

                        width: '100%',
                      }}
                    >
                      <Paper
                        className="chat-message__surface chat-message__surface--streaming"
                        variant="outlined"
                        sx={{
                          width: '100%',
                          maxWidth: { xs: '100%', sm: '100%', md: '96%' },
                          p: { xs: 1.5, sm: 2 },
                          borderColor: 'divider',
                          borderRadius: '6px 20px 20px 20px',
                          bgcolor: 'background.paper',
                          minWidth: 0,
                          boxShadow: '0 2px 12px rgba(20, 32, 54, 0.045)',
                        }}
                      >
                        <Stack
                          className="chat-message__identity"
                          direction="row"
                          spacing={0.75}
                          sx={{
                            alignItems: 'center',
                            px: { xs: 1.25, sm: 0 },
                            mb: 0.75,
                            color: 'text.secondary',
                          }}
                        >
                          <AutoAwesomeRounded
                            color="primary"
                            sx={{ fontSize: 17 }}
                          />
                          <Typography
                            variant="caption"
                            sx={{ fontWeight: 700 }}
                          >
                            DocSpace
                          </Typography>
                        </Stack>
                        {streamingContent ? (
                          <MarkdownContent
                            content={streamingContent}

                            onCopy={handleCopyMessage}
                          />
                        ) : (
                          <Stack
                            direction="row"

                            spacing={1}

                            sx={{ alignItems: 'center' }}
                          >
                            <CircularProgress
                              size={16}
                              aria-label="Assistant is thinking"
                            />

                            <Typography variant="body2" color="text.secondary">
                              Thinking through your question…
                            </Typography>
                          </Stack>
                        )}
                      </Paper>
                    </Box>
                  )}

                  <Box ref={messagesEndRef} />
                </>
              )}
            </Stack>
          )}
        </Box>

        <Box
          ref={composerRef}
          className="chat-composer"
          sx={{
            flexShrink: 0,

            px: { xs: 2, sm: 3, md: 4 },

            pb: 2,

            pt: 1,
            bgcolor: 'background.default',
          }}
        >
          <Box
            className="chat-composer__content"
            sx={{ maxWidth: 960, mx: 'auto' }}
          >
            {streamError && (
              <Alert
                severity="error"

                onClose={() => setStreamError(null)}

                sx={{ mb: 1 }}
              >
                {streamError}
              </Alert>
            )}

            {!isWelcomeScreen &&
              !hasProviderConfig &&
              !isProviderConfigLoading &&
              !providerConfigError && (
                <Alert
                  severity="warning"
                  sx={{ mb: 1 }}
                  action={
                    <Button
                      color="inherit"
                      size="small"
                      onClick={() => navigate('/setup/provider')}
                    >
                      Configure provider
                    </Button>
                  }
                >
                  Configure a model provider and credentials before sending
                  messages. Your chats will be available after setup.
                </Alert>
              )}

            {providerConfigError && !isWelcomeScreen && (
              <ApiErrorAlert
                error={providerConfigError}
                onRetry={() => {
                  void refetchProviderConfig();
                }}
              />
            )}

            {documentsError && (
              <ApiErrorAlert
                error={documentsError}
                onRetry={() => {
                  void refetchDocuments();
                }}
              />
            )}

            {editingMessageId && (
              <Alert
                severity="info"

                sx={{ mb: 1 }}

                action={
                  <Button
                    color="inherit"

                    size="small"

                    onClick={handleCancelEdit}
                  >
                    Cancel edit
                  </Button>
                }
              >
                Editing your message. Later messages will be removed when you
                submit the edit.
              </Alert>
            )}

            {!editingMessageId &&
              isDocumentReadinessBlocked &&
              !hasFailedAttachment && (
                <Alert
                  severity="info"
                  icon={
                    isDocumentsFetching ? (
                      <CircularProgress
                        color="inherit"
                        size={16}
                        aria-label="Checking document readiness"
                      />
                    ) : (
                      <HourglassEmpty />
                    )
                  }
                  action={
                    <Button
                      color="inherit"
                      size="small"
                      startIcon={
                        isDocumentsFetching ? (
                          <CircularProgress color="inherit" size={14} />
                        ) : (
                          <RefreshRounded />
                        )
                      }
                      disabled={isDocumentsFetching}
                      onClick={() => {
                        void refetchDocuments();
                      }}
                    >
                      {isDocumentsFetching ? 'Checking…' : 'Check status'}
                    </Button>
                  }
                  sx={{ mb: 1 }}
                >
                  {isDocumentStatusLoading
                    ? 'Loading document status...'
                    : isAttachmentUploadInProgress
                      ? 'Uploading your document. Its indexing status will appear here when the upload finishes.'
                      : getIngestionProgressMessage(statusDocument)}
                </Alert>
              )}

            {!editingMessageId && hasFailedAttachment && (
              <Alert severity="error" sx={{ mb: 1 }}>
                A selected document could not be indexed. Remove it or upload it
                again before sending.
              </Alert>
            )}

            {attachmentError && (
              <Alert
                severity="warning"

                onClose={() => setAttachmentError(null)}

                sx={{ mb: 1 }}
              >
                {attachmentError}
              </Alert>
            )}

            {copyError && (
              <Alert
                severity="error"

                onClose={() => setCopyError(null)}

                sx={{ mb: 1 }}
              >
                {copyError}
              </Alert>
            )}

            {!!pendingAttachments.length && (
              <Stack
                direction="row"

                sx={{
                  mb: 1.5,

                  gap: 1,

                  flexWrap: 'wrap',
                }}
              >
                {pendingAttachments.map(renderAttachmentPreview)}
              </Stack>
            )}

            <Paper
              className="chat-composer__surface"
              variant="outlined"

              sx={{
                p: { xs: 1.25, sm: 1.5 },

                borderRadius: 3,

                boxShadow: '0 4px 18px rgba(20, 32, 54, 0.06)',

                borderColor: 'divider',
                bgcolor: 'background.paper',

                '&:focus-within': {
                  borderColor: 'primary.main',
                },
              }}
            >
              <TextField
                fullWidth

                className="chat-composer__input"

                multiline

                minRows={1}

                maxRows={7}

                variant="standard"

                placeholder={
                  editingMessageId
                    ? 'Edit your message...'
                    : 'Ask anything or attach documents...'
                }

                value={input}

                onChange={(event) => setInput(event.target.value)}

                onKeyDown={handleInputKeyDown}

                sx={{
                  '& .MuiInputBase-root': {
                    fontSize: { xs: '0.95rem', sm: '1rem' },
                    lineHeight: 1.55,
                  },
                  '& textarea': {
                    padding: '4px 2px',
                  },
                }}

                slotProps={{
                  input: {
                    disableUnderline: true,
                  },
                  htmlInput: {
                    'aria-label': 'Message to DocSpace',
                  },
                }}
              />

              <Divider sx={{ my: 1 }} />

              <Stack
                direction="row"

                sx={{
                  alignItems: 'center',

                  justifyContent: 'space-between',
                }}
              >
                <Stack
                  direction="row"

                  spacing={1}

                  sx={{ alignItems: 'center' }}
                >
                  <Tooltip title="Attach documents (up to 20 MB each)">
                    <IconButton
                      size="medium"

                      onClick={handleOpenFilePicker}

                      aria-label="Attach files"

                      sx={{
                        border: '1px solid',
                        borderColor: 'divider',
                        '&:hover': {
                          bgcolor: 'action.hover',
                          borderColor: 'primary.main',
                        },
                      }}
                    >
                      <AttachFile />
                    </IconButton>
                  </Tooltip>

                  <Typography
                    variant="caption"
                    color="text.secondary"
                    className="chat-composer__hint"

                    sx={{
                      display: { xs: 'none', sm: 'block' },
                    }}
                  >
                    PDF, Word, text, spreadsheets, slides · Up to 20 MB each
                  </Typography>
                </Stack>

                <Tooltip
                  title={
                    editingMessageId
                      ? 'Save edited message'
                      : !editingMessageId && isDocumentReadinessBlocked
                        ? 'Wait for document indexing to finish'
                        : 'Send message'
                  }
                >
                  <span>
                    <IconButton
                      color="primary"

                      onClick={handleSend}

                      disabled={
                        !input.trim() ||
                        !hasProviderConfig ||
                        isProviderConfigLoading ||
                        Boolean(providerConfigError) ||
                        (!editingMessageId && isDocumentReadinessBlocked) ||
                        isSending
                      }

                      aria-label={
                        editingMessageId
                          ? 'Save edited message'
                          : 'Send message'
                      }

                      sx={{
                        minWidth: 42,
                        width: 42,
                        height: 42,
                        borderRadius: 2.5,
                        bgcolor: 'primary.main',

                        color: 'primary.contrastText',

                        transition:
                          'transform 140ms ease, background-color 140ms ease',

                        '&:hover': {
                          bgcolor: 'primary.dark',
                          transform: 'translateY(-1px)',
                        },

                        '&.Mui-disabled': {
                          bgcolor: 'action.disabledBackground',

                          color: 'action.disabled',
                        },
                      }}
                    >
                      {isSending ? (
                        <CircularProgress size={20} color="inherit" />
                      ) : (
                        <Send fontSize="small" />
                      )}
                    </IconButton>
                  </span>
                </Tooltip>
              </Stack>
            </Paper>

            <Typography
              variant="caption"

              color="text.secondary"

              sx={{
                mt: 1,

                display: 'block',

                textAlign: 'center',
              }}
            >
              Markdown supported · Shift+Enter for a new line
            </Typography>
          </Box>
        </Box>

        <input
          ref={fileInputRef}

          type="file"

          hidden

          multiple

          accept={ACCEPTED_FILE_TYPES}

          onChange={handleFileSelection}
        />
      </Box>

      <Dialog
        open={Boolean(messageToDelete)}

        onClose={() => setMessageToDelete(null)}

        maxWidth="xs"

        fullWidth
      >
        <DialogTitle>Delete message?</DialogTitle>

        <DialogContent>
          <Typography variant="body2" color="text.secondary">
            {messageToDelete?.role === 'user'
              ? 'Deleting this user message will also remove all following messages in this conversation because they depend on this prompt.'
              : 'This will remove the selected assistant response from this conversation.'}
          </Typography>
        </DialogContent>

        <DialogActions sx={{ p: 2 }}>
          <Button onClick={() => setMessageToDelete(null)}>Cancel</Button>

          <Button
            color="error"

            variant="contained"

            onClick={handleDeleteMessage}
          >
            Delete message
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}

export default ChatPage;
