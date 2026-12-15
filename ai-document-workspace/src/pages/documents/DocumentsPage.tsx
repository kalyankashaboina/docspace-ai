import {
  useMemo,
  useRef,
  useState,
  type ChangeEvent,
  type DragEvent,
} from 'react';

import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Divider,
  IconButton,
  InputAdornment,
  LinearProgress,
  Menu,
  MenuItem,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Tooltip,
  Typography,
} from '@mui/material';

import AddOutlinedIcon from '@mui/icons-material/AddOutlined';
import SearchOutlinedIcon from '@mui/icons-material/SearchOutlined';
import MoreHorizRoundedIcon from '@mui/icons-material/MoreHorizRounded';
import DescriptionOutlinedIcon from '@mui/icons-material/DescriptionOutlined';
import PictureAsPdfOutlinedIcon from '@mui/icons-material/PictureAsPdfOutlined';
import TableChartOutlinedIcon from '@mui/icons-material/TableChartOutlined';
import SlideshowOutlinedIcon from '@mui/icons-material/SlideshowOutlined';
import InsertDriveFileOutlinedIcon from '@mui/icons-material/InsertDriveFileOutlined';
import CheckCircleOutlineRoundedIcon from '@mui/icons-material/CheckCircleOutlineRounded';
import ErrorOutlineRoundedIcon from '@mui/icons-material/ErrorOutlineRounded';
import HourglassEmptyRoundedIcon from '@mui/icons-material/HourglassEmptyRounded';
import CloudUploadOutlinedIcon from '@mui/icons-material/CloudUploadOutlined';
import DeleteOutlineRoundedIcon from '@mui/icons-material/DeleteOutlineRounded';
import EditOutlinedIcon from '@mui/icons-material/EditOutlined';
import VisibilityOutlinedIcon from '@mui/icons-material/VisibilityOutlined';
import CloseRoundedIcon from '@mui/icons-material/CloseRounded';
import FolderOpenOutlinedIcon from '@mui/icons-material/FolderOpenOutlined';
import FileDownloadOutlinedIcon from '@mui/icons-material/FileDownloadOutlined';
import RefreshRoundedIcon from '@mui/icons-material/RefreshRounded';

import Sidebar from '../../components/layout/Sidebar/Sidebar';

import type {
  DocumentStatus,
  WorkspaceDocument,
} from '../../types/document.types';
import {
  useDeleteDocumentMutation,
  useDownloadDocumentMutation,
  useGetDocumentsQuery,
  useRenameDocumentMutation,
  useUploadDocumentFileMutation,
} from '../../store/api/documentApi';
import ApiErrorAlert from '../../components/common/ApiErrorAlert/ApiErrorAlert';
import { downloadFile } from '../../utils/downloadFile';

import './DocumentsPage.scss';

type StatusFilter = 'all' | DocumentStatus;
type TypeFilter =
  'all' | 'pdf' | 'word' | 'spreadsheet' | 'presentation' | 'text';

const ACCEPTED_EXTENSIONS = [
  '.pdf',
  '.doc',
  '.docx',
  '.txt',
  '.md',
  '.csv',
  '.xls',
  '.xlsx',
  '.ppt',
  '.pptx',
];

const MAX_FILE_SIZE = 20 * 1024 * 1024;

function getRequestErrorMessage(error: unknown): string {
  if (error && typeof error === 'object' && 'data' in error) {
    const data = error.data;
    if (data && typeof data === 'object') {
      if ('message' in data && typeof data.message === 'string') {
        return data.message;
      }
      if ('detail' in data && typeof data.detail === 'string') {
        return data.detail;
      }
    }
  }
  if (error instanceof Error) return error.message;
  return 'The request could not be completed. Please try again.';
}

const STATUS_LABELS: Record<DocumentStatus, string> = {
  uploading: 'Queued for indexing',
  processing: 'Processing',
  extracting: 'Extracting',
  chunking: 'Chunking',
  embedding: 'Embedding',
  indexing: 'Indexing',
  ready: 'Ready',
  failed: 'Failed',
  archived: 'Archived',
};

