import { useMemo, useState, type ReactNode } from 'react';
import { useNavigate } from 'react-router-dom';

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
  Snackbar,
  TextField,
  Typography,
} from '@mui/material';

import SearchOutlinedIcon from '@mui/icons-material/SearchOutlined';
import AutoAwesomeOutlinedIcon from '@mui/icons-material/AutoAwesomeOutlined';
import DescriptionOutlinedIcon from '@mui/icons-material/DescriptionOutlined';
import BusinessCenterOutlinedIcon from '@mui/icons-material/BusinessCenterOutlined';
import CodeOutlinedIcon from '@mui/icons-material/CodeOutlined';
import EventNoteOutlinedIcon from '@mui/icons-material/EventNoteOutlined';
import AccountBalanceOutlinedIcon from '@mui/icons-material/AccountBalanceOutlined';
import ScienceOutlinedIcon from '@mui/icons-material/ScienceOutlined';
import VisibilityOutlinedIcon from '@mui/icons-material/VisibilityOutlined';
import CloseRoundedIcon from '@mui/icons-material/CloseRounded';
import ArrowForwardRoundedIcon from '@mui/icons-material/ArrowForwardRounded';
import CheckCircleOutlineRoundedIcon from '@mui/icons-material/CheckCircleOutlineRounded';

import Sidebar from '../../components/layout/Sidebar/Sidebar';

import type { DocumentTemplate } from '../../types/template.types';
import { useGetTemplatesQuery } from '../../store/api/templateApi';
import ApiErrorAlert from '../../components/common/ApiErrorAlert/ApiErrorAlert';

import './TemplatesPage.scss';

const CATEGORY_ICONS: Record<string, ReactNode> = {
  Business: <BusinessCenterOutlinedIcon />,
  Technical: <CodeOutlinedIcon />,
  Productivity: <EventNoteOutlinedIcon />,
  Finance: <AccountBalanceOutlinedIcon />,
  Research: <ScienceOutlinedIcon />,
};

