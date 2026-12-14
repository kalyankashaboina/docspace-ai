import { useMemo, useState, type MouseEvent, type ReactElement } from 'react';

import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Divider,
  IconButton,
  InputAdornment,
  Menu,
  MenuItem,
  Snackbar,
  Stack,
  TextField,
  Tooltip,
  Typography,
} from '@mui/material';

import SearchOutlinedIcon from '@mui/icons-material/SearchOutlined';
import MoreVertRoundedIcon from '@mui/icons-material/MoreVertRounded';
import PictureAsPdfOutlinedIcon from '@mui/icons-material/PictureAsPdfOutlined';
import DescriptionOutlinedIcon from '@mui/icons-material/DescriptionOutlined';
import TableChartOutlinedIcon from '@mui/icons-material/TableChartOutlined';
import SlideshowOutlinedIcon from '@mui/icons-material/SlideshowOutlined';
import VisibilityOutlinedIcon from '@mui/icons-material/VisibilityOutlined';
import EditOutlinedIcon from '@mui/icons-material/EditOutlined';
import DeleteOutlineRoundedIcon from '@mui/icons-material/DeleteOutlineRounded';
import RefreshRoundedIcon from '@mui/icons-material/RefreshRounded';
import AutoAwesomeOutlinedIcon from '@mui/icons-material/AutoAwesomeOutlined';
import CheckCircleOutlineRoundedIcon from '@mui/icons-material/CheckCircleOutlineRounded';
import ErrorOutlineRoundedIcon from '@mui/icons-material/ErrorOutlineRounded';
import AccessTimeRoundedIcon from '@mui/icons-material/AccessTimeRounded';
import CloseRoundedIcon from '@mui/icons-material/CloseRounded';
import FileDownloadOutlinedIcon from '@mui/icons-material/FileDownloadOutlined';

import Sidebar from '../../components/layout/Sidebar/Sidebar';
import { mockArtifacts } from '../../mocks/data/artifacts';

import type { Artifact, ArtifactStatus } from '../../types/artifact.types';

import './ArtifactsPage.scss';

type ArtifactFilter = 'all' | 'pdf' | 'docx' | 'xlsx' | 'pptx';
type StatusFilter = 'all' | ArtifactStatus;

interface ArtifactMenuState {
  anchorEl: HTMLElement;
  artifactId: string;
}

const TYPE_CONFIG = {
  pdf: {
    label: 'PDF',
    icon: <PictureAsPdfOutlinedIcon />,
    className: 'pdf',
  },
  docx: {
    label: 'Word document',
    icon: <DescriptionOutlinedIcon />,
    className: 'docx',
  },
  xlsx: {
    label: 'Spreadsheet',
    icon: <TableChartOutlinedIcon />,
    className: 'xlsx',
  },
  pptx: {
    label: 'Presentation',
    icon: <SlideshowOutlinedIcon />,
    className: 'pptx',
  },
} as const;

const STATUS_CONFIG: Record<
  ArtifactStatus,
  {
    label: string;
    icon: ReactElement;
    color: 'success' | 'warning' | 'error';
  }
> = {
  completed: {
    label: 'Completed',
    icon: <CheckCircleOutlineRoundedIcon />,
    color: 'success',
  },
  generating: {
    label: 'Generating',
    icon: <AccessTimeRoundedIcon />,
    color: 'warning',
  },
  failed: {
    label: 'Failed',
    icon: <ErrorOutlineRoundedIcon />,
    color: 'error',
  },
};

function formatDate(value: string): string {
  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return 'Unknown date';
  }

  return new Intl.DateTimeFormat('en-IN', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  }).format(date);
}

