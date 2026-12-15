import { useState } from 'react';

import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  Divider,
  MenuItem,
  Stack,
  TextField,
  Typography,
} from '@mui/material';

import PaletteOutlinedIcon from '@mui/icons-material/PaletteOutlined';
import SmartToyOutlinedIcon from '@mui/icons-material/SmartToyOutlined';
import InfoOutlinedIcon from '@mui/icons-material/InfoOutlined';
import CheckCircleRoundedIcon from '@mui/icons-material/CheckCircleRounded';
import AutoAwesomeRoundedIcon from '@mui/icons-material/AutoAwesomeRounded';

import { useAppDispatch, useAppSelector } from '../../store/hooks';

import {
  setThemePreference,
  type ThemePreference,
} from '../../store/slices/uiSlice';

import type { AIProvider } from '../../store/slices/providerSlice';

import { useGetCurrentUserQuery } from '../../store/api/authApi';
import { providerOptions } from '../../config/providerCatalog';
import {
  useDeleteProviderConfigMutation,
  useGetProviderConfigQuery,
} from '../../store/api/providerApi';
import ApiErrorAlert from '../../components/common/ApiErrorAlert/ApiErrorAlert';
import ProviderConfigDialog from '../../components/provider/ProviderConfigDialog';

import Sidebar from '../../components/layout/Sidebar/Sidebar';

import './SettingsPage.scss';

type SettingsSection = 'appearance' | 'provider' | 'about';

