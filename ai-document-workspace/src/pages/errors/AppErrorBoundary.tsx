import { Component, type ErrorInfo, type ReactNode } from 'react';
import ErrorBoundaryPage from './ErrorBoundaryPage';

interface Props {
  children: ReactNode;
}
interface State {
  hasError: boolean;
}

class AppErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false };

  static getDerivedStateFromError(): State {
    return { hasError: true };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    // Replace with your telemetry client when one is configured.
    console.error(
      'Unhandled application rendering error:',
      error,
      info.componentStack,
    );
  }

  handleRetry = () => {
    this.setState({ hasError: false });
  };

  render() {
    if (this.state.hasError)
      return <ErrorBoundaryPage onRetry={this.handleRetry} />;
    return this.props.children;
  }
}

export default AppErrorBoundary;
