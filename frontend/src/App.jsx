import React from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./contexts/AuthContext";
import { LoadingPage } from "./components/ui/Components";
import AppLayout from "./layouts/AppLayout";
import LandingPage from "./pages/LandingPage";
import { ForgotPasswordPage, LoginPage, RegisterPage } from "./pages/AuthPages";
import OnboardingPage from "./pages/OnboardingPage";
import { ForbiddenPage, NotFoundPage, ServerErrorPage } from "./pages/ErrorPages";
import StudentDashboard from "./pages/student/StudentDashboard";
import SubjectsPage from "./pages/student/SubjectsPage";
import AnalysisPage from "./pages/student/AnalysisPage";
import SimulatorPage from "./pages/student/SimulatorPage";
import PlansPage from "./pages/student/PlansPage";
import SchedulePage from "./pages/student/SchedulePage";
import QuizzesPage from "./pages/student/QuizzesPage";
import ProfilePage from "./pages/student/ProfilePage";
import LecturerPage from "./pages/staff/LecturerPage";
import EarlyWarningPage from "./pages/staff/EarlyWarningPage";
import QuestionBankPage from "./pages/staff/QuestionBankPage";
import AdvisorPage from "./pages/staff/AdvisorPage";
import AdminOverviewPage from "./pages/admin/AdminOverviewPage";
import AdminUsersPage from "./pages/admin/AdminUsersPage";
import AdminModelsPage from "./pages/admin/AdminModelsPage";
import AdminAuditPage from "./pages/admin/AdminAuditPage";

function Protected({ roles, children }) {
  const { user, loading } = useAuth();
  if (loading) return <LoadingPage />;
  if (!user) return <Navigate to="/login" replace />;
  if (roles && !roles.includes(user.role)) return <ForbiddenPage />;
  return children;
}

export default function App() {
  return (
    <Routes>
      {/* Public */}
      <Route path="/" element={<LandingPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/forgot-password" element={<ForgotPasswordPage />} />
      <Route path="/403" element={<ForbiddenPage />} />
      <Route path="/500" element={<ServerErrorPage />} />

      {/* Onboarding */}
      <Route
        path="/onboarding"
        element={
          <Protected roles={["STUDENT"]}>
            <OnboardingPage />
          </Protected>
        }
      />

      {/* Authenticated App Shell */}
      <Route
        element={
          <Protected>
            <AppLayout />
          </Protected>
        }
      >
        <Route path="/student/dashboard" element={<Protected roles={["STUDENT", "ADMIN"]}><StudentDashboard /></Protected>} />
        <Route path="/student/subjects" element={<SubjectsPage />} />
        <Route path="/student/analysis" element={<Protected roles={["STUDENT", "ADMIN"]}><AnalysisPage /></Protected>} />
        <Route path="/student/simulator" element={<Protected roles={["STUDENT", "ADMIN"]}><SimulatorPage /></Protected>} />
        <Route path="/student/plans" element={<Protected roles={["STUDENT", "ADMIN"]}><PlansPage /></Protected>} />
        <Route path="/student/schedule" element={<Protected roles={["STUDENT", "ADMIN"]}><SchedulePage /></Protected>} />
        <Route path="/student/quizzes" element={<Protected roles={["STUDENT", "ADMIN"]}><QuizzesPage /></Protected>} />
        <Route path="/profile" element={<ProfilePage />} />

        <Route path="/lecturer" element={<Protected roles={["LECTURER", "ADMIN"]}><LecturerPage /></Protected>} />
        <Route path="/lecturer/early-warning" element={<Protected roles={["LECTURER", "ADMIN"]}><EarlyWarningPage /></Protected>} />
        <Route path="/lecturer/questions" element={<Protected roles={["LECTURER", "ADVISOR", "ADMIN"]}><QuestionBankPage /></Protected>} />

        <Route path="/advisor" element={<Protected roles={["ADVISOR", "ADMIN"]}><AdvisorPage /></Protected>} />

        <Route path="/admin" element={<Protected roles={["ADMIN"]}><AdminOverviewPage /></Protected>} />
        <Route path="/admin/users" element={<Protected roles={["ADMIN"]}><AdminUsersPage /></Protected>} />
        <Route path="/admin/models" element={<Protected roles={["ADMIN"]}><AdminModelsPage /></Protected>} />
        <Route path="/admin/audit" element={<Protected roles={["ADMIN"]}><AdminAuditPage /></Protected>} />
      </Route>

      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}
