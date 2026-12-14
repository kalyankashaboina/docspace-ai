import { Alert, Button } from '@mui/material';
import type { FetchBaseQueryError } from '@reduxjs/toolkit/query';
import type { SerializedError } from '@reduxjs/toolkit';

type ApiError = FetchBaseQueryError | SerializedError | undefined;

interface ApiErrorAlertProps {
  error: ApiError;
  onRetry?: () => void;
  compact?: boolean;
}

function getStatus(error: ApiError): number | string | undefined {
  if (!error || !('status' in error)) return undefined;
  return error.status;
}

function getMessage(error: ApiError): string | undefined {
  if (!error) return undefined;
  if ('status' in error) {
    if ('data' in error && typeof error.data === 'object' && error.data !== null) {
      const data = error.data as { message?: unknown; detail?: unknown };
      if (typeof data.message === 'string') return data.message;
      if (typeof data.detail === 'string') return data.detail;
      if (Array.isArray(data.detail)) {
        const messages = data.detail
          .map((item) => {
            if (typeof item !== 'object' || item === null || !('msg' in item)) {
              return undefined;
            }
            return typeof item.msg === 'string' ? item.msg : undefined;
          })
          .filter((message): message is string => Boolean(message));
        if (messages.length > 0) return messages.join('; ');
      }
    }
    if ('error' in error && typeof error.error === 'string') return error.error;
  }
  if ('message' in error && typeof error.message === 'string')
    return error.message;
  return undefined;
}

function ApiErrorAlert({
  error,
  onRetry,
  compact = false,
}: ApiErrorAlertProps) {
  const status = getStatus(error);
  const message = getMessage(error);

  const severity: 'error' | 'warning' = 'error';
  let title = 'Request failed';
  let description =
    message || 'We could not complete this request. Please try again.';

  if (status === 401) {
    title = 'Your session has expired';
    description = 'Please sign in again to continue.';
  } else if (status === 403) {
    title = 'Access denied';
    description =
      'Your account does not have permission to perform this action.';
  } else if (status === 404) {
    title = 'Resource not found';
    description = message || 'The requested resource could not be found.';
  } else if (status === 'FETCH_ERROR' || status === 'TIMEOUT_ERROR') {
    title = 'Server unavailable';
    description =
      'Unable to reach the server. Check your connection and try again.';
  } else if (status === 500 || status === 'PARSING_ERROR') {
    title = 'Server error';
    description = 'Something went wrong while processing your request.';
  } else if (status === 422) {
    title = 'Invalid request';
    description = message || 'Some submitted information was not accepted.';
  }

  return (
    <Alert
      severity={severity}
      variant="outlined"
      sx={compact ? undefined : { alignItems: 'center' }}
      action={
        onRetry ? (
          <Button color="inherit" size="small" onClick={onRetry}>
            Retry
          </Button>
        ) : undefined
      }
    >
      <strong>{title}</strong> {description}
    </Alert>
  );
}

export default ApiErrorAlert;
