import { lazy, Suspense } from "react";
import type { ReactNode } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

import { JobFilterProvider } from "./context/JobFilterContext";
import AppLayout from "./components/layout/AppLayout";
import DashboardPage from "./features/dashboard/DashboardPage";

const RoleIntelligencePage = lazy(() => import("./pages/RoleIntelligencePage"));
const SkillIntelligencePage = lazy(() => import("./pages/SkillIntelligencePage"));
const SkillCombinationsPage = lazy(() => import("./pages/SkillCombinationsPage"));
const SalaryIntelligencePage = lazy(() => import("./pages/SalaryIntelligencePage"));
const LocationIntelligencePage = lazy(() => import("./pages/LocationIntelligencePage"));

const CompanyIntelligencePage = lazy(() => import("./pages/CompanyIntelligencePage"));
const CareerIntelligencePage = lazy(() => import("./pages/CareerIntelligencePage"));
const JobExplorerPage = lazy(() => import("./pages/JobExplorerPage"));
const BusinessInsightsPage = lazy(() => import("./pages/BusinessInsightsPage"));
const ReportsPage = lazy(() => import("./pages/ReportsPage"));

const queryClient = new QueryClient({
    defaultOptions: {
        queries: {
            staleTime: 60_000,
            retry: 1,
            refetchOnWindowFocus: false,
        },
    },
});

function PageLoader({children}: {children: ReactNode}) {
    return <Suspense fallback={<div className="premium-card page-message" role="status">Loading module…</div>}>{children}</Suspense>;
}

export default function App() {
    return (
        <QueryClientProvider client={queryClient}>
            <JobFilterProvider>
                <BrowserRouter>
                    <Routes>
                        <Route element={<AppLayout />}>
                            <Route index element={<DashboardPage />} />
                            <Route path="roles" element={<PageLoader><RoleIntelligencePage/></PageLoader>}/>
                            <Route path="skills" element={<PageLoader><SkillIntelligencePage/></PageLoader>}/>
                            <Route path="skill-combinations" element={<PageLoader><SkillCombinationsPage/></PageLoader>}/>
                            <Route path="salary" element={<PageLoader><SalaryIntelligencePage/></PageLoader>}/>
                            <Route path="locations" element={<PageLoader><LocationIntelligencePage/></PageLoader>}/>
                            <Route path="companies" element={<PageLoader><CompanyIntelligencePage/></PageLoader>}/>
                            <Route path="career" element={<PageLoader><CareerIntelligencePage/></PageLoader>}/>
                            <Route path="jobs" element={<PageLoader><JobExplorerPage/></PageLoader>}/>
                            <Route path="insights" element={<PageLoader><BusinessInsightsPage/></PageLoader>}/>
                            <Route path="reports" element={<PageLoader><ReportsPage/></PageLoader>}/>
                            <Route path="*" element={<Navigate to="/" replace />} />
                        </Route>
                    </Routes>
                </BrowserRouter>
            </JobFilterProvider>
        </QueryClientProvider>
    );
}
