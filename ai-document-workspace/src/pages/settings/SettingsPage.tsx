import { useMemo, useState } from 'react';

import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  Divider,
  InputAdornment,
  MenuItem,
  Stack,
  TextField,
  Typography,
} from '@mui/material';

import PaletteOutlinedIcon from '@mui/icons-material/PaletteOutlined';
import SmartToyOutlinedIcon from '@mui/icons-material/SmartToyOutlined';
import InfoOutlinedIcon from '@mui/icons-material/InfoOutlined';
import VisibilityOutlinedIcon from '@mui/icons-material/VisibilityOutlined';
import VisibilityOffOutlinedIcon from '@mui/icons-material/VisibilityOffOutlined';
import CheckCircleRoundedIcon from '@mui/icons-material/CheckCircleRounded';
import AutoAwesomeRoundedIcon from '@mui/icons-material/AutoAwesomeRounded';

import { useAppDispatch, useAppSelector } from '../../store/hooks';

import {
  setThemePreference,
  type ThemePreference,
} from '../../store/slices/uiSlice';

import {
  setSelectedProvider,
  setSelectedModel,
  setProviderConfigured,
  type AIProvider,
} from '../../store/slices/providerSlice';

import { mockProviders, mockModels } from '../../mocks/data/providers';

import Sidebar from '../../components/layout/Sidebar/Sidebar';

import './SettingsPage.scss';

type SettingsSection = 'appearance' | 'provider' | 'about';

const PROVIDER_LABELS: Record<AIProvider, string> = {
  openai: 'OpenAI',
  'azure-openai': 'Azure OpenAI',
  gemini: 'Google Gemini',
  anthropic: 'Anthropic',
};

