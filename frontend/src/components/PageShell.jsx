import Header from "./Header";
import AIInsightsPanel from "./AIInsightsPanel";
import ModuleTimeFilterBar from "./ModuleTimeFilterBar";
import { useTimeFilter } from "./TimeFilterContext";

const MODULE_TITLE_TO_KEY = {
  "Diagnosis Prediction": "diagnosis_prediction",
  "Patient Clustering": "patient_clustering",
  "Clinical Recommendations": "clinical_recommendations",
  "Patient Monitoring": "patient_monitoring",
  "Operational Efficiency": "operational_efficiency",
  "Quality & Compliance": "quality_compliance",
  "Revenue Cycle": "revenue_cycle",
  "Infection Control": "infection_control",
  "Advanced Analytics": "advanced_analytics",
  "Patient Engagement": "patient_engagement",
  "Telehealth & Remote Monitoring": "telehealth_remote_monitoring",
  "Workforce Management": "workforce_management",
  "Population Health": "population_health",
  "Data Integration": "data_integration",
  "Patient Creation": "patient_creation",
  "Lab & Imaging Results": "lab_imaging_results",
  "Patient 360 Quick View": "patient_360",
};

const TIME_FILTER_RELEVANT_TITLES = new Set([
  "Dashboard",
  "Diagnosis Prediction",
  "Patient Clustering",
  "Clinical Recommendations",
  "Patient Monitoring",
  "Operational Efficiency",
  "Operations",
  "Quality & Compliance",
  "Revenue Cycle",
  "Infection Control",
  "Advanced Analytics",
  "Patient Engagement",
  "Telehealth & Remote Monitoring",
  "Workforce Management",
  "Workforce",
  "Population Health",
  "Data Integration",
  "Patient 360 Quick View",
  "ML Model Operations",
  "Patient Creation",
  "Lab & Imaging Results",
]);

export default function PageShell({ title, children, aiContext = {} }) {
  const moduleKey = MODULE_TITLE_TO_KEY[title];
  const timeFilter = useTimeFilter();
  const showTimeFilter = TIME_FILTER_RELEVANT_TITLES.has(title);
  const mergedAIContext = {
    ...aiContext,
    time_filter: {
      label: timeFilter.label,
      days: timeFilter.days,
      from: timeFilter.from,
      to: timeFilter.to,
      period: timeFilter.period,
    },
  };
  return (
    <div className="ml-64 min-h-screen bg-gray-50">
      <Header title={title} />
      <main className="p-6 space-y-6">
        {showTimeFilter && <ModuleTimeFilterBar />}
        {moduleKey && <AIInsightsPanel moduleName={moduleKey} moduleTitle={title} context={mergedAIContext} />}
        {children}
      </main>
    </div>
  );
}