function ArtifactsPage() {
  const [artifacts, setArtifacts] = useState<Artifact[]>(mockArtifacts);

  const [search, setSearch] = useState('');
  const [typeFilter, setTypeFilter] = useState<ArtifactFilter>('all');
  const [statusFilter, setStatusFilter] = useState<StatusFilter>('all');

  const [selectedArtifact, setSelectedArtifact] = useState<Artifact | null>(
    null,
  );

  const [menuState, setMenuState] = useState<ArtifactMenuState | null>(null);

  const [renameDialogOpen, setRenameDialogOpen] = useState(false);
  const [renameValue, setRenameValue] = useState('');
  const [renameArtifactId, setRenameArtifactId] = useState<string | null>(null);

  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [artifactToDelete, setArtifactToDelete] = useState<Artifact | null>(
    null,
  );

  const [snackbar, setSnackbar] = useState<{
    open: boolean;
    message: string;
    severity: 'success' | 'info' | 'error';
  }>({
    open: false,
    message: '',
    severity: 'success',
  });

  const counts = useMemo(
    () => ({
      all: artifacts.length,
      completed: artifacts.filter((item) => item.status === 'completed').length,
      generating: artifacts.filter((item) => item.status === 'generating')
        .length,
      failed: artifacts.filter((item) => item.status === 'failed').length,
    }),
    [artifacts],
  );

  const filteredArtifacts = useMemo(() => {
    const normalizedSearch = search.trim().toLowerCase();

    return artifacts.filter((artifact) => {
      const matchesSearch =
        !normalizedSearch ||
        artifact.title.toLowerCase().includes(normalizedSearch) ||
        artifact.type.toLowerCase().includes(normalizedSearch);

      const matchesType = typeFilter === 'all' || artifact.type === typeFilter;

      const matchesStatus =
        statusFilter === 'all' || artifact.status === statusFilter;

      return matchesSearch && matchesType && matchesStatus;
    });
  }, [artifacts, search, typeFilter, statusFilter]);

  const showSnackbar = (
    message: string,
    severity: 'success' | 'info' | 'error' = 'success',
  ) => {
    setSnackbar({ open: true, message, severity });
  };

  const handleOpenMenu = (
    event: MouseEvent<HTMLElement>,
    artifactId: string,
  ) => {
    event.stopPropagation();

    setMenuState({
      anchorEl: event.currentTarget,
      artifactId,
    });
  };

  const handleCloseMenu = () => {
    setMenuState(null);
  };

  const getMenuArtifact = () =>
    artifacts.find((item) => item.id === menuState?.artifactId) ?? null;

  const openRenameDialog = () => {
    const artifact = getMenuArtifact();

    if (!artifact) return;

    setRenameArtifactId(artifact.id);
    setRenameValue(artifact.title);
    setRenameDialogOpen(true);
    handleCloseMenu();
  };

  const handleRename = () => {
    if (!renameArtifactId) return;

    const trimmedValue = renameValue.trim();

    if (!trimmedValue) {
      showSnackbar('Artifact name cannot be empty.', 'error');
      return;
    }

    setArtifacts((current) =>
      current.map((item) =>
        item.id === renameArtifactId ? { ...item, title: trimmedValue } : item,
      ),
    );

    setSelectedArtifact((current) =>
      current?.id === renameArtifactId
        ? { ...current, title: trimmedValue }
        : current,
    );

    setRenameDialogOpen(false);
    setRenameValue('');
    setRenameArtifactId(null);

    showSnackbar('Artifact renamed successfully.');
  };

  const handleOpenDelete = () => {
    const artifact = getMenuArtifact();

    if (!artifact) return;

    setArtifactToDelete(artifact);
    setDeleteDialogOpen(true);
    handleCloseMenu();
  };

  const handleDelete = () => {
    if (!artifactToDelete) return;

    setArtifacts((current) =>
      current.filter((item) => item.id !== artifactToDelete.id),
    );

    if (selectedArtifact?.id === artifactToDelete.id) {
      setSelectedArtifact(null);
    }

    setDeleteDialogOpen(false);
    setArtifactToDelete(null);

    showSnackbar('Artifact deleted.');
  };

  const handleRetry = (artifact: Artifact) => {
    setArtifacts((current) =>
      current.map((item) =>
        item.id === artifact.id ? { ...item, status: 'generating' } : item,
      ),
    );

    setSelectedArtifact((current) =>
      current?.id === artifact.id
        ? { ...current, status: 'generating' }
        : current,
    );

    handleCloseMenu();

    showSnackbar(
      'Generation retry simulated. No backend job was started.',
      'info',
    );
  };

  const clearFilters = () => {
    setSearch('');
    setTypeFilter('all');
    setStatusFilter('all');
  };

  const renderArtifactCard = (artifact: Artifact) => {
    const typeConfig = TYPE_CONFIG[artifact.type];
    const statusConfig = STATUS_CONFIG[artifact.status];

    return (
      <Card key={artifact.id} variant="outlined" className="artifact-card">
        <Box
          className={`artifact-card__preview artifact-card__preview--${typeConfig.className}`}
        >
          <Box className="artifact-card__file-icon">{typeConfig.icon}</Box>

          <Chip
            size="small"
            label={typeConfig.label}
            className="artifact-card__type"
          />

          {artifact.status === 'generating' && (
            <Box className="artifact-card__generating">
              <AccessTimeRoundedIcon />
              <Typography variant="caption">Generating</Typography>
            </Box>
          )}

          {artifact.status === 'failed' && (
            <Box className="artifact-card__failed">
              <ErrorOutlineRoundedIcon />
              <Typography variant="caption">Generation failed</Typography>
            </Box>
          )}
        </Box>

        <CardContent className="artifact-card__content">
          <Box className="artifact-card__title-row">
            <Typography
              variant="subtitle1"
              className="artifact-card__title"
              title={artifact.title}
              sx={{ fontWeight: 700 }}
            >
              {artifact.title}
            </Typography>

            <IconButton
              size="small"
              aria-label={`Actions for ${artifact.title}`}
              onClick={(event) => handleOpenMenu(event, artifact.id)}
            >
              <MoreVertRoundedIcon fontSize="small" />
            </IconButton>
          </Box>

          <Typography variant="caption" color="text.secondary">
            Created {formatDate(artifact.createdAt)}
          </Typography>

          <Box className="artifact-card__status">
            <Chip
              size="small"
              color={statusConfig.color}
              icon={statusConfig.icon}
              label={statusConfig.label}
              variant="outlined"
            />
          </Box>

          <Divider sx={{ my: 1.5 }} />

          <Box className="artifact-card__actions">
            <Button
              size="small"
              color="inherit"
              startIcon={<VisibilityOutlinedIcon />}
              onClick={() => setSelectedArtifact(artifact)}
            >
              Details
            </Button>

            {artifact.status === 'failed' ? (
              <Button
                size="small"
                variant="contained"
                startIcon={<RefreshRoundedIcon />}
                onClick={() => handleRetry(artifact)}
              >
                Retry
              </Button>
            ) : (
              <Tooltip
                title={
                  artifact.status === 'generating'
                    ? 'The file will be available after generation finishes.'
                    : 'Downloads will be available when a generated file is attached.'
                }
              >
                <span>
                  <Button
                    size="small"
                    variant="outlined"
                    startIcon={
                      artifact.status === 'completed' ? (
                        <FileDownloadOutlinedIcon />
                      ) : undefined
                    }
                    disabled
                  >
                    {artifact.status === 'generating'
                      ? 'Preparing'
                      : 'Download'}
                  </Button>
                </span>
              </Tooltip>
            )}
          </Box>
        </CardContent>
      </Card>
    );
  };

  return (
    <Box className="artifacts-page">
      <Sidebar />

      <Box component="main" className="artifacts-main">
        <Box className="artifacts-header">
          <Box>
            <Typography variant="h5" sx={{ fontWeight: 700 }}>
              Artifacts
            </Typography>

            <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
              View and manage documents generated in your workspace.
            </Typography>
          </Box>
        </Box>

        <Box className="artifacts-intro">
          <Box className="artifacts-intro__content">
            <Chip
              icon={<AutoAwesomeOutlinedIcon />}
              label="GENERATED OUTPUTS"
              size="small"
              variant="outlined"
              color="primary"
            />

            <Typography variant="h4" className="artifacts-intro__title">
              Your work, ready to use.
            </Typography>

            <Typography
              variant="body2"
              color="text.secondary"
              className="artifacts-intro__description"
            >
              Find the reports, documents, spreadsheets, and presentations
              created from your conversations.
            </Typography>
          </Box>

          <Box className="artifacts-intro__decoration">
            <Box className="artifacts-intro__decoration-icon">
              <AutoAwesomeOutlinedIcon />
            </Box>

            <Box className="artifacts-intro__decoration-card card-one" />
            <Box className="artifacts-intro__decoration-card card-two" />
          </Box>
        </Box>

        <Box className="artifacts-stats">
          <Box className="artifact-stat">
            <Typography variant="caption" color="text.secondary">
              Total artifacts
            </Typography>
            <Typography variant="h5" sx={{ fontWeight: 700 }}>
              {counts.all}
            </Typography>
          </Box>

          <Box className="artifact-stat">
            <Typography variant="caption" color="text.secondary">
              Completed
            </Typography>
            <Typography
              variant="h5"
              color="success.main"
              sx={{ fontWeight: 700 }}
            >
              {counts.completed}
            </Typography>
          </Box>

          <Box className="artifact-stat">
            <Typography variant="caption" color="text.secondary">
              Generating
            </Typography>
            <Typography
              variant="h5"
              color="warning.main"
              sx={{ fontWeight: 700 }}
            >
              {counts.generating}
            </Typography>
          </Box>

          <Box className="artifact-stat">
            <Typography variant="caption" color="text.secondary">
              Failed
            </Typography>
            <Typography
              variant="h5"
              color="error.main"
              sx={{ fontWeight: 700 }}
            >
              {counts.failed}
            </Typography>
          </Box>
        </Box>

        <Box className="artifacts-toolbar">
          <TextField
            size="small"
            fullWidth
            placeholder="Search artifacts..."
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            className="artifacts-search"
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
            label="File type"
            value={typeFilter}
            onChange={(event) =>
              setTypeFilter(event.target.value as ArtifactFilter)
            }
            className="artifacts-filter"
          >
            <MenuItem value="all">All types</MenuItem>
            <MenuItem value="pdf">PDF</MenuItem>
            <MenuItem value="docx">Word</MenuItem>
            <MenuItem value="xlsx">Spreadsheet</MenuItem>
            <MenuItem value="pptx">Presentation</MenuItem>
          </TextField>

          <TextField
            select
            size="small"
            label="Status"
            value={statusFilter}
            onChange={(event) =>
              setStatusFilter(event.target.value as StatusFilter)
            }
            className="artifacts-filter"
          >
            <MenuItem value="all">All statuses</MenuItem>
            <MenuItem value="completed">Completed</MenuItem>
            <MenuItem value="generating">Generating</MenuItem>
            <MenuItem value="failed">Failed</MenuItem>
          </TextField>
        </Box>

        <Box className="artifacts-results-header">
          <Box>
            <Typography variant="h6" sx={{ fontWeight: 700 }}>
              All artifacts
            </Typography>

            <Typography variant="body2" color="text.secondary">
              {filteredArtifacts.length}{' '}
              {filteredArtifacts.length === 1 ? 'artifact' : 'artifacts'} found
            </Typography>
          </Box>

          {(search || typeFilter !== 'all' || statusFilter !== 'all') && (
            <Button size="small" onClick={clearFilters}>
              Clear filters
            </Button>
          )}
        </Box>

        {filteredArtifacts.length > 0 ? (
          <Box className="artifacts-grid">
            {filteredArtifacts.map(renderArtifactCard)}
          </Box>
        ) : (
          <Box className="artifacts-empty">
            <SearchOutlinedIcon />

            <Typography sx={{ fontWeight: 700 }}>No artifacts found</Typography>

            <Typography variant="body2" color="text.secondary">
              Try changing your search or filters.
            </Typography>

            <Button variant="outlined" onClick={clearFilters}>
              Clear filters
            </Button>
          </Box>
        )}
      </Box>

      <Menu
        anchorEl={menuState?.anchorEl}
        open={Boolean(menuState)}
        onClose={handleCloseMenu}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
        transformOrigin={{ vertical: 'top', horizontal: 'right' }}
      >
        <MenuItem
          onClick={() => {
            const artifact = getMenuArtifact();

            if (artifact) {
              setSelectedArtifact(artifact);
              handleCloseMenu();
            }
          }}
        >
          <VisibilityOutlinedIcon fontSize="small" sx={{ mr: 1.5 }} />
          View details
        </MenuItem>

        <MenuItem onClick={openRenameDialog}>
          <EditOutlinedIcon fontSize="small" sx={{ mr: 1.5 }} />
          Rename
        </MenuItem>

        {getMenuArtifact()?.status === 'failed' && (
          <MenuItem
            onClick={() => {
              const artifact = getMenuArtifact();

              if (artifact) {
                handleRetry(artifact);
              }
            }}
          >
            <RefreshRoundedIcon fontSize="small" sx={{ mr: 1.5 }} />
            Retry generation
          </MenuItem>
        )}

        <Divider />

        <MenuItem onClick={handleOpenDelete} sx={{ color: 'error.main' }}>
          <DeleteOutlineRoundedIcon fontSize="small" sx={{ mr: 1.5 }} />
          Delete
        </MenuItem>
      </Menu>

      <Dialog
        open={Boolean(selectedArtifact)}
        onClose={() => setSelectedArtifact(null)}
        fullWidth
        maxWidth="sm"
      >
        {selectedArtifact && (
          <>
            <DialogTitle>
              <Box className="artifact-dialog-title">
                <Typography variant="h6" sx={{ fontWeight: 700 }}>
                  Artifact details
                </Typography>

                <IconButton
                  size="small"
                  onClick={() => setSelectedArtifact(null)}
                  aria-label="Close artifact details"
                >
                  <CloseRoundedIcon />
                </IconButton>
              </Box>
            </DialogTitle>

            <DialogContent dividers>
              <Stack spacing={2}>
                <Box className="artifact-dialog-file">
                  <Box
                    className={`artifact-dialog-file__icon artifact-dialog-file__icon--${TYPE_CONFIG[selectedArtifact.type].className}`}
                  >
                    {TYPE_CONFIG[selectedArtifact.type].icon}
                  </Box>

                  <Box sx={{ minWidth: 0 }}>
                    <Typography
                      variant="subtitle1"
                      sx={{
                        fontWeight: 700,
                        overflowWrap: 'anywhere',
                      }}
                    >
                      {selectedArtifact.title}
                    </Typography>

                    <Typography variant="body2" color="text.secondary">
                      {TYPE_CONFIG[selectedArtifact.type].label}
                    </Typography>
                  </Box>
                </Box>

                <Divider />

                <Box className="artifact-detail-row">
                  <Typography variant="body2" color="text.secondary">
                    Status
                  </Typography>

                  <Chip
                    size="small"
                    color={STATUS_CONFIG[selectedArtifact.status].color}
                    icon={STATUS_CONFIG[selectedArtifact.status].icon}
                    label={STATUS_CONFIG[selectedArtifact.status].label}
                    variant="outlined"
                  />
                </Box>

                <Box className="artifact-detail-row">
                  <Typography variant="body2" color="text.secondary">
                    Created
                  </Typography>

                  <Typography variant="body2">
                    {formatDate(selectedArtifact.createdAt)}
                  </Typography>
                </Box>

                <Box className="artifact-detail-row">
                  <Typography variant="body2" color="text.secondary">
                    File format
                  </Typography>

                  <Typography variant="body2">
                    {selectedArtifact.type.toUpperCase()}
                  </Typography>
                </Box>

                <Box className="artifact-detail-row">
                  <Typography variant="body2" color="text.secondary">
                    Template ID
                  </Typography>

                  <Typography variant="body2">
                    {selectedArtifact.templateId ?? 'Not specified'}
                  </Typography>
                </Box>

                <Alert severity="info">
                  This artifact currently contains mock metadata only. File
                  preview and download will be available when generated file
                  content is connected.
                </Alert>
              </Stack>
            </DialogContent>

            <DialogActions sx={{ p: 2 }}>
              <Button onClick={() => setSelectedArtifact(null)}>Close</Button>

              {selectedArtifact.status === 'failed' && (
                <Button
                  variant="contained"
                  startIcon={<RefreshRoundedIcon />}
                  onClick={() => {
                    handleRetry(selectedArtifact);
                    setSelectedArtifact(null);
                  }}
                >
                  Retry
                </Button>
              )}
            </DialogActions>
          </>
        )}
      </Dialog>

      <Dialog
        open={renameDialogOpen}
        onClose={() => setRenameDialogOpen(false)}
        fullWidth
        maxWidth="xs"
      >
        <DialogTitle>Rename artifact</DialogTitle>

        <DialogContent>
          <TextField
            autoFocus
            fullWidth
            label="Artifact name"
            value={renameValue}
            onChange={(event) => setRenameValue(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter') {
                handleRename();
              }
            }}
            sx={{ mt: 1 }}
          />
        </DialogContent>

        <DialogActions sx={{ p: 2 }}>
          <Button
            onClick={() => {
              setRenameDialogOpen(false);
              setRenameArtifactId(null);
              setRenameValue('');
            }}
          >
            Cancel
          </Button>

          <Button
            variant="contained"
            onClick={handleRename}
            disabled={!renameValue.trim()}
          >
            Save
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog
        open={deleteDialogOpen}
        onClose={() => setDeleteDialogOpen(false)}
        maxWidth="xs"
        fullWidth
      >
        <DialogTitle>Delete artifact?</DialogTitle>

        <DialogContent>
          <Typography variant="body2" color="text.secondary">
            Are you sure you want to delete{' '}
            <strong>{artifactToDelete?.title}</strong>? This action only removes
            the item from the current mock UI state.
          </Typography>
        </DialogContent>

        <DialogActions sx={{ p: 2 }}>
          <Button onClick={() => setDeleteDialogOpen(false)}>Cancel</Button>

          <Button color="error" variant="contained" onClick={handleDelete}>
            Delete
          </Button>
        </DialogActions>
      </Dialog>

      <Snackbar
        open={snackbar.open}
        autoHideDuration={4000}
        onClose={() => setSnackbar((current) => ({ ...current, open: false }))}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}
      >
        <Alert
          severity={snackbar.severity}
          variant="filled"
          onClose={() =>
            setSnackbar((current) => ({ ...current, open: false }))
          }
        >
          {snackbar.message}
        </Alert>
      </Snackbar>
    </Box>
  );
}

export default ArtifactsPage;
