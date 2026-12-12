import { Routes, Route, Navigate } from 'react-router-dom';
import { AppLayout } from './components/AppLayout';
import HomePage from './pages/HomePage';
import AuthPage from './pages/AuthPage';
import DashboardPage from './pages/DashboardPage';
import PromptAnalyzerPage from './pages/PromptAnalyzerPage';
import PromptRewriterPage from './pages/PromptRewriterPage';
import PromptGeneratorPage from './pages/PromptGeneratorPage';
import PromptComparisonPage from './pages/PromptComparisonPage';
import DocumentAnalyzerPage from './pages/DocumentAnalyzerPage';
import ResumeAnalyzerPage from './pages/ResumeAnalyzerPage';
import ResumeBuilderPage from './pages/ResumeBuilderPage';
import ChatPage from './pages/ChatPage';
import AnalyticsPage from './pages/AnalyticsPage';
import AdminPage from './pages/AdminPage';
import ProfilePage from './pages/ProfilePage';

function App() {
  return (
    <Routes>
      {/* Public Landing & Auth */}
      <Route path="/" element={<HomePage />} />
      <Route path="/auth" element={<AuthPage />} />

      {/* Main SaaS Application Layout */}
      <Route element={<AppLayout />}>
        <Route path="/dashboard" element={<DashboardPage />} />
        <Route path="/analyzer" element={<PromptAnalyzerPage />} />
        <Route path="/rewriter" element={<PromptRewriterPage />} />
        <Route path="/generator" element={<PromptGeneratorPage />} />
        <Route path="/comparison" element={<PromptComparisonPage />} />
        <Route path="/document-analyzer" element={<DocumentAnalyzerPage />} />
        <Route path="/resume-analyzer" element={<ResumeAnalyzerPage />} />
        <Route path="/resume-builder" element={<ResumeBuilderPage />} />
        <Route path="/chat" element={<ChatPage />} />
        <Route path="/analytics" element={<AnalyticsPage />} />
        <Route path="/admin" element={<AdminPage />} />
        <Route path="/profile" element={<ProfilePage />} />
      </Route>

      {/* Fallback */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default App;