function SettingsPage() {
  const dispatch = useAppDispatch();

  const themePreference = useAppSelector((state) => state.ui.themePreference);
  const {
    data: currentUser,
    isLoading: isUserLoading,
    isError: isUserError,
  } = useGetCurrentUserQuery();

  const [activeSection, setActiveSection] =
    useState<SettingsSection>('appearance');

  const [providerToConfigure, setProviderToConfigure] =
    useState<AIProvider | null>(null);

  const {
    data: providerConfigResponse,
    isLoading: isProviderLoading,
    error: providerLoadError,
    refetch: refetchProviderConfig,
  } = useGetProviderConfigQuery();
  const providerConfig = providerConfigResponse?.data ?? null;
  const [
    deleteProviderConfig,
    { error: providerDeleteError, isLoading: isDeleting },
  ] = useDeleteProviderConfigMutation();

  const configuredProviderName = providerConfig
    ? providerOptions.find(
        (provider) => provider.id === providerConfig.provider,
      )?.name
    : undefined;
  const environmentLabel =
    import.meta.env.MODE === 'production'
      ? 'Production build'
      : 'Development build';
  const apiConnectionLabel = isUserLoading
    ? 'Checking…'
    : currentUser
      ? 'Connected'
      : isUserError
        ? 'Unavailable'
        : 'Unknown';
  const apiConnectionColor = isUserLoading
    ? 'default'
    : currentUser
      ? 'success'
      : isUserError
        ? 'warning'
        : 'default';
  const handleRemoveProvider = async () => {
    const result = await deleteProviderConfig();
    if ('error' in result) {
      return;
    }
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
          Configure the AI provider and model used for conversations and
          supported document analysis.
        </Typography>
      </Box>

      {isProviderLoading ? (
        <Alert
          severity="info"
          icon={<CircularProgress color="inherit" size={18} />}
          role="status"
        >
          Checking your saved provider connection…
        </Alert>
      ) : providerLoadError ? (
        <ApiErrorAlert
          error={providerLoadError}
          onRetry={() => {
            void refetchProviderConfig();
          }}
        />
      ) : (
        <Alert
          severity={providerConfig ? 'success' : 'info'}
          icon={
            providerConfig ? <CheckCircleRoundedIcon /> : <InfoOutlinedIcon />
          }
        >
          {providerConfig
            ? `Connected to ${configuredProviderName ?? 'AI provider'} with model "${providerConfig.deployment_name}".`
            : 'No provider is connected yet. Choose one below to enter your model and API key.'}
        </Alert>
      )}

      <Card variant="outlined" className="settings-card">
        <CardContent>
          <Typography sx={{ fontWeight: 700 }}>
            Choose an AI provider
          </Typography>
          <Typography
            variant="body2"
            color="text.secondary"
            sx={{ mt: 0.5, mb: 2 }}
          >
            Select a provider to open its setup form. We’ll test your key before
            saving it.
          </Typography>

          <Box className="settings-provider-grid">
            {providerOptions.map((provider) => {
              const isConfiguredProvider =
                providerConfig?.provider === provider.id;

              return (
                <button
                  type="button"
                  key={provider.id}
                  className={`settings-provider-option ${
                    isConfiguredProvider
                      ? 'settings-provider-option--selected'
                      : ''
                  }`}
                  onClick={() => setProviderToConfigure(provider.id)}
                  disabled={
                    provider.comingSoon ||
                    isProviderLoading ||
                    Boolean(providerLoadError)
                  }
                  aria-label={`Configure ${provider.name}`}
                  aria-haspopup="dialog"
                >
                  <Box className="settings-provider-option__content">
                    <Typography sx={{ fontWeight: 700 }}>
                      {provider.name}
                    </Typography>

                    <Typography variant="body2" color="text.secondary">
                      {provider.description}
                    </Typography>
                    {isConfiguredProvider && (
                      <Chip
                        color="success"
                        label="Connected"
                        size="small"
                        sx={{ alignSelf: 'flex-start', mt: 0.5 }}
                      />
                    )}
                    {provider.comingSoon && (
                      <Chip label="Coming soon" size="small" sx={{ mt: 1 }} />
                    )}
                    {!provider.comingSoon && (
                      <Typography
                        variant="caption"
                        color="primary.main"
                        sx={{ mt: 0.5, fontWeight: 600 }}
                      >
                        {isConfiguredProvider
                          ? 'Edit connection'
                          : 'Set up provider'}
                      </Typography>
                    )}
                  </Box>

                  {isConfiguredProvider && (
                    <CheckCircleRoundedIcon color="primary" fontSize="small" />
                  )}
                </button>
              );
            })}
          </Box>
        </CardContent>
      </Card>

      {providerDeleteError && <ApiErrorAlert error={providerDeleteError} />}
      {providerConfig && (
        <Button
          color="error"
          onClick={handleRemoveProvider}
          disabled={isDeleting || isProviderLoading}
          sx={{ alignSelf: { xs: 'stretch', sm: 'flex-start' } }}
        >
          Remove saved provider connection
        </Button>
      )}
      <Alert severity="info">
        API keys are tested before saving, encrypted at rest, and never shown
        again after a successful connection.
      </Alert>
      {providerToConfigure && (
        <ProviderConfigDialog
          key={providerToConfigure}
          provider={providerToConfigure}
          existingConfig={
            providerConfig?.provider === providerToConfigure
              ? providerConfig
              : undefined
          }
          onClose={() => setProviderToConfigure(null)}
        />
      )}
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
              <Typography color="text.secondary">Signed-in user</Typography>
              <Typography
                sx={{ fontWeight: 600, overflowWrap: 'anywhere' }}
                title={currentUser?.name}
              >
                {currentUser?.name ||
                  currentUser?.email.split('@')[0] ||
                  (isUserLoading ? 'Loading…' : 'Unavailable')}
              </Typography>
            </Box>

            <Box className="settings-about-row">
              <Typography color="text.secondary">Email</Typography>
              <Typography
                sx={{ fontWeight: 600, overflowWrap: 'anywhere' }}
                title={currentUser?.email}
              >
                {currentUser?.email || (isUserLoading ? 'Loading…' : '—')}
              </Typography>
            </Box>

            <Box className="settings-about-row">
              <Typography color="text.secondary">Application</Typography>
              <Typography sx={{ fontWeight: 600 }}>DocSpace</Typography>
            </Box>

            <Box className="settings-about-row">
              <Typography color="text.secondary">Build environment</Typography>
              <Chip label={environmentLabel} size="small" />
            </Box>

            <Box className="settings-about-row">
              <Typography color="text.secondary">API connection</Typography>
              <Chip
                label={apiConnectionLabel}
                size="small"
                color={apiConnectionColor}
              />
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