function mapDocumentStatus(
  status: 'active' | 'archived',
  ingestionStatus?: string | null,
  ingestionStage?: string | null,
): DocumentStatus {
  if (status === 'archived') return 'archived';
  if (ingestionStatus === 'failed' || ingestionStatus === 'skipped') {
    return 'failed';
  }
  if (ingestionStatus === 'completed') return 'ready';
  if (ingestionStatus === 'queued') return 'uploading';
  if (ingestionStage === 'chunking') return 'chunking';
  if (ingestionStage === 'embedding') return 'embedding';
  if (ingestionStage === 'indexing') return 'indexing';
  return 'processing';
}

function formatFileSize(bytes: number): string {
  if (bytes < 1024) {
    return `${bytes} B`;
  }

  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }

  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function formatDate(value: string): string {
  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return 'Unknown date';
  }

  return new Intl.DateTimeFormat('en-IN', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  }).format(date);
}

function getFileExtension(filename: string): string {
  return filename.split('.').pop()?.toLowerCase() ?? '';
}

function getFileCategory(mimeType: string, filename: string): TypeFilter {
  const extension = getFileExtension(filename);

  if (mimeType === 'application/pdf' || extension === 'pdf') {
    return 'pdf';
  }

  if (['doc', 'docx'].includes(extension) || mimeType.includes('word')) {
    return 'word';
  }

  if (
    ['xls', 'xlsx', 'csv'].includes(extension) ||
    mimeType.includes('spreadsheet') ||
    mimeType.includes('excel')
  ) {
    return 'spreadsheet';
  }

  if (
    ['ppt', 'pptx'].includes(extension) ||
    mimeType.includes('presentation')
  ) {
    return 'presentation';
  }

  return 'text';
}

function getFileIcon(filename: string, mimeType: string) {
  const category = getFileCategory(mimeType, filename);

  switch (category) {
    case 'pdf':
      return <PictureAsPdfOutlinedIcon />;

    case 'spreadsheet':
      return <TableChartOutlinedIcon />;

    case 'presentation':
      return <SlideshowOutlinedIcon />;

    case 'word':
      return <DescriptionOutlinedIcon />;

    default:
      return <InsertDriveFileOutlinedIcon />;
  }
}

function getStatusIcon(status: DocumentStatus) {
  if (status === 'ready') {
    return <CheckCircleOutlineRoundedIcon fontSize="small" />;
  }

  if (status === 'failed') {
    return <ErrorOutlineRoundedIcon fontSize="small" />;
  }

  if (status === 'uploading' || status === 'processing') {
    return <CloudUploadOutlinedIcon fontSize="small" />;
  }

  return <HourglassEmptyRoundedIcon fontSize="small" />;
}

function getStatusColor(
  status: DocumentStatus,
): 'success' | 'error' | 'warning' | 'info' | 'default' {
  if (status === 'ready') {
    return 'success';
  }

  if (status === 'failed') {
    return 'error';
  }

  if (status === 'uploading' || status === 'processing') {
    return 'info';
  }

  return 'warning';
}

