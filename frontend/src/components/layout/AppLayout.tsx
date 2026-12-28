import ChartMotion from "./ChartMotion";
import { useEffect, useState } from "react";

import {
    NavLink,
    Outlet,
    useLocation,
} from "react-router-dom";

import {
    LayoutDashboard,
    Briefcase,
    Layers,
    GitMerge,
    Wallet,
    MapPin,
    Building2,
    GraduationCap,
    Search,
    Lightbulb,
    Download,
    ChevronLeft,
    ChevronRight,
    Menu,
    X,
} from "lucide-react";

import "../../styles/app-layout.css";

/* Primary navigation: six interactive cards */

const primaryNavigation = [
    {
        label: "Overview",
        shortLabel: "Overview",
        path: "/",
        icon: LayoutDashboard,
    },
    {
        label: "Roles",
        shortLabel: "Roles",
        path: "/roles",
        icon: Briefcase,
    },
    {
        label: "Skills",
        shortLabel: "Skills",
        path: "/skills",
        icon: Layers,
    },
    {
        label: "Salaries",
        shortLabel: "Salaries",
        path: "/salary",
        icon: Wallet,
    },
    {
        label: "Locations",
        shortLabel: "Locations",
        path: "/locations",
        icon: MapPin,
    },
    {
        label: "Companies",
        shortLabel: "Companies",
        path: "/companies",
        icon: Building2,
    },
];

/* Secondary navigation: compact rows */

const secondaryNavigation = [
    {
        label: "Skill Combinations",
        path: "/skill-combinations",
        icon: GitMerge,
    },
    {
        label: "Career Explorer",
        path: "/career",
        icon: GraduationCap,
    },
    {
        label: "Job Explorer",
        path: "/jobs",
        icon: Search,
    },
    {
        label: "Market Insights",
        path: "/insights",
        icon: Lightbulb,
    },
    {
        label: "Reports",
        path: "/reports",
        icon: Download,
    },
];

const navigation = [
    ...primaryNavigation,
    ...secondaryNavigation,
];

