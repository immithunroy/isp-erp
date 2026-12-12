import { useEffect, useState, type ReactNode } from "react";
import { NavLink, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../lib/auth";
import { BrandMark } from "./ui";
import { cn } from "../lib/utils";

interface NavItem {
  label: string;
  to: string;
  permission?: string;
}

const CORE_ITEMS: NavItem[] = [
  { label: "Users", to: "/users", permission: "core:users:read" },
  { label: "Roles", to: "/roles", permission: "core:roles:read" },
  { label: "Organizations", to: "/organizations", permission: "core:organizations:read" },
  { label: "Audit Logs", to: "/audit-logs", permission: "core:audit-logs:read" },
  { label: "Settings", to: "/settings", permission: "core:settings:read" },
];

const HRM_ITEMS: NavItem[] = [
  { label: "Employees", to: "/employees", permission: "hrm:employees:read" },
  { label: "Designations", to: "/designations", permission: "hrm:designations:read" },
  { label: "Shifts", to: "/shifts", permission: "hrm:shifts:read" },
  { label: "Holidays", to: "/holidays", permission: "hrm:holidays:read" },
  { label: "Leave", to: "/leave", permission: "hrm:leave:read" },
  { label: "Attendance", to: "/attendance", permission: "hrm:attendance:read" },
];

const CUSTOMER_ITEMS: NavItem[] = [
  { label: "Customers", to: "/customers", permission: "customers:read" },
];

const FIELD_SERVICE_ITEMS: NavItem[] = [
  { label: "Work Orders", to: "/field-service", permission: "field_service:read" },
];

const NETWORK_ITEMS: NavItem[] = [
  { label: "Map", to: "/network/map", permission: "network:map:read" },
  { label: "Assets", to: "/network/assets", permission: "network:assets:read" },
  { label: "Fiber", to: "/network/fiber", permission: "network:fiber:read" },
  { label: "Trace", to: "/network/trace" },
];

const INVENTORY_ITEMS: NavItem[] = [
  { label: "Stock", to: "/inventory/stock", permission: "inventory:stock:read" },
  { label: "Stock Items", to: "/inventory/items", permission: "inventory:items:read" },
  { label: "Warehouses", to: "/inventory/warehouses", permission: "inventory:warehouses:read" },
  { label: "Purchase Orders", to: "/inventory/purchase-orders", permission: "inventory:purchase_orders:read" },
];

const PROCUREMENT_ITEMS: NavItem[] = [
  { label: "Suppliers", to: "/procurement/suppliers", permission: "procurement:suppliers:read" },
  { label: "RFQs", to: "/procurement/rfqs", permission: "procurement:rfq:read" },
];

const ACCOUNTING_ITEMS: NavItem[] = [
  { label: "Accounting", to: "/accounting", permission: "accounting:accounts:read" },
];

const ALL_ITEMS: NavItem[] = [
  { label: "Dashboard", to: "/" },
  ...CORE_ITEMS,
  ...HRM_ITEMS,
  ...CUSTOMER_ITEMS,
  ...FIELD_SERVICE_ITEMS,
  ...NETWORK_ITEMS,
  ...INVENTORY_ITEMS,
  ...PROCUREMENT_ITEMS,
  ...ACCOUNTING_ITEMS,
];

export function AppShell({ children }: { children: ReactNode }) {
  const { hasPermission, user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [collapsed, setCollapsed] = useState(
    () => localStorage.getItem("qb.sidebar") === "collapsed",
  );
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => setMobileOpen(false), [location.pathname]);
  useEffect(() => {
    localStorage.setItem("qb.sidebar", collapsed ? "collapsed" : "open");
  }, [collapsed]);

  const filterVisible = (items: NavItem[]) =>
    items.filter((item) => !item.permission || hasPermission(item.permission));

  const hasAnyNetwork =
    hasPermission("network:map:read") ||
    hasPermission("network:assets:read") ||
    hasPermission("network:fiber:read");
  const visibleNetwork = NETWORK_ITEMS.filter((item) => {
    if (item.permission) return hasPermission(item.permission);
    return hasAnyNetwork;
  });

  const groups: { title: string; items: NavItem[] }[] = [
    { title: "Overview", items: [{ label: "Dashboard", to: "/" }] },
    { title: "Core ERP", items: filterVisible(CORE_ITEMS) },
    { title: "HRM", items: filterVisible(HRM_ITEMS) },
    { title: "Customers", items: filterVisible(CUSTOMER_ITEMS) },
    { title: "Field Service", items: filterVisible(FIELD_SERVICE_ITEMS) },
    { title: "Network", items: visibleNetwork },
    { title: "Inventory", items: filterVisible(INVENTORY_ITEMS) },
    { title: "Procurement", items: filterVisible(PROCUREMENT_ITEMS) },
    { title: "Accounting", items: filterVisible(ACCOUNTING_ITEMS) },
  ].filter((g) => g.items.length > 0);

  const current = [...ALL_ITEMS]
    .sort((a, b) => b.to.length - a.to.length)
    .find((i) =>
      i.to === "/"
        ? location.pathname === "/"
        : location.pathname === i.to || location.pathname.startsWith(i.to + "/"),
    );

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  const wide = !collapsed;

  const renderItem = (item: NavItem) => (
    <NavLink
      key={item.to + item.label}
      to={item.to}
      end={item.to === "/"}
      title={!wide ? item.label : undefined}
      className={({ isActive }) =>
        cn(
          "group flex items-center gap-2.5 rounded-lg px-3 py-1.5 text-[13.5px] font-semibold leading-[18px] transition-all",
          isActive
            ? "bg-white/95 text-primary-800 shadow-[0_8px_20px_-8px_rgba(0,0,0,0.5),inset_0_1px_0_#fff]"
            : "text-white/80 hover:bg-white/10 hover:text-white",
          !wide && "lg:justify-center",
        )
      }
    >
      {({ isActive }) => (
        <>
          <span className={cn("truncate", !wide && "lg:hidden")}>{item.label}</span>
          {isActive && (
            <span
              className={cn(
                "ml-auto h-2 w-2 rounded-full bg-success-500 shadow-[0_0_0_3px_rgba(31,157,85,0.2)]",
                !wide && "lg:hidden",
              )}
            />
          )}
        </>
      )}
    </NavLink>
  );

  return (
    <div className="flex min-h-screen min-h-[100dvh]">
      {mobileOpen && (
        <div
          className="z-sidebar-backdrop fixed inset-0 bg-black/50 backdrop-blur-sm lg:hidden"
          onClick={() => setMobileOpen(false)}
        />
      )}

      {/* The rail stretches to the full page height (red all the way down); the sidebar inside is sticky. */}
      <div
        className={cn(
          "sidebar-rail z-sidebar relative shrink-0 transition-all duration-200 lg:self-stretch",
          wide ? "lg:w-64" : "lg:w-[76px]",
        )}
      >
        <aside
          className={cn(
            "glass-dark z-sidebar fixed inset-y-0 left-0 flex h-[100dvh] w-72 flex-col border-r text-white shadow-[8px_0_30px_-12px_rgba(54,7,10,0.6)] transition-all duration-200 lg:sticky lg:top-0 lg:h-screen lg:w-full",
            mobileOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0",
          )}
        >
          <div className="flex h-14 items-center justify-between px-4">
            <div className={cn(!wide && "lg:hidden")}>
              <BrandMark size={26} light />
            </div>
            <div className={cn("hidden", !wide && "lg:block")}>
              <BrandMark size={26} light withText={false} />
            </div>
            <button
              className="rounded-lg p-1.5 text-white/70 hover:bg-white/10 hover:text-white lg:hidden"
              onClick={() => setMobileOpen(false)}
              aria-label="Close menu"
            >
              <span className="text-lg leading-none">×</span>
            </button>
          </div>
          <div
            className="mx-4 h-[3px] rounded-full"
            style={{ background: "linear-gradient(90deg,#1f9d55 0 22%,#d0202f 22% 100%)" }}
          />

          <nav className="flex-1 space-y-[15px] overflow-y-auto px-2.5 py-[15px] [@media(max-height:760px)]:space-y-2 [@media(max-height:760px)]:py-2">
            {groups.map((g) => (
              <div key={g.title}>
                <div
                  className={cn(
                    "mb-1 px-3 text-[10px] font-bold leading-4 uppercase tracking-[0.2em] text-white/45 [@media(max-height:760px)]:mb-0.5",
                    !wide && "lg:hidden",
                  )}
                >
                  {g.title}
                </div>
                <div className="space-y-[3px] [@media(max-height:760px)]:space-y-0.5">
                  {g.items.map(renderItem)}
                </div>
              </div>
            ))}
          </nav>

          <div className={cn("flex gap-1 border-t border-white/10 px-2.5 py-2", !wide && "lg:flex-col")}>
            <button
              onClick={() => setCollapsed(!collapsed)}
              className="hidden flex-1 items-center gap-2 rounded-lg px-2.5 py-1.5 text-[13px] text-white/70 hover:bg-white/10 hover:text-white lg:flex"
              title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            >
              {collapsed ? (
                <span className="mx-auto">»</span>
              ) : (
                <>
                  <span>«</span> Collapse
                </>
              )}
            </button>
            <button
              onClick={handleLogout}
              className={cn(
                "flex flex-1 items-center gap-2 rounded-lg px-2.5 py-1.5 text-[13px] text-white/80 hover:bg-white/10 hover:text-white",
                !wide && "lg:justify-center",
              )}
              title="Sign out"
            >
              <span aria-hidden>↩</span>{" "}
              <span className={cn(!wide && "lg:hidden")}>Sign out</span>
            </button>
          </div>
        </aside>
      </div>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="app-topbar glass z-sticky sticky top-0 flex h-16 items-center justify-between gap-3 border-x-0 border-t-0 px-3 shadow-[0_6px_20px_-12px_rgba(122,18,24,0.35)] sm:px-6">
          <div className="flex min-w-0 items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="btn btn-secondary btn-icon lg:hidden"
              aria-label="Open menu"
            >
              <span className="text-lg leading-none">≡</span>
            </button>
            <div className="lg:hidden">
              <BrandMark size={24} withText={false} />
            </div>
            <div className="min-w-0">
              <div className="truncate font-brand text-base text-gray-900 sm:text-lg">
                {current?.label || "ISP Operations ERP"}
              </div>
              <div className="hidden text-[11px] font-semibold uppercase tracking-[0.16em] text-success-700 sm:block">
                ISP Operations ERP
              </div>
            </div>
          </div>
          <div className="flex items-center gap-2 rounded-2xl bg-white/60 py-1 pl-1 pr-3 shadow-emboss-sm sm:gap-3">
            <div
              className="flex h-8 w-8 items-center justify-center rounded-xl text-sm font-bold text-white"
              style={{ background: "linear-gradient(135deg,#7a1218,#d0202f)" }}
            >
              {(user?.full_name || user?.email || "U").charAt(0).toUpperCase()}
            </div>
            <div className="hidden max-w-[160px] md:block">
              <p className="truncate text-sm font-semibold leading-tight text-gray-900">
                {user?.full_name || "User"}
              </p>
              <p className="truncate text-[11px] leading-tight text-gray-600">{user?.email}</p>
            </div>
          </div>
        </header>

        <main className="flex-1">{children}</main>
      </div>
    </div>
  );
}