function DocumentsPage() {
  const {
    data: documentsResponse,
    isLoading: isDocumentsLoading,
    isFetching: isDocumentsFetching,
    error: documentsError,
    refetch: refetchDocuments,
  } = useGetDocumentsQuery(undefined, {
    refetchOnMountOrArgChange: true,
  });
  const documents = useMemo<WorkspaceDocument[]>(
    () =>
      (documentsResponse?.data ?? []).map((document) => ({
        id: document.id,
        name: document.name,
        originalFilename: document.original_filename ?? document.name,
        mimeType: document.mime_type ?? 'application/octet-stream',
        fileSize: document.file_size ?? 0,
        status: mapDocumentStatus(
          document.status,
          document.ingestion_status,
          document.ingestion_stage,
        ),
        uploadedAt: document.created_at,
      })),
    [documentsResponse],
  );
  const [uploadDocument, { isLoading: isUploading }] =
    useUploadDocumentFileMutation();
  const [renameDocumentMutation] = useRenameDocumentMutation();
  const [deleteDocumentMutation] = useDeleteDocumentMutation();
  const [downloadDocumentMutation] = useDownloadDocumentMutation();

  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState<StatusFilter>('all');
  const [typeFilter, setTypeFilter] = useState<TypeFilter>('all');

  const [isDragging, setIsDragging] = useState(false);
  const [uploadError, setUploadError] = useState('');

  const fileInputRef = useRef<HTMLInputElement>(null);

  const [menuAnchor, setMenuAnchor] = useState<HTMLElement | null>(null);
  const [selectedDocumentId, setSelectedDocumentId] = useState<string | null>(
    null,
  );

  const [detailsDocument, setDetailsDocument] =
    useState<WorkspaceDocument | null>(null);

  const [renameDocument, setRenameDocument] =
    useState<WorkspaceDocument | null>(null);

  const [renameValue, setRenameValue] = useState('');
  const [renameError, setRenameError] = useState('');

  const [deleteDocument, setDeleteDocument] =
    useState<WorkspaceDocument | null>(null);

  const filteredDocuments = useMemo(() => {
    const normalizedSearch = search.trim().toLowerCase();

    return documents.filter((document) => {
      const matchesSearch =
        !normalizedSearch ||
        document.name.toLowerCase().includes(normalizedSearch) ||
        document.originalFilename.toLowerCase().includes(normalizedSearch);

      const matchesStatus =
        statusFilter === 'all' || document.status === statusFilter;

      const matchesType =
        typeFilter === 'all' ||
        getFileCategory(document.mimeType, document.originalFilename) ===
          typeFilter;

      return matchesSearch && matchesStatus && matchesType;
    });
  }, [documents, search, statusFilter, typeFilter]);

  const summary = useMemo(() => {
    return {
      total: documents.length,
      ready: documents.filter((document) => document.status === 'ready').length,
      processing: documents.filter(
        (document) =>
          !['ready', 'failed', 'archived'].includes(document.status),
      ).length,
      failed: documents.filter((document) => document.status === 'failed')
        .length,
    };
  }, [documents]);

  const closeMenu = () => {
    setMenuAnchor(null);
    setSelectedDocumentId(null);
  };

  const openMenu = (
    event: React.MouseEvent<HTMLElement>,
    documentId: string,
  ) => {
    setMenuAnchor(event.currentTarget);
    setSelectedDocumentId(documentId);
  };

  const selectedMenuDocument = documents.find(
    (document) => document.id === selectedDocumentId,
  );

  const validateFiles = (files: File[]) => {
    const validFiles: File[] = [];
    const errors: string[] = [];

    files.forEach((file) => {
      const extension = `.${getFileExtension(file.name)}`;

      if (!ACCEPTED_EXTENSIONS.includes(extension)) {
        errors.push(`${file.name}: unsupported file format.`);
        return;
      }

      if (file.size > MAX_FILE_SIZE) {
        errors.push(`${file.name}: file exceeds the 20 MB limit.`);
        return;
      }

      if (file.size === 0) {
        errors.push(`${file.name}: empty files cannot be uploaded.`);
        return;
      }

      const alreadyExists = documents.some(
        (document) =>
          document.originalFilename.toLowerCase() === file.name.toLowerCase(),
      );

      if (alreadyExists) {
        errors.push(`${file.name}: this file already exists.`);
        return;
      }

      validFiles.push(file);
    });

    setUploadError(errors.join(' '));

    return validFiles;
  };

  const handleFiles = async (fileList: FileList | null) => {
    if (!fileList || fileList.length === 0) {
      return;
    }

    const validFiles = validateFiles(Array.from(fileList));

    if (validFiles.length === 0) {
      return;
    }

    const uploadResults = await Promise.all(
      validFiles.map(async (file) => {
        try {
          await uploadDocument(file).unwrap();
          return undefined;
        } catch (error) {
          return `${file.name}: ${getRequestErrorMessage(error)}`;
        }
      }),
    );
    const failedUploads = uploadResults.filter((result): result is string =>
      Boolean(result),
    );
    if (failedUploads.length > 0) {
      setUploadError((current) =>
        [current, ...failedUploads].filter(Boolean).join(' '),
      );
    }

    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const handleFileInput = (event: ChangeEvent<HTMLInputElement>) => {
    handleFiles(event.target.files);
  };

  const handleDragOver = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setIsDragging(false);
  };

  const handleDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setIsDragging(false);
    handleFiles(event.dataTransfer.files);
  };

  const handleRenameOpen = () => {
    if (!selectedMenuDocument) {
      return;
    }

    setRenameDocument(selectedMenuDocument);
    setRenameValue(selectedMenuDocument.name);
    setRenameError('');
    closeMenu();
  };

  const handleRenameSave = async () => {
    if (!renameDocument) {
      return;
    }

    const value = renameValue.trim();

    if (!value) {
      setRenameError('Document name cannot be empty.');
      return;
    }

    if (value.length > 100) {
      setRenameError('Document name cannot exceed 100 characters.');
      return;
    }

    try {
      await renameDocumentMutation({
        documentId: renameDocument.id,
        name: value,
      }).unwrap();
      setRenameDocument(null);
      setRenameValue('');
      setRenameError('');
    } catch (error) {
      setRenameError(getRequestErrorMessage(error));
    }
  };

  const handleDelete = async () => {
    if (!deleteDocument) {
      return;
    }

    try {
      await deleteDocumentMutation(deleteDocument.id).unwrap();
      if (detailsDocument?.id === deleteDocument.id) {
        setDetailsDocument(null);
      }
      setDeleteDocument(null);
    } catch (error) {
      setUploadError(getRequestErrorMessage(error));
    }
  };

  const handleDownload = async (document: WorkspaceDocument) => {
    try {
      const blob = await downloadDocumentMutation(document.id).unwrap();
      downloadFile(blob, document.originalFilename);
    } catch (error) {
      setUploadError(getRequestErrorMessage(error));
    } finally {
      closeMenu();
    }
  };

  const handleDeleteOpen = () => {
    if (!selectedMenuDocument) {
      return;
    }

    setDeleteDocument(selectedMenuDocument);
    closeMenu();
  };

  return (
    <Box className="documents-page">
      <Sidebar />

      <Box component="main" className="documents-main">
        <Box className="documents-header">
          <Box>
            <Typography variant="h5" sx={{ fontWeight: 700 }}>
              Documents
            </Typography>

            <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
              Manage your uploaded files and document processing.
            </Typography>
          </Box>

          <Button
            variant="contained"
            startIcon={<AddOutlinedIcon />}
            onClick={() => fileInputRef.current?.click()}
            disabled={isUploading}
          >
            {isUploading ? 'Uploading…' : 'Upload documents'}
          </Button>

          <input
            ref={fileInputRef}
            type="file"
            hidden
            multiple
            accept={ACCEPTED_EXTENSIONS.join(',')}
            onChange={handleFileInput}
          />
        </Box>

        <Box className="documents-summary">
          <Card variant="outlined" className="documents-summary-card">
            <CardContent>
              <Box className="documents-summary-card__top">
                <Typography variant="body2" color="text.secondary">
                  Total documents
                </Typography>
                <FolderOpenOutlinedIcon />
              </Box>
              <Typography variant="h4" sx={{ fontWeight: 700 }}>
                {summary.total}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                Files in your workspace
              </Typography>
            </CardContent>
          </Card>

          <Card variant="outlined" className="documents-summary-card">
            <CardContent>
              <Box className="documents-summary-card__top">
                <Typography variant="body2" color="text.secondary">
                  Ready
                </Typography>
                <CheckCircleOutlineRoundedIcon color="success" />
              </Box>
              <Typography variant="h4" sx={{ fontWeight: 700 }}>
                {summary.ready}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                Available for AI queries
              </Typography>
            </CardContent>
          </Card>

          <Card variant="outlined" className="documents-summary-card">
            <CardContent>
              <Box className="documents-summary-card__top">
                <Typography variant="body2" color="text.secondary">
                  Processing
                </Typography>
                <HourglassEmptyRoundedIcon color="warning" />
              </Box>
              <Typography variant="h4" sx={{ fontWeight: 700 }}>
                {summary.processing}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                Being prepared
              </Typography>
            </CardContent>
          </Card>

          <Card variant="outlined" className="documents-summary-card">
            <CardContent>
              <Box className="documents-summary-card__top">
                <Typography variant="body2" color="text.secondary">
                  Failed
                </Typography>
                <ErrorOutlineRoundedIcon color="error" />
              </Box>
              <Typography variant="h4" sx={{ fontWeight: 700 }}>
                {summary.failed}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                Need attention
              </Typography>
            </CardContent>
          </Card>
        </Box>

        <Box
          className={`documents-dropzone ${
            isDragging ? 'documents-dropzone--active' : ''
          }`}
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
        >
          <Box className="documents-dropzone__icon">
            <CloudUploadOutlinedIcon />
          </Box>

          <Box className="documents-dropzone__content">
            <Typography sx={{ fontWeight: 700 }}>
              Drag and drop your documents here
            </Typography>

            <Typography variant="body2" color="text.secondary">
              or browse files from your computer
            </Typography>

            <Typography variant="caption" color="text.secondary">
              PDF, DOC, DOCX, TXT, MD, CSV, XLS, XLSX, PPT, PPTX · Max 20 MB per
              file
            </Typography>
          </Box>

          <Button
            variant="outlined"
            onClick={() => fileInputRef.current?.click()}
            disabled={isUploading}
          >
            {isUploading ? 'Uploading…' : 'Browse files'}
          </Button>
        </Box>

        {uploadError && (
          <Alert
            severity="warning"
            onClose={() => setUploadError('')}
            sx={{ mt: 2 }}
          >
            {uploadError}
          </Alert>
        )}
        {documentsError && <ApiErrorAlert error={documentsError} />}

        <Box className="documents-list-section">
          <Box
            className="documents-list-heading"
            sx={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              gap: 2,
            }}
          >
            <Box>
              <Typography variant="h6" sx={{ fontWeight: 700 }}>
                All documents
              </Typography>

              <Typography variant="body2" color="text.secondary">
                {filteredDocuments.length} of {documents.length} documents
              </Typography>
            </Box>
            <Button
              variant="outlined"
              size="small"
              startIcon={
                isDocumentsFetching ? (
                  <CircularProgress size={16} />
                ) : (
                  <RefreshRoundedIcon />
                )
              }
              disabled={isDocumentsFetching}
              onClick={() => {
                void refetchDocuments();
              }}
            >
              {isDocumentsFetching ? 'Refreshing…' : 'Refresh status'}
            </Button>
          </Box>

          <Box className="documents-filters">
            <TextField
              size="small"
              placeholder="Search documents..."
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              className="documents-search"
              slotProps={{
                input: {
                  startAdornment: (
                    <InputAdornment position="start">
                      <SearchOutlinedIcon fontSize="small" />
                    </InputAdornment>
                  ),
                },
              }}
            />

            <TextField
              select
              size="small"
              label="Status"
              value={statusFilter}
              onChange={(event) =>
                setStatusFilter(event.target.value as StatusFilter)
              }
              className="documents-filter-select"
            >
              <MenuItem value="all">All statuses</MenuItem>
              {Object.entries(STATUS_LABELS).map(([value, label]) => (
                <MenuItem key={value} value={value}>
                  {label}
                </MenuItem>
              ))}
            </TextField>

            <TextField
              select
              size="small"
              label="File type"
              value={typeFilter}
              onChange={(event) =>
                setTypeFilter(event.target.value as TypeFilter)
              }
              className="documents-filter-select"
            >
              <MenuItem value="all">All file types</MenuItem>
              <MenuItem value="pdf">PDF</MenuItem>
              <MenuItem value="word">Word</MenuItem>
              <MenuItem value="spreadsheet">Spreadsheet</MenuItem>
              <MenuItem value="presentation">Presentation</MenuItem>
              <MenuItem value="text">Text / Markdown</MenuItem>
            </TextField>
          </Box>

          <Card variant="outlined" className="documents-table-card">
            {isDocumentsLoading ? (
              <Box sx={{ display: 'flex', justifyContent: 'center', p: 5 }}>
                <CircularProgress />
              </Box>
            ) : filteredDocuments.length > 0 ? (
              <TableContainer className="documents-table-container">
                <Table
                  size="medium"
                  aria-label="Workspace documents"
                  className="documents-table"
                >
                  <TableHead>
                    <TableRow>
                      <TableCell>Document</TableCell>
                      <TableCell>File size</TableCell>
                      <TableCell>Uploaded</TableCell>
                      <TableCell>Status</TableCell>
                      <TableCell align="right">Actions</TableCell>
                    </TableRow>
                  </TableHead>

                  <TableBody>
                    {filteredDocuments.map((document) => (
                      <TableRow key={document.id} hover>
                        <TableCell>
                          <Box className="documents-file-cell">
                            <Box className="documents-file-icon">
                              {getFileIcon(
                                document.originalFilename,
                                document.mimeType,
                              )}
                            </Box>

                            <Box className="documents-file-info">
                              <Typography
                                variant="body2"
                                sx={{ fontWeight: 600 }}
                                className="documents-file-name"
                              >
                                {document.name}
                              </Typography>

                              <Typography
                                variant="caption"
                                color="text.secondary"
                              >
                                {document.originalFilename}
                              </Typography>
                            </Box>
                          </Box>
                        </TableCell>

                        <TableCell>
                          <Typography variant="body2">
                            {formatFileSize(document.fileSize)}
                          </Typography>
                        </TableCell>

                        <TableCell>
                          <Typography variant="body2">
                            {formatDate(document.uploadedAt)}
                          </Typography>
                        </TableCell>

                        <TableCell>
                          <Box className="documents-status-cell">
                            <Chip
                              size="small"
                              icon={getStatusIcon(document.status)}
                              color={getStatusColor(document.status)}
                              label={STATUS_LABELS[document.status]}
                              variant="outlined"
                            />

                            {!['ready', 'failed'].includes(document.status) && (
                              <Box
                                className="documents-progress"
                                role="status"
                                aria-label={`${STATUS_LABELS[document.status]} in progress`}
                              >
                                <LinearProgress variant="indeterminate" />
                              </Box>
                            )}

                            {document.status === 'failed' && (
                              <Tooltip
                                title={document.error ?? 'Processing failed'}
                              >
                                <Typography
                                  variant="caption"
                                  color="error"
                                  className="documents-error-text"
                                >
                                  View error
                                </Typography>
                              </Tooltip>
                            )}
                          </Box>
                        </TableCell>

                        <TableCell align="right">
                          <Tooltip title="Document actions">
                            <IconButton
                              size="small"
                              aria-label={`Actions for ${document.name}`}
                              onClick={(event) => openMenu(event, document.id)}
                            >
                              <MoreHorizRoundedIcon />
                            </IconButton>
                          </Tooltip>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </TableContainer>
            ) : (
              <Box className="documents-empty-state">
                <FolderOpenOutlinedIcon />

                <Typography sx={{ fontWeight: 700 }}>
                  No documents found
                </Typography>

                <Typography variant="body2" color="text.secondary">
                  {documents.length === 0
                    ? 'Upload your first document to get started.'
                    : 'Try changing your search or filters.'}
                </Typography>

                {documents.length === 0 && (
                  <Button
                    variant="contained"
                    startIcon={<AddOutlinedIcon />}
                    onClick={() => fileInputRef.current?.click()}
                  >
                    Upload document
                  </Button>
                )}
              </Box>
            )}
          </Card>
        </Box>

        <Menu
          anchorEl={menuAnchor}
          open={Boolean(menuAnchor)}
          onClose={closeMenu}
        >
          <MenuItem
            onClick={() => {
              if (selectedMenuDocument) {
                setDetailsDocument(selectedMenuDocument);
              }
              closeMenu();
            }}
          >
            <VisibilityOutlinedIcon fontSize="small" sx={{ mr: 1.5 }} />
            View details
          </MenuItem>

          <MenuItem onClick={handleRenameOpen}>
            <EditOutlinedIcon fontSize="small" sx={{ mr: 1.5 }} />
            Rename
          </MenuItem>

          {selectedMenuDocument && (
            <MenuItem onClick={() => void handleDownload(selectedMenuDocument)}>
              <FileDownloadOutlinedIcon fontSize="small" sx={{ mr: 1.5 }} />
              Download
            </MenuItem>
          )}

          <Divider />

          <MenuItem onClick={handleDeleteOpen} sx={{ color: 'error.main' }}>
            <DeleteOutlineRoundedIcon fontSize="small" sx={{ mr: 1.5 }} />
            Delete
          </MenuItem>
        </Menu>

        <Dialog
          open={Boolean(detailsDocument)}
          onClose={() => setDetailsDocument(null)}
          fullWidth
          maxWidth="sm"
        >
          <DialogTitle>
            <Box className="documents-dialog-title">
              <Typography sx={{ fontWeight: 700 }}>Document details</Typography>

              <IconButton size="small" onClick={() => setDetailsDocument(null)}>
                <CloseRoundedIcon />
              </IconButton>
            </Box>
          </DialogTitle>

          <DialogContent dividers>
            {detailsDocument && (
              <Stack spacing={2}>
                <Box className="documents-detail-file">
                  <Box className="documents-file-icon">
                    {getFileIcon(
                      detailsDocument.originalFilename,
                      detailsDocument.mimeType,
                    )}
                  </Box>

                  <Box sx={{ minWidth: 0 }}>
                    <Typography sx={{ fontWeight: 700 }}>
                      {detailsDocument.name}
                    </Typography>

                    <Typography variant="body2" color="text.secondary">
                      {detailsDocument.originalFilename}
                    </Typography>
                  </Box>
                </Box>

                <Divider />

                <Box className="documents-detail-row">
                  <Typography color="text.secondary">Status</Typography>
                  <Chip
                    size="small"
                    color={getStatusColor(detailsDocument.status)}
                    label={STATUS_LABELS[detailsDocument.status]}
                  />
                </Box>

                <Box className="documents-detail-row">
                  <Typography color="text.secondary">File size</Typography>
                  <Typography variant="body2">
                    {formatFileSize(detailsDocument.fileSize)}
                  </Typography>
                </Box>

                <Box className="documents-detail-row">
                  <Typography color="text.secondary">File type</Typography>
                  <Typography variant="body2">
                    {detailsDocument.mimeType}
                  </Typography>
                </Box>

                <Box className="documents-detail-row">
                  <Typography color="text.secondary">Uploaded</Typography>
                  <Typography variant="body2">
                    {formatDate(detailsDocument.uploadedAt)}
                  </Typography>
                </Box>

                {detailsDocument.pageCount !== undefined && (
                  <Box className="documents-detail-row">
                    <Typography color="text.secondary">Pages</Typography>
                    <Typography variant="body2">
                      {detailsDocument.pageCount}
                    </Typography>
                  </Box>
                )}

                {detailsDocument.error && (
                  <Alert severity="error">{detailsDocument.error}</Alert>
                )}
              </Stack>
            )}
          </DialogContent>

          <DialogActions>
            <Button onClick={() => setDetailsDocument(null)}>Close</Button>
          </DialogActions>
        </Dialog>

        <Dialog
          open={Boolean(renameDocument)}
          onClose={() => setRenameDocument(null)}
          fullWidth
          maxWidth="xs"
        >
          <DialogTitle>Rename document</DialogTitle>

          <DialogContent>
            <TextField
              fullWidth
              autoFocus
              label="Document name"
              value={renameValue}
              onChange={(event) => {
                setRenameValue(event.target.value);
                setRenameError('');
              }}
              error={Boolean(renameError)}
              helperText={renameError || 'Enter a name for this document.'}
              sx={{ mt: 1 }}
              slotProps={{
                htmlInput: {
                  maxLength: 100,
                },
              }}
            />
          </DialogContent>

          <DialogActions>
            <Button onClick={() => setRenameDocument(null)}>Cancel</Button>

            <Button variant="contained" onClick={handleRenameSave}>
              Save
            </Button>
          </DialogActions>
        </Dialog>

        <Dialog
          open={Boolean(deleteDocument)}
          onClose={() => setDeleteDocument(null)}
          fullWidth
          maxWidth="xs"
        >
          <DialogTitle>Delete document?</DialogTitle>

          <DialogContent>
            <Typography variant="body2" color="text.secondary">
              Are you sure you want to delete{' '}
              <strong>{deleteDocument?.name}</strong>? This action removes it
              from this UI preview.
            </Typography>
          </DialogContent>

          <DialogActions>
            <Button onClick={() => setDeleteDocument(null)}>Cancel</Button>

            <Button color="error" variant="contained" onClick={handleDelete}>
              Delete
            </Button>
          </DialogActions>
        </Dialog>
      </Box>
    </Box>
  );
}

export default DocumentsPage;