function TemplatesPage() {
  const navigate = useNavigate();
  const {
    data: templatesResponse,
    isLoading,
    error: templatesError,
  } = useGetTemplatesQuery();
  const templates = useMemo<DocumentTemplate[]>(
    () =>
      (templatesResponse?.data ?? []).map((template) => ({
        id: template.id,
        name: template.name,
        description: template.description,
        category: template.category,
        isFeatured: template.is_featured,
        prompt: template.prompt,
      })),
    [templatesResponse],
  );

  const [search, setSearch] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('All');

  const [selectedTemplate, setSelectedTemplate] =
    useState<DocumentTemplate | null>(null);

  const [snackbarOpen, setSnackbarOpen] = useState(false);

  const [selectedForUse, setSelectedForUse] = useState<DocumentTemplate | null>(
    null,
  );

  const categories = useMemo(
    () => [
      'All',
      ...Array.from(
        new Set(templates.map((template) => template.category)),
      ),
    ],
    [templates],
  );

  const filteredTemplates = useMemo(() => {
    const normalizedSearch = search.trim().toLowerCase();

    return templates.filter((template) => {
      const matchesCategory =
        selectedCategory === 'All' || template.category === selectedCategory;

      const matchesSearch =
        !normalizedSearch ||
        template.name.toLowerCase().includes(normalizedSearch) ||
        template.description.toLowerCase().includes(normalizedSearch) ||
        template.category.toLowerCase().includes(normalizedSearch);

      return matchesCategory && matchesSearch;
    });
  }, [templates, search, selectedCategory]);

  const featuredTemplates = useMemo(
    () => filteredTemplates.filter((template) => template.isFeatured),
    [filteredTemplates],
  );

  const regularTemplates = useMemo(
    () => filteredTemplates.filter((template) => !template.isFeatured),
    [filteredTemplates],
  );

  const handleUseTemplate = (template: DocumentTemplate) => {
    setSelectedForUse(template);
    setSelectedTemplate(null);
    setSnackbarOpen(true);
  };

  const handleContinueToChat = () => {
    setSnackbarOpen(false);
    setSelectedForUse(null);
    navigate('/chat', {
      state: {
        templatePrompt: selectedForUse?.prompt,
        templateName: selectedForUse?.name,
      },
    });
  };

  const renderTemplateCard = (template: DocumentTemplate) => {
    const categoryIcon = CATEGORY_ICONS[template.category] ?? (
      <DescriptionOutlinedIcon />
    );

    return (
      <Card key={template.id} variant="outlined" className="template-card">
        <Box className="template-card__preview">
          {template.thumbnail ? (
            <Box
              component="img"
              src={template.thumbnail}
              alt={`${template.name} preview`}
              className="template-card__thumbnail"
            />
          ) : (
            <Box className="template-card__mock-document">
              <Box className="template-card__mock-page">
                <Box className="template-card__mock-brand">
                  <AutoAwesomeOutlinedIcon />
                  <span>DOCSPACE</span>
                </Box>

                <Box className="template-card__mock-title" />

                <Box className="template-card__mock-line" />
                <Box className="template-card__mock-line medium" />
                <Box className="template-card__mock-line short" />

                <Box className="template-card__mock-section" />

                <Box className="template-card__mock-line" />
                <Box className="template-card__mock-line medium" />

                <Box className="template-card__mock-footer" />
              </Box>
            </Box>
          )}

          {template.isFeatured && (
            <Chip
              className="template-card__featured"
              size="small"
              icon={<AutoAwesomeOutlinedIcon />}
              label="Featured"
              color="primary"
            />
          )}
        </Box>

        <CardContent className="template-card__content">
          <Box className="template-card__category">
            {categoryIcon}

            <Typography variant="caption" color="text.secondary">
              {template.category}
            </Typography>
          </Box>

          <Typography
            variant="subtitle1"
            className="template-card__title"
            sx={{ fontWeight: 700 }}
          >
            {template.name}
          </Typography>

          <Typography
            variant="body2"
            color="text.secondary"
            className="template-card__description"
          >
            {template.description}
          </Typography>

          <Box className="template-card__actions">
            <Button
              size="small"
              color="inherit"
              startIcon={<VisibilityOutlinedIcon />}
              onClick={() => setSelectedTemplate(template)}
            >
              Preview
            </Button>

            <Button
              size="small"
              variant="contained"
              endIcon={<ArrowForwardRoundedIcon />}
              onClick={() => handleUseTemplate(template)}
            >
              Use template
            </Button>
          </Box>
        </CardContent>
      </Card>
    );
  };

  return (
    <Box className="templates-page">
      <Sidebar />

      <Box component="main" className="templates-main">
        <Box className="templates-header">
          <Box>
            <Typography variant="h5" sx={{ fontWeight: 700 }}>
              Templates
            </Typography>

            <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
              Start with a structured template for your next document.
            </Typography>
          </Box>
        </Box>

        <Box className="templates-intro">
          <Box className="templates-intro__content">
            <Chip
              icon={<AutoAwesomeOutlinedIcon />}
              label="DOCUMENT TEMPLATES"
              size="small"
              color="primary"
              variant="outlined"
            />

            <Typography variant="h4" className="templates-intro__title">
              A better starting point for every document.
            </Typography>

            <Typography
              variant="body2"
              color="text.secondary"
              className="templates-intro__description"
            >
              Explore ready-made structures for reports, proposals, technical
              documentation, and more.
            </Typography>
          </Box>

          {templatesError && <ApiErrorAlert error={templatesError} />}

          {isLoading && (
            <Typography color="text.secondary">Loading templates…</Typography>
          )}

          <Box className="templates-intro__decoration">
            <Box className="templates-intro__decoration-icon">
              <DescriptionOutlinedIcon />
            </Box>

            <Box className="templates-intro__decoration-card card-one" />
            <Box className="templates-intro__decoration-card card-two" />
          </Box>
        </Box>

        <Box className="templates-toolbar">
          <TextField
            size="small"
            fullWidth
            placeholder="Search templates..."
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            className="templates-search"
            slotProps={{
              input: {
                startAdornment: (
                  <InputAdornment position="start">
                    <SearchOutlinedIcon fontSize="small" />
                  </InputAdornment>
                ),
                endAdornment: search ? (
                  <InputAdornment position="end">
                    <IconButton
                      size="small"
                      aria-label="Clear template search"
                      onClick={() => setSearch('')}
                      edge="end"
                    >
                      <CloseRoundedIcon fontSize="small" />
                    </IconButton>
                  </InputAdornment>
                ) : undefined,
              },
            }}
          />
        </Box>

        <Box className="templates-categories">
          <Typography
            variant="body2"
            sx={{ fontWeight: 700 }}
            className="templates-categories__label"
          >
            Categories
          </Typography>

          <Box className="templates-category-list">
            {categories.map((category) => (
              <Button
                key={category}
                size="small"
                variant={
                  selectedCategory === category ? 'contained' : 'outlined'
                }
                color={selectedCategory === category ? 'primary' : 'inherit'}
                onClick={() => setSelectedCategory(category)}
                className="templates-category-button"
                aria-pressed={selectedCategory === category}
              >
                {category}
              </Button>
            ))}
          </Box>
        </Box>

        {filteredTemplates.length > 0 ? (
          <Box className="templates-results">
            {featuredTemplates.length > 0 && (
              <Box className="templates-section">
                <Box className="templates-section__header">
                  <Box>
                    <Typography variant="h6" sx={{ fontWeight: 700 }}>
                      Featured templates
                    </Typography>

                    <Typography variant="body2" color="text.secondary">
                      Handpicked starting points for common workflows.
                    </Typography>
                  </Box>

                  <Chip
                    size="small"
                    label={`${featuredTemplates.length} templates`}
                    variant="outlined"
                  />
                </Box>

                <Box className="templates-grid">
                  {featuredTemplates.map(renderTemplateCard)}
                </Box>
              </Box>
            )}

            {regularTemplates.length > 0 && (
              <Box className="templates-section">
                <Box className="templates-section__header">
                  <Box>
                    <Typography variant="h6" sx={{ fontWeight: 700 }}>
                      {selectedCategory === 'All'
                        ? 'Explore templates'
                        : `${selectedCategory} templates`}
                    </Typography>

                    <Typography variant="body2" color="text.secondary">
                      Find a structure that fits your work.
                    </Typography>
                  </Box>

                  <Chip
                    size="small"
                    label={`${regularTemplates.length} templates`}
                    variant="outlined"
                  />
                </Box>

                <Box className="templates-grid">
                  {regularTemplates.map(renderTemplateCard)}
                </Box>
              </Box>
            )}
          </Box>
        ) : (
          <Box className="templates-empty">
            <SearchOutlinedIcon />

            <Typography sx={{ fontWeight: 700 }}>No templates found</Typography>

            <Typography variant="body2" color="text.secondary">
              Try another search term or choose a different category.
            </Typography>

            <Button
              variant="outlined"
              onClick={() => {
                setSearch('');
                setSelectedCategory('All');
              }}
            >
              Clear filters
            </Button>
          </Box>
        )}

        <Dialog
          open={Boolean(selectedTemplate)}
          onClose={() => setSelectedTemplate(null)}
          fullWidth
          maxWidth="sm"
        >
          {selectedTemplate && (
            <>
              <DialogTitle>
                <Box className="templates-dialog-title">
                  <Box>
                    <Typography variant="h6" sx={{ fontWeight: 700 }}>
                      {selectedTemplate.name}
                    </Typography>

                    <Typography variant="body2" color="text.secondary">
                      {selectedTemplate.category}
                    </Typography>
                  </Box>

                  <IconButton
                    size="small"
                    onClick={() => setSelectedTemplate(null)}
                    aria-label="Close template preview"
                  >
                    <CloseRoundedIcon />
                  </IconButton>
                </Box>
              </DialogTitle>

              <DialogContent dividers>
                <Box className="templates-preview-document">
                  <Box className="templates-preview-document__page">
                    <Box className="templates-preview-document__brand">
                      <AutoAwesomeOutlinedIcon />

                      <Typography variant="caption" sx={{ fontWeight: 700 }}>
                        DOCSPACE
                      </Typography>
                    </Box>

                    <Typography
                      variant="h5"
                      sx={{ fontWeight: 700, mt: 4, mb: 1 }}
                    >
                      {selectedTemplate.name}
                    </Typography>

                    <Typography variant="body2" color="text.secondary">
                      {selectedTemplate.description}
                    </Typography>

                    <Divider sx={{ my: 3 }} />

                    <Typography sx={{ fontWeight: 700, mb: 1.5 }}>
                      Overview
                    </Typography>

                    <Box className="templates-preview-line" />
                    <Box className="templates-preview-line" />
                    <Box className="templates-preview-line short" />

                    <Typography sx={{ fontWeight: 700, mt: 3, mb: 1.5 }}>
                      Key sections
                    </Typography>

                    <Box className="templates-preview-section">
                      <Typography variant="body2" sx={{ fontWeight: 600 }}>
                        1. Introduction
                      </Typography>

                      <Box className="templates-preview-line" />
                      <Box className="templates-preview-line short" />
                    </Box>

                    <Box className="templates-preview-section">
                      <Typography variant="body2" sx={{ fontWeight: 600 }}>
                        2. Main content
                      </Typography>

                      <Box className="templates-preview-line" />
                      <Box className="templates-preview-line short" />
                    </Box>

                    <Box className="templates-preview-section">
                      <Typography variant="body2" sx={{ fontWeight: 600 }}>
                        3. Conclusion
                      </Typography>

                      <Box className="templates-preview-line" />
                    </Box>
                  </Box>
                </Box>

                <Typography
                  variant="caption"
                  color="text.secondary"
                  sx={{ display: 'block', mt: 2 }}
                >
                  This is an illustrative preview of the template structure, not
                  a downloadable document.
                </Typography>
              </DialogContent>

              <DialogActions sx={{ p: 2 }}>
                <Button onClick={() => setSelectedTemplate(null)}>Close</Button>

                <Button
                  variant="contained"
                  onClick={() => handleUseTemplate(selectedTemplate)}
                >
                  Use this template
                </Button>
              </DialogActions>
            </>
          )}
        </Dialog>

        <Snackbar
          open={snackbarOpen}
          autoHideDuration={6000}
          onClose={() => setSnackbarOpen(false)}
          anchorOrigin={{
            vertical: 'bottom',
            horizontal: 'center',
          }}
        >
          <Alert
            severity="success"
            variant="filled"
            icon={<CheckCircleOutlineRoundedIcon />}
            onClose={() => setSnackbarOpen(false)}
            action={
              <Button
                color="inherit"
                size="small"
                onClick={handleContinueToChat}
              >
                Continue
              </Button>
            }
          >
            {selectedForUse
              ? `${selectedForUse.name} selected.`
              : 'Template selected.'}
          </Alert>
        </Snackbar>
      </Box>
    </Box>
  );
}

export default TemplatesPage;