export default function AppLayout() {

    const [collapsed, setCollapsed] = useState(
        () =>
            window.matchMedia(
                "(max-width: 1100px)"
            ).matches
    );

    const [mobileOpen, setMobileOpen] =
        useState(false);

    const location = useLocation();
    const [navSearch, setNavSearch] = useState("");
    const matching = (item: {label: string; path: string}) => (collapsed && !mobileOpen) || (item.label + " " + item.path).toLowerCase().includes(navSearch.trim().toLowerCase());

    const currentPage =
        navigation.find(
            (item) => item.path === location.pathname
        )?.label ?? "Overview";

    useEffect(() => { window.scrollTo(0, 0); }, [location.pathname]);

    /* Responsive sidebar behaviour */

    useEffect(() => {
        const compactMedia = window.matchMedia(
            "(max-width: 1100px)"
        );

        const mobileMedia = window.matchMedia(
            "(max-width: 640px)"
        );

        const handleCompactChange = (
            event: MediaQueryListEvent
        ) => {
            setCollapsed(event.matches);
        };

        const handleMobileChange = (
            event: MediaQueryListEvent
        ) => {
            if (!event.matches) {
                setMobileOpen(false);
            }
        };

        compactMedia.addEventListener(
            "change",
            handleCompactChange
        );

        mobileMedia.addEventListener(
            "change",
            handleMobileChange
        );

        return () => {
            compactMedia.removeEventListener(
                "change",
                handleCompactChange
            );

            mobileMedia.removeEventListener(
                "change",
                handleMobileChange
            );
        };
    }, []);

    /* Close mobile sidebar using Escape */

    useEffect(() => {
        if (!mobileOpen) return;

        const handleEscape = (
            event: KeyboardEvent
        ) => {
            if (event.key === "Escape") {
                setMobileOpen(false);
            }
        };

        window.addEventListener(
            "keydown",
            handleEscape
        );

        return () => {
            window.removeEventListener(
                "keydown",
                handleEscape
            );
        };
    }, [mobileOpen]);

    return (
        <div
            className={`app-shell ${
                collapsed ? "sidebar-collapsed" : ""
            }`}
        >

            {/* Mobile backdrop */}

            {mobileOpen && (
                <button
                    type="button"
                    className="mobile-backdrop"
                    aria-label="Close navigation"
                    onClick={() =>
                        setMobileOpen(false)
                    }
                />
            )}

            {/* Sidebar */}

            <aside
                id="main-sidebar"
                className={`app-sidebar ${
                    mobileOpen ? "mobile-open" : ""
                }`}
            >

                {/* Application branding */}

                <div className="sidebar-brand">
                    <div className="brand-mark" aria-hidden="true">
                        W
                    </div>

                    <div className="brand-text">
                        <strong className="brand-wordmark" aria-label="WorkIndex">work<em>index.</em></strong>
                        <span>Market analytics</span>
                    </div>

                    <button
                        type="button"
                        className="mobile-close"
                        aria-label="Close navigation"
                        onClick={() =>
                            setMobileOpen(false)
                        }
                    >
                        <X size={20} />
                    </button>
                </div>

                {/* Navigation */}

                <div className="sidebar-navigation">

                    <div className="nav-search"><Search size={15} aria-hidden="true"/><input aria-label="Search navigation" placeholder="Find a page…" value={navSearch} onChange={event => setNavSearch(event.target.value)}/>{navSearch && <button type="button" aria-label="Clear navigation search" onClick={()=>setNavSearch("")}><X size={13}/></button>}</div>
                    <nav aria-label="Main navigation">
                        {!navigation.some(matching) && <p className="nav-empty">No matching pages.</p>}

                        {/* Six primary navigation cards */}

                        <div className="navigation-group">

                            <p className="navigation-caption">
                                Workspace
                            </p>

                            <div className="navigation-tiles">

                                {primaryNavigation.filter(matching).map(
                                    (item) => {

                                        const Icon = item.icon;

                                        return (
                                            <NavLink
                                                key={item.path}
                                                to={item.path}
                                                end
                                                title={item.label}
                                                aria-label={
                                                    item.label
                                                }
                                                onClick={() =>
                                                    setMobileOpen(
                                                        false
                                                    )
                                                }
                                                className={({
                                                    isActive,
                                                }) =>
                                                    `navigation-link ${
                                                        isActive
                                                            ? "active"
                                                            : ""
                                                    }`
                                                }
                                            >
                                                <Icon
                                                    size={22}
                                                    strokeWidth={1.7}
                                                    aria-hidden="true"
                                                />

                                                <span className="navigation-label">
                                                    {item.shortLabel}
                                                </span>
                                            </NavLink>
                                        );
                                    }
                                )}

                            </div>
                        </div>

                        {/* Five secondary navigation rows */}

                        <div className="secondary-navigation">

                            <p className="navigation-caption">
                                Analytics tools
                            </p>

                            <div className="navigation-tools">

                                {secondaryNavigation.filter(matching).map(
                                    (item) => {

                                        const Icon = item.icon;

                                        return (
                                            <NavLink
                                                key={item.path}
                                                to={item.path}
                                                end
                                                title={item.label}
                                                aria-label={
                                                    item.label
                                                }
                                                onClick={() =>
                                                    setMobileOpen(
                                                        false
                                                    )
                                                }
                                                className={({
                                                    isActive,
                                                }) =>
                                                    `navigation-link ${
                                                        isActive
                                                            ? "active"
                                                            : ""
                                                    }`
                                                }
                                            >
                                                <Icon
                                                    size={18}
                                                    strokeWidth={1.7}
                                                    aria-hidden="true"
                                                />

                                                <span className="navigation-label">
                                                    {item.label}
                                                </span>

                                                <ChevronRight
                                                    size={14}
                                                    className="navigation-arrow"
                                                    aria-hidden="true"
                                                />
                                            </NavLink>
                                        );
                                    }
                                )}

                            </div>
                        </div>

                    </nav>
                </div>

                {/* Dataset information */}

                <div className="sidebar-footer">

                    <div className="dataset-indicator">

                        <span className="dataset-dot" />

                        <div className="dataset-text">
                            <strong>
                                Indian Job Market
                            </strong>

                            <span>
                                10 June 2025 snapshot
                            </span>
                        </div>

                    </div>
                </div>

            </aside>

            {/* Main workspace */}

            <main className="app-workspace">

                <header className="workspace-header">

                    <div className="header-left">

                        {/* Desktop collapse button */}

                        <button
                            type="button"
                            className="header-icon desktop-toggle"
                            aria-label={
                                collapsed
                                    ? "Expand sidebar"
                                    : "Collapse sidebar"
                            }
                            aria-expanded={!collapsed}
                            aria-controls="main-sidebar"
                            onClick={() =>
                                setCollapsed(
                                    (previous) => !previous
                                )
                            }
                        >
                            {collapsed ? (
                                <ChevronRight size={19} />
                            ) : (
                                <ChevronLeft size={19} />
                            )}
                        </button>

                        {/* Mobile navigation button */}

                        <button
                            type="button"
                            className="header-icon mobile-toggle"
                            aria-label="Open navigation"
                            aria-expanded={mobileOpen}
                            aria-controls="main-sidebar"
                            onClick={() =>
                                setMobileOpen(true)
                            }
                        >
                            <Menu size={21} />
                        </button>

                        {/* Current page breadcrumb */}

                        <div className="breadcrumb">
                            <span>Workspace</span>

                            <span>/</span>

                            <strong>
                                {currentPage}
                            </strong>
                        </div>

                    </div>

                    <div className="header-right">

                        <span className="snapshot-label">
                            Historical dataset
                        </span>

                        <span className="snapshot-date">
                            10 Jun 2025
                        </span>

                    </div>

                </header>

                {/* Current page content */}

                <section className="workspace-content">
                    <ChartMotion />
                    <Outlet />
                </section>

            </main>

        </div>
    );
}