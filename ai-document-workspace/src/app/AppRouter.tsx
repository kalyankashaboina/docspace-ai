import { createBrowserRouter, Navigate } from 'react-router-dom';

import { ROUTES } from '../constants/routes';
import LoginPage from '../pages/auth/LoginPage';
import ProviderSetupPage from '../pages/setup/ProviderSetupPage';
import ChatPage from '../pages/chat/ChatPage';
import SettingsPage from '../pages/settings/SettingsPage';
import DocumentsPage from '../pages/documents/DocumentsPage';

import { ProtectedRoute, PublicRoute, RootRedirect } from './AuthRoute';
import UnauthorizedPage from '../pages/errors/UnauthorizedPage';
import ForbiddenPage from '../pages/errors/ForbiddenPage';

export const router = createBrowserRouter([
  {
    path: '/',
    element: <RootRedirect />,
  },
  {
    element: <PublicRoute />,
    children: [{ path: ROUTES.LOGIN, element: <LoginPage /> }],
  },
  {
    element: <ProtectedRoute />,
    children: [
      { path: '/setup/provider', element: <ProviderSetupPage /> },
      { path: ROUTES.CHAT, element: <ChatPage /> },
      { path: ROUTES.DOCUMENTS, element: <DocumentsPage /> },
      { path: ROUTES.SETTINGS, element: <SettingsPage /> },
      { path: '/401', element: <UnauthorizedPage /> },
      { path: '/403', element: <ForbiddenPage /> },
    ],
  },
  {
    path: '*',
    element: <Navigate to="/" replace />,
  },
]);
