import { useState } from 'react';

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

import type { AIProvider } from '../../store/slices/providerSlice';

import { mockProviders } from '../../mocks/data/providers';
import {
  useDeleteProviderConfigMutation,
  useGetProviderConfigQuery,
  useSaveProviderConfigMutation,
} from '../../store/api/providerApi';
import ApiErrorAlert from '../../components/common/ApiErrorAlert/ApiErrorAlert';

import Sidebar from '../../components/layout/Sidebar/Sidebar';

import './SettingsPage.scss';

type SettingsSection = 'appearance' | 'provider' | 'about';

function SettingsPage() {
  const dispatch = useAppDispatch();

  const themePreference = useAppSelector((state) => state.ui.themePreference);

  const [activeSection, setActiveSection] =
    useState<SettingsSection>('appearance');

  const [draftProvider, setDraftProvider] =
    useState<AIProvider | null>('azure-openai');
  const [draftModel, setDraftModel] = useState('');
  const [endpoint, setEndpoint] = useState('');
  const [apiVersion, setApiVersion] = useState('');

  const [apiKey, setApiKey] = useState('');
  const [showApiKey, setShowApiKey] = useState(false);
  const [providerError, setProviderError] = useState('');
  const [providerSuccess, setProviderSuccess] = useState(false);

  const {
    data: providerConfigResponse,
    isLoading: isProviderLoading,
    error: providerLoadError,
    refetch: refetchProviderConfig,
  } = useGetProviderConfigQuery();
  const providerConfig = providerConfigResponse?.data ?? null;
  const [saveProviderConfig, { error: providerSaveError, isLoading: isSaving }] =
    useSaveProviderConfigMutation();
  const [
    deleteProviderConfig,
    { error: providerDeleteError, isLoading: isDeleting },
  ] = useDeleteProviderConfigMutation();

  const deploymentName =
    draftModel || providerConfig?.deployment_name || '';
  const resourceEndpoint = endpoint || providerConfig?.endpoint || '';
  const selectedApiVersion =
    apiVersion || providerConfig?.api_version || '2024-10-21';

  const handleProviderChange = (provider: AIProvider) => {
    setDraftProvider(provider);
    setProviderError('');
    setProviderSuccess(false);
  };

  const handleSaveProvider = async () => {
    setProviderError('');
    setProviderSuccess(false);

    if (draftProvider !== 'azure-openai') {
      setProviderError('Azure OpenAI is the only provider available right now.');
      return;
    }

    if (!deploymentName.trim()) {
      setProviderError('Please enter your Azure deployment name.');
      return;
    }

    if (!resourceEndpoint.trim()) {
      setProviderError('Please enter your Azure OpenAI endpoint.');
      return;
    }

    if (!apiKey.trim() && !providerConfig) {
      setProviderError('Please enter your API key to configure the provider.');
      return;
    }

    const result = await saveProviderConfig({
      provider: 'azure-openai',
      deployment_name: deploymentName.trim(),
      endpoint: resourceEndpoint.trim(),
      api_version: selectedApiVersion.trim(),
      ...(apiKey.trim() ? { api_key: apiKey } : {}),
    });
    if ('error' in result) {
      return;
    }
    setApiKey('');
    setShowApiKey(false);
    setProviderSuccess(true);
  };

  const handleRemoveProvider = async () => {
    const result = await deleteProviderConfig();
    if ('error' in result) {
      return;
    }
    setDraftModel('');
    setEndpoint('');
    setApiKey('');
    setProviderSuccess(false);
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
        severity={providerConfig ? 'success' : 'info'}
        icon={
          providerConfig ? (
            <CheckCircleRoundedIcon />
          ) : (
            <InfoOutlinedIcon />
          )
        }
      >
        {providerConfig
          ? `Your Azure OpenAI deployment "${providerConfig.deployment_name}" is configured for chat and image document analysis.`
          : 'No personal provider is configured. The application default will be used until you save your Azure OpenAI credentials.'}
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
                  onClick={() => handleProviderChange(provider.id)}
                  disabled={provider.comingSoon}
                >
                  <Box className="settings-provider-option__content">
                    <Typography sx={{ fontWeight: 700 }}>
                      {provider.name}
                    </Typography>

                    <Typography variant="body2" color="text.secondary">
                      {provider.description}
                    </Typography>
                    {provider.comingSoon && (
                      <Chip label="Coming soon" size="small" sx={{ mt: 1 }} />
                    )}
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
            <TextField
              fullWidth
              size="small"
              label="Azure OpenAI endpoint"
              placeholder="https://your-resource.openai.azure.com"
              value={resourceEndpoint}
              disabled={draftProvider !== 'azure-openai'}
              onChange={(event) => {
                setEndpoint(event.target.value);
                setProviderSuccess(false);
                setProviderError('');
              }}
              helperText="Use the HTTPS endpoint shown in your Azure resource."
            />

            <TextField
              fullWidth
              size="small"
              label="Azure deployment name"
              placeholder="your-deployment-name"
              value={deploymentName}
              disabled={draftProvider !== 'azure-openai'}
              onChange={(event) => {
                setDraftModel(event.target.value);
                setProviderSuccess(false);
                setProviderError('');
              }}
            />

            <TextField
              fullWidth
              size="small"
              label="API version"
              value={selectedApiVersion}
              disabled={draftProvider !== 'azure-openai'}
              onChange={(event) => {
                setApiVersion(event.target.value);
                setProviderSuccess(false);
                setProviderError('');
              }}
            />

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
                helperText={
                  providerConfig
                    ? 'Leave blank to keep the saved key. Enter a new key to replace it.'
                    : 'The key is encrypted on the server and is never returned to the browser.'
                }
              />
            </Box>

            {providerError && <Alert severity="error">{providerError}</Alert>}
            {providerLoadError && (
              <ApiErrorAlert
                error={providerLoadError}
                onRetry={() => {
                  void refetchProviderConfig();
                }}
              />
            )}
            {(providerSaveError || providerDeleteError) && (
              <ApiErrorAlert error={providerSaveError ?? providerDeleteError} />
            )}
            {providerSuccess && (
              <Alert severity="success">
                Your Azure OpenAI configuration was saved securely.
              </Alert>
            )}

            <Button
              variant="contained"
              onClick={handleSaveProvider}
              disabled={
                isProviderLoading ||
                isSaving ||
                isDeleting ||
                draftProvider !== 'azure-openai' ||
                !deploymentName.trim() ||
                !resourceEndpoint.trim() ||
                !selectedApiVersion.trim() ||
                (!apiKey.trim() && !providerConfig)
              }
              sx={{
                alignSelf: { xs: 'stretch', sm: 'flex-start' },
                minHeight: 42,
                px: 3,
              }}
            >
              Save provider configuration
            </Button>

            {providerConfig && (
              <Button
                color="error"
                onClick={handleRemoveProvider}
                disabled={isSaving || isDeleting}
                sx={{ alignSelf: { xs: 'stretch', sm: 'flex-start' } }}
              >
                Remove saved provider configuration
              </Button>
            )}
          </Stack>
        </CardContent>
      </Card>

      <Alert severity="info">
        <Typography variant="body2" sx={{ fontWeight: 700 }}>
          Credential security
        </Typography>

        <Typography variant="body2">
          Your key is encrypted before it is stored and is never sent back to
          this page. Only Azure OpenAI is currently available; other providers
          are coming soon.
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
