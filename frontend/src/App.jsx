import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { AuthProvider } from './contexts/AuthContext';
import Navbar from './components/Navbar/Navbar';
import ProtectedRoute from './components/ProtectedRoute/ProtectedRoute';
import DashboardLayout from './components/Layout/DashboardLayout';
import Landing from './pages/Landing/Landing';
import Login from './pages/Auth/Login';
import Register from './pages/Auth/Register';
import Dashboard from './pages/Dashboard/Dashboard';
import Orchestrator from './pages/Orchestrator/Orchestrator';
import AgentDetail from './pages/AgentDetail/AgentDetail';
import Profile from './pages/Profile/Profile';
import Providers from './pages/Providers/Providers';
import Analytics from './pages/Analytics/Analytics';
import PublicAgent from './pages/PublicAgent/PublicAgent';
import './App.css';

function App() {
  return (
    <Router>
      <AuthProvider>
        <div className="app">
          <Routes>
            {/* Public Routes */}
            <Route path="/" element={<><Navbar /><main className="app__main"><Landing /></main></>} />
            <Route path="/login" element={<><Navbar /><main className="app__main"><Login /></main></>} />
            <Route path="/register" element={<><Navbar /><main className="app__main"><Register /></main></>} />

            {/* Public Agent Chat — no navbar, full-screen chat.
                Uses /chat/:slug to avoid route conflict with /agents/:id/* */}
            <Route path="/chat/:slug" element={<PublicAgent />} />

            {/* Protected Routes — with Dashboard Layout */}
            <Route
              path="/dashboard"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <Dashboard />
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/orchestrator"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <Orchestrator />
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/orchestrator/:sessionId"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <Orchestrator />
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/agents/:id/*"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <AgentDetail />
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/providers"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <Providers />
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/analytics"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <Analytics />
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/profile"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <Profile />
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
          </Routes>
        </div>
      </AuthProvider>
    </Router>
  );
}

export default App;
