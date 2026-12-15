import { useState } from 'react';

import {
  Alert,
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  IconButton,
  InputAdornment,
  Stack,
  TextField,
  Typography,
} from '@mui/material';
import CloseRoundedIcon from '@mui/icons-material/CloseRounded';
import VisibilityOutlinedIcon from '@mui/icons-material/VisibilityOutlined';
import VisibilityOffOutlinedIcon from '@mui/icons-material/VisibilityOffOutlined';

import {
  providerDefaults,
  providerOptions,
} from '../../config/providerCatalog';
import type { AIProvider } from '../../store/slices/providerSlice';
import {
  useSaveProviderConfigMutation,
  type ProviderConfig,
} from '../../store/api/providerApi';
import ApiErrorAlert from '../common/ApiErrorAlert/ApiErrorAlert';

interface ProviderConfigDialogProps {
  provider: AIProvider;
  existingConfig?: ProviderConfig;
  onClose: () => void;
  onSaved?: (provider: AIProvider, modelName: string) => void;
  onContinue?: () => void;
}

function ProviderConfigDialog({
  provider,
  existingConfig,
  onClose,
  onSaved,
  onContinue,
}: ProviderConfigDialogProps) {
  const providerOption = providerOptions.find(
    (option) => option.id === provider,
  );
  const savedConfig =
    existingConfig?.provider === provider ? existingConfig : undefined;
  const isAzureProvider = provider === 'azure-openai';
  const [modelName, setModelName] = useState(
    () =>
      savedConfig?.deployment_name ??
      providerDefaults[provider].modelName ??
      '',
  );
  const [endpoint, setEndpoint] = useState(
    () => savedConfig?.endpoint ?? providerDefaults[provider].endpoint,
  );
  const [apiVersion, setApiVersion] = useState(
    () => savedConfig?.api_version ?? (isAzureProvider ? '2024-10-21' : ''),
  );
  const [apiKey, setApiKey] = useState('');
  const [showApiKey, setShowApiKey] = useState(false);
  const [validationError, setValidationError] = useState('');
  const [success, setSuccess] = useState(false);
  const [
    saveProviderConfig,
    { error: saveError, isLoading, reset: resetSave },
  ] = useSaveProviderConfigMutation();

  const clearFeedback = () => {
    setValidationError('');
    setSuccess(false);
    resetSave();
  };

  const handleSave = async () => {
    clearFeedback();

    if (!modelName.trim()) {
      setValidationError('Enter the model ID you want to use.');
      return;
    }
    if (isAzureProvider && !endpoint.trim()) {
      setValidationError('Enter your Azure OpenAI resource endpoint.');
      return;
    }
    if (isAzureProvider && !apiVersion.trim()) {
      setValidationError('Enter your Azure OpenAI API version.');
      return;
    }
    if (!apiKey.trim() && !savedConfig) {
      setValidationError('Enter an API key to test this provider.');
      return;
    }

    const result = await saveProviderConfig({
      provider,
      deployment_name: modelName.trim(),
      endpoint: isAzureProvider
        ? endpoint.trim()
        : providerDefaults[provider].endpoint,
      api_version: isAzureProvider ? apiVersion.trim() : '',
      ...(apiKey.trim() ? { api_key: apiKey } : {}),
    });
    if ('error' in result) {
      return;
    }

    setApiKey('');
    setShowApiKey(false);
    setSuccess(true);
    onSaved?.(provider, modelName.trim());
  };

  const handleClose = () => {
    if (!isLoading) {
      onClose();
    }
  };

  return (
    <Dialog
      open
      onClose={handleClose}
      fullWidth
      maxWidth="sm"
      aria-labelledby="provider-config-dialog-title"
      aria-describedby="provider-config-dialog-description"
    >
      <DialogTitle
        id="provider-config-dialog-title"
        sx={{ display: 'flex', alignItems: 'flex-start', gap: 2, pr: 1.5 }}
      >
        <Stack spacing={0.5} sx={{ flex: 1 }}>
          {onContinue && (
            <Typography
              variant="overline"
              color="primary.main"
              sx={{ fontWeight: 700, lineHeight: 1.5 }}
            >
              STEP 2 OF 2
            </Typography>
          )}
          <Typography component="span" variant="h6" sx={{ fontWeight: 700 }}>
            Connect {providerOption?.name ?? 'AI provider'}
          </Typography>
          <Typography
            id="provider-config-dialog-description"
            component="span"
            variant="body2"
            color="text.secondary"
          >
            Enter your model details and API key. We’ll verify your credentials
            before saving.
          </Typography>
        </Stack>
        <IconButton
          aria-label="Close provider setup"
          onClick={handleClose}
          disabled={isLoading}
          size="small"
        >
          <CloseRoundedIcon />
        </IconButton>
      </DialogTitle>

      <DialogContent dividers>
        <Stack spacing={2.5} sx={{ pt: 1 }}>
          {providerOption?.description && (
            <Typography variant="body2" color="text.secondary">
              {providerOption.description}
            </Typography>
          )}

          <Typography
            variant="overline"
            color="text.secondary"
            sx={{ fontWeight: 700, lineHeight: 1 }}
          >
            MODEL DETAILS
          </Typography>

          {isAzureProvider && (
            <TextField
              autoFocus
              fullWidth
              label="Azure OpenAI endpoint"
              placeholder="https://your-resource.openai.azure.com"
              value={endpoint}
              onChange={(event) => {
                setEndpoint(event.target.value);
                clearFeedback();
              }}
              autoComplete="url"
              helperText="Use the HTTPS endpoint shown in your Azure resource."
            />
          )}

          <TextField
            autoFocus={!isAzureProvider}
            fullWidth
            label={isAzureProvider ? 'Deployment name' : 'Model ID'}
            placeholder={providerDefaults[provider].modelPlaceholder}
            value={modelName}
            onChange={(event) => {
              setModelName(event.target.value);
              clearFeedback();
            }}
            autoComplete="off"
            helperText={
              isAzureProvider
                ? 'Enter the exact deployment name configured in Azure.'
                : 'Enter a model ID available to your API key.'
            }
          />

          {isAzureProvider && (
            <TextField
              fullWidth
              label="API version"
              value={apiVersion}
              onChange={(event) => {
                setApiVersion(event.target.value);
                clearFeedback();
              }}
              autoComplete="off"
            />
          )}

          <Typography
            variant="overline"
            color="text.secondary"
            sx={{ fontWeight: 700, lineHeight: 1 }}
          >
            API CREDENTIALS
          </Typography>

          <TextField
            fullWidth
            label="API key"
            placeholder={
              savedConfig
                ? 'Enter a new key to replace the saved key'
                : 'Paste your API key'
            }
            type={showApiKey ? 'text' : 'password'}
            value={apiKey}
            onChange={(event) => {
              setApiKey(event.target.value);
              clearFeedback();
            }}
            autoComplete="new-password"
            slotProps={{
              input: {
                endAdornment: (
                  <InputAdornment position="end">
                    <IconButton
                      aria-label={showApiKey ? 'Hide API key' : 'Show API key'}
                      onClick={() => setShowApiKey((current) => !current)}
                      edge="end"
                    >
                      {showApiKey ? (
                        <VisibilityOffOutlinedIcon />
                      ) : (
                        <VisibilityOutlinedIcon />
                      )}
                    </IconButton>
                  </InputAdornment>
                ),
              },
            }}
            helperText={
              savedConfig
                ? 'Leave blank to keep and test the saved key, or enter a replacement.'
                : 'Your key is tested first and only saved when the connection succeeds.'
            }
          />

          {validationError && <Alert severity="error">{validationError}</Alert>}
          {saveError && <ApiErrorAlert error={saveError} />}
          {success && (
            <Alert severity="success" role="status">
              Connection verified and saved. {modelName.trim()} is ready to use
              with {providerOption?.name ?? 'your provider'}.
            </Alert>
          )}

          <Typography variant="caption" color="text.secondary">
            Your API key is never shown again after saving. You can update or
            remove this provider later in Settings.
          </Typography>
        </Stack>
      </DialogContent>

      <DialogActions sx={{ px: 3, py: 2, flexWrap: 'wrap', gap: 1 }}>
        {success ? (
          <>
            <Button onClick={handleClose}>Close</Button>
            {onContinue && (
              <Button variant="contained" onClick={onContinue}>
                Continue to chat
              </Button>
            )}
          </>
        ) : (
          <>
            <Button onClick={handleClose} disabled={isLoading}>
              Cancel
            </Button>
            <Button
              variant="contained"
              onClick={handleSave}
              disabled={
                isLoading ||
                !modelName.trim() ||
                (isAzureProvider && !endpoint.trim()) ||
                (isAzureProvider && !apiVersion.trim()) ||
                (!apiKey.trim() && !savedConfig)
              }
            >
              {isLoading ? 'Testing connection...' : 'Test connection & save'}
            </Button>
          </>
        )}
      </DialogActions>
    </Dialog>
  );
}

export default ProviderConfigDialog;
