import { Navigate, Outlet } from 'react-router-dom';
import { Box, CircularProgress } from '@mui/material';

import { ROUTES } from '../constants/routes';
import { useGetCurrentUserQuery } from '../store/api/authApi';

function AuthLoading() {
  return (
    <Box
      sx={{
        minHeight: '100dvh',
        display: 'grid',
        placeItems: 'center',
      }}
    >
      <CircularProgress />
    </Box>
  );
}

export function RootRedirect() {
  const { data, isLoading, isFetching } = useGetCurrentUserQuery();

  if (isLoading || isFetching) {
    return <AuthLoading />;
  }

  return <Navigate to={data ? ROUTES.CHAT : ROUTES.LOGIN} replace />;
}

export function PublicRoute() {
  const { data, isLoading, isFetching } = useGetCurrentUserQuery();

  if (isLoading || isFetching) {
    return <AuthLoading />;
  }

  if (data) {
    return <Navigate to={ROUTES.CHAT} replace />;
  }

  return <Outlet />;
}

export function ProtectedRoute() {
  const { data, isLoading, isFetching, isError } = useGetCurrentUserQuery();

  if (isLoading || isFetching) {
    return <AuthLoading />;
  }

  if (isError || !data) {
    return <Navigate to={ROUTES.LOGIN} replace />;
  }

  return <Outlet />;
}
