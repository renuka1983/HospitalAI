import { Routes, Route, Navigate, useLocation } from "react-router-dom";
import { AuthProvider, useAuth } from "./components/AuthContext";
import { TimeFilterProvider } from "./components/TimeFilterContext";
import Sidebar from "./components/Sidebar";
import Login from "./pages/Login";
import Dashboard from "./pages/Dashboard";
import Patient360 from "./pages/Patient360";
import DiagnosisPrediction from "./pages/DiagnosisPrediction";
import PatientClustering from "./pages/PatientClustering";
import ClinicalRecommendations from "./pages/ClinicalRecommendations";
import PatientMonitoring from "./pages/PatientMonitoring";
import Operations from "./pages/Operations";
import QualityCompliance from "./pages/QualityCompliance";
import RevenueCycle from "./pages/RevenueCycle";
import InfectionControl from "./pages/InfectionControl";
import AdvancedAnalytics from "./pages/AdvancedAnalytics";
import PatientEngagement from "./pages/PatientEngagement";
import Telehealth from "./pages/Telehealth";
import Workforce from "./pages/Workforce";
import PopulationHealth from "./pages/PopulationHealth";
import DataIntegration from "./pages/DataIntegration";
import PatientCreation from "./pages/PatientCreation";
import LabImagingResults from "./pages/LabImagingResults";
import AdminUsers from "./pages/AdminUsers";
import AdminDoctors from "./pages/AdminDoctors";
import AdminConnections from "./pages/AdminConnections";
import AdminMapping from "./pages/AdminMapping";
import AdminAudit from "./pages/AdminAudit";
import MLModelOps from "./pages/MLModelOps";

function ProtectedRoute({ children }) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="w-8 h-8 border-2 border-blue-600 border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }
  if (!user) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }
  return children;
}

function AppRoutes() {
  return (
    <>
      <Sidebar />
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/patient-360" element={<Patient360 />} />
        <Route path="/diagnosis" element={<DiagnosisPrediction />} />
        <Route path="/clustering" element={<PatientClustering />} />
        <Route path="/recommendations" element={<ClinicalRecommendations />} />
        <Route path="/monitoring" element={<PatientMonitoring />} />
        <Route path="/operations" element={<Operations />} />
        <Route path="/quality" element={<QualityCompliance />} />
        <Route path="/financial" element={<RevenueCycle />} />
        <Route path="/infection" element={<InfectionControl />} />
        <Route path="/analytics" element={<AdvancedAnalytics />} />
        <Route path="/engagement" element={<PatientEngagement />} />
        <Route path="/telehealth" element={<Telehealth />} />
        <Route path="/workforce" element={<Workforce />} />
        <Route path="/population" element={<PopulationHealth />} />
        <Route path="/integration" element={<DataIntegration />} />
        <Route path="/patient-creation" element={<PatientCreation />} />
        <Route path="/lab-imaging" element={<LabImagingResults />} />
        <Route path="/admin/users" element={<AdminUsers />} />
        <Route path="/admin/doctors" element={<AdminDoctors />} />
        <Route path="/admin/connections" element={<AdminConnections />} />
        <Route path="/admin/mapping" element={<AdminMapping />} />
        <Route path="/admin/ml-ops" element={<MLModelOps />} />
        <Route path="/admin/audit" element={<AdminAudit />} />
      </Routes>
    </>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <TimeFilterProvider>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route
            path="*"
            element={
              <ProtectedRoute>
                <AppRoutes />
              </ProtectedRoute>
            }
          />
        </Routes>
      </TimeFilterProvider>
    </AuthProvider>
  );
}