function SettingsPage() {
  const dispatch = useAppDispatch();

  const themePreference = useAppSelector((state) => state.ui.themePreference);

  const {
    selectedProvider,
    selectedModel,
    isProviderConfigured,
    hasSkippedSetup,
  } = useAppSelector((state) => state.provider);

  const [activeSection, setActiveSection] =
    useState<SettingsSection>('appearance');

  const [draftProvider, setDraftProvider] = useState<AIProvider | null>(
    selectedProvider,
  );

  const [draftModel, setDraftModel] = useState<string | null>(selectedModel);

  const [apiKey, setApiKey] = useState('');
  const [showApiKey, setShowApiKey] = useState(false);
  const [providerError, setProviderError] = useState('');
  const [providerSuccess, setProviderSuccess] = useState(false);

  const availableModels = useMemo(() => {
    if (!draftProvider) {
      return [];
    }

    return mockModels.filter((model) => model.provider === draftProvider);
  }, [draftProvider]);

  const handleProviderChange = (provider: AIProvider) => {
    setDraftProvider(provider);

    const firstModel = mockModels.find((model) => model.provider === provider);

    setDraftModel(firstModel?.id ?? null);
    setProviderError('');
    setProviderSuccess(false);
  };

  const handleSaveProvider = () => {
    setProviderError('');
    setProviderSuccess(false);

    if (!draftProvider) {
      setProviderError('Please select an AI provider.');
      return;
    }

    if (!draftModel) {
      setProviderError('Please select a model.');
      return;
    }

    if (!apiKey.trim()) {
      setProviderError('Please enter your API key to configure the provider.');
      return;
    }

    /*
     * UI-only configuration.
     * The API key is deliberately not stored in Redux,
     * localStorage, or sent to a backend.
     */
    dispatch(setSelectedProvider(draftProvider));
    dispatch(setSelectedModel(draftModel));
    dispatch(setProviderConfigured(true));

    setApiKey('');
    setShowApiKey(false);
    setProviderSuccess(true);
  };

  const renderAppearanceSettings = () => (
    <Stack spacing={3}>
      <Box>
        <Typography variant="h6" className="settings-section-title">
          Appearance
        </Typography>

        <Typography color="text.secondary" variant="body2">
          Customize how DocSpace looks on your device.
        </Typography>
      </Box>

      <Card variant="outlined" className="settings-card">
        <CardContent>
          <Stack
            direction={{ xs: 'column', sm: 'row' }}
            spacing={2}
            sx={{
              justifyContent: 'space-between',
              alignItems: {
                xs: 'flex-start',
                sm: 'center',
              },
            }}
          >
            <Box>
              <Typography sx={{ fontWeight: 700 }}>Theme preference</Typography>

              <Typography variant="body2" color="text.secondary">
                Choose the appearance that works best for you.
              </Typography>
            </Box>

            <TextField
              select
              size="small"
              value={themePreference}
              onChange={(event) =>
                dispatch(
                  setThemePreference(event.target.value as ThemePreference),
                )
              }
              className="settings-theme-select"
              aria-label="Theme preference"
            >
              <MenuItem value="light">Light</MenuItem>
              <MenuItem value="dark">Dark</MenuItem>
              <MenuItem value="system">System default</MenuItem>
            </TextField>
          </Stack>

          <Divider sx={{ my: 2.5 }} />

          <Typography variant="body2" color="text.secondary">
            System default automatically follows your operating system's light
            or dark appearance preference.
          </Typography>
        </CardContent>
      </Card>

      <Box>
        <Typography sx={{ fontWeight: 700, mb: 1.5 }}>Theme preview</Typography>

        <Box className="settings-theme-preview">
          <Box className="settings-theme-preview__panel">
            <Box className="settings-theme-preview__sidebar">
              <Box />
              <Box />
              <Box />
            </Box>

            <Box className="settings-theme-preview__content">
              <Box className="settings-theme-preview__header" />
              <Box className="settings-theme-preview__line" />
              <Box className="settings-theme-preview__line short" />
              <Box className="settings-theme-preview__card" />
            </Box>
          </Box>

          <Box className="settings-theme-preview__description">
            <Typography sx={{ fontWeight: 700 }}>
              {themePreference === 'system'
                ? 'System appearance'
                : `${themePreference === 'dark' ? 'Dark' : 'Light'} appearance`}
            </Typography>

            <Typography variant="body2" color="text.secondary">
              Your theme preference is applied across the workspace.
            </Typography>
          </Box>
        </Box>
      </Box>
    </Stack>
  );

  const renderProviderSettings = () => (
    <Stack spacing={3}>
      <Box>
        <Typography variant="h6" className="settings-section-title">
          AI provider
        </Typography>

        <Typography variant="body2" color="text.secondary">
          Configure the AI provider and model used for conversations, document
          analysis, and generated artifacts.
        </Typography>
      </Box>

      <Alert
        severity={isProviderConfigured ? 'success' : 'info'}
        icon={
          isProviderConfigured ? (
            <CheckCircleRoundedIcon />
          ) : (
            <InfoOutlinedIcon />
          )
        }
      >
        {isProviderConfigured
          ? `Your ${selectedProvider ? PROVIDER_LABELS[selectedProvider] : 'AI provider'} configuration is active in this UI session.`
          : hasSkippedSetup
            ? 'You skipped provider setup. Configure a provider to enable AI-powered features.'
            : 'No AI provider has been configured yet.'}
      </Alert>

      <Card variant="outlined" className="settings-card">
        <CardContent>
          <Typography sx={{ fontWeight: 700, mb: 2 }}>
            Select provider
          </Typography>

          <Box className="settings-provider-grid">
            {mockProviders.map((provider) => {
              const isSelected = draftProvider === provider.id;

              return (
                <button
                  type="button"
                  key={provider.id}
                  className={`settings-provider-option ${
                    isSelected ? 'settings-provider-option--selected' : ''
                  }`}
                  onClick={() =>
                    handleProviderChange(provider.id as AIProvider)
                  }
                >
                  <Box className="settings-provider-option__content">
                    <Typography sx={{ fontWeight: 700 }}>
                      {provider.name}
                    </Typography>

                    <Typography variant="body2" color="text.secondary">
                      {provider.description}
                    </Typography>
                  </Box>

                  {isSelected && (
                    <CheckCircleRoundedIcon color="primary" fontSize="small" />
                  )}
                </button>
              );
            })}
          </Box>

          <Divider sx={{ my: 3 }} />

          <Stack spacing={2.5}>
            <Box>
              <Typography sx={{ fontWeight: 700, mb: 1 }}>Model</Typography>

              <TextField
                select
                fullWidth
                size="small"
                label="Select AI model"
                value={draftModel ?? ''}
                disabled={!draftProvider}
                onChange={(event) => {
                  setDraftModel(event.target.value);
                  setProviderSuccess(false);
                  setProviderError('');
                }}
                helperText={
                  draftProvider
                    ? 'Select the model you want to use.'
                    : 'Select a provider first.'
                }
              >
                {availableModels.map((model) => (
                  <MenuItem key={model.id} value={model.id}>
                    <Box>
                      <Typography variant="body2" sx={{ fontWeight: 600 }}>
                        {model.name}
                      </Typography>

                      <Typography variant="caption" color="text.secondary">
                        {model.description}
                      </Typography>
                    </Box>
                  </MenuItem>
                ))}
              </TextField>
            </Box>

            <Box>
              <Typography sx={{ fontWeight: 700, mb: 1 }}>API key</Typography>

              <TextField
                fullWidth
                size="small"
                label="Enter API key"
                placeholder="Enter your provider API key"
                type={showApiKey ? 'text' : 'password'}
                value={apiKey}
                disabled={!draftProvider}
                autoComplete="off"
                onChange={(event) => {
                  setApiKey(event.target.value);
                  setProviderError('');
                  setProviderSuccess(false);
                }}
                slotProps={{
                  input: {
                    endAdornment: (
                      <InputAdornment position="end">
                        <Button
                          color="inherit"
                          size="small"
                          onClick={() => setShowApiKey((current) => !current)}
                          aria-label={
                            showApiKey ? 'Hide API key' : 'Show API key'
                          }
                        >
                          {showApiKey ? (
                            <VisibilityOffOutlinedIcon fontSize="small" />
                          ) : (
                            <VisibilityOutlinedIcon fontSize="small" />
                          )}
                        </Button>
                      </InputAdornment>
                    ),
                  },
                }}
                helperText="The key is used only to simulate configuration in this UI preview."
              />
            </Box>

            {providerError && <Alert severity="error">{providerError}</Alert>}

            {providerSuccess && (
              <Alert severity="success">
                Provider configuration updated successfully in the UI.
              </Alert>
            )}

            <Button
              variant="contained"
              onClick={handleSaveProvider}
              disabled={!draftProvider || !draftModel || !apiKey.trim()}
              sx={{
                alignSelf: { xs: 'stretch', sm: 'flex-start' },
                minHeight: 42,
                px: 3,
              }}
            >
              Save provider configuration
            </Button>
          </Stack>
        </CardContent>
      </Card>

      <Alert severity="warning">
        <Typography variant="body2" sx={{ fontWeight: 700 }}>
          Credential handling is not connected yet.
        </Typography>

        <Typography variant="body2">
          This is a frontend preview. API keys are not transmitted, persisted,
          or securely stored. Real credential management will be implemented
          during backend integration.
        </Typography>
      </Alert>
    </Stack>
  );

  const renderAboutSettings = () => (
    <Stack spacing={3}>
      <Box>
        <Typography variant="h6" className="settings-section-title">
          About DocSpace
        </Typography>

        <Typography variant="body2" color="text.secondary">
          Workspace information and application details.
        </Typography>
      </Box>

      <Card variant="outlined" className="settings-card">
        <CardContent>
          <Stack
            direction="row"
            spacing={2}
            sx={{
              alignItems: 'center',
            }}
          >
            <Box className="settings-about-icon">
              <AutoAwesomeRoundedIcon />
            </Box>

            <Box>
              <Typography sx={{ fontWeight: 700 }}>DocSpace</Typography>

              <Typography variant="body2" color="text.secondary">
                AI-powered document workspace
              </Typography>
            </Box>
          </Stack>

          <Divider sx={{ my: 2.5 }} />

          <Stack spacing={2}>
            <Box className="settings-about-row">
              <Typography color="text.secondary">Application</Typography>
              <Typography sx={{ fontWeight: 600 }}>DocSpace</Typography>
            </Box>

            <Box className="settings-about-row">
              <Typography color="text.secondary">Environment</Typography>
              <Chip label="Development preview" size="small" />
            </Box>

            <Box className="settings-about-row">
              <Typography color="text.secondary">
                Backend integration
              </Typography>
              <Chip label="Not connected" size="small" color="warning" />
            </Box>
          </Stack>
        </CardContent>
      </Card>
    </Stack>
  );

  return (
    <Box className="settings-page">
      <Sidebar />

      <Box component="main" className="settings-main">
        <Box className="settings-header">
          <Box>
            <Typography variant="h5" sx={{ fontWeight: 700 }}>
              Settings
            </Typography>

            <Typography variant="body2" color="text.secondary">
              Manage your workspace preferences and AI configuration.
            </Typography>
          </Box>
        </Box>

        <Box className="settings-layout">
          <Box
            component="nav"
            className="settings-navigation"
            aria-label="Settings navigation"
          >
            <Typography
              variant="overline"
              color="text.secondary"
              className="settings-navigation__label"
            >
              PREFERENCES
            </Typography>

            <button
              type="button"
              className={`settings-navigation__item ${
                activeSection === 'appearance'
                  ? 'settings-navigation__item--active'
                  : ''
              }`}
              onClick={() => setActiveSection('appearance')}
            >
              <PaletteOutlinedIcon fontSize="small" />
              <span>Appearance</span>
            </button>

            <button
              type="button"
              className={`settings-navigation__item ${
                activeSection === 'provider'
                  ? 'settings-navigation__item--active'
                  : ''
              }`}
              onClick={() => setActiveSection('provider')}
            >
              <SmartToyOutlinedIcon fontSize="small" />
              <span>AI provider</span>
            </button>

            <Divider sx={{ my: 1.5 }} />

            <Typography
              variant="overline"
              color="text.secondary"
              className="settings-navigation__label"
            >
              INFORMATION
            </Typography>

            <button
              type="button"
              className={`settings-navigation__item ${
                activeSection === 'about'
                  ? 'settings-navigation__item--active'
                  : ''
              }`}
              onClick={() => setActiveSection('about')}
            >
              <InfoOutlinedIcon fontSize="small" />
              <span>About</span>
            </button>
          </Box>

          <Box className="settings-content">
            {activeSection === 'appearance' && renderAppearanceSettings()}
            {activeSection === 'provider' && renderProviderSettings()}
            {activeSection === 'about' && renderAboutSettings()}
          </Box>
        </Box>
      </Box>
    </Box>
  );
}

export default SettingsPage;
