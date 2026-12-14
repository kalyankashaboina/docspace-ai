import { RouterProvider } from 'react-router-dom';

import { router } from './app/AppRouter';
import AppErrorBoundary from './pages/errors/AppErrorBoundary';

function App() {
  return (
    <AppErrorBoundary>
      <RouterProvider router={router} />
    </AppErrorBoundary>
  );
}

export default App;
