import { type ReactNode } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../lib/auth";
import { Button } from "./Button";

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
  {
    label: "Stock Items",
    to: "/inventory/items",
    permission: "inventory:items:read",
  },
  {
    label: "Warehouses",
    to: "/inventory/warehouses",
    permission: "inventory:warehouses:read",
  },
  {
    label: "Purchase Orders",
    to: "/inventory/purchase-orders",
    permission: "inventory:purchase_orders:read",
  },
];

const PROCUREMENT_ITEMS: NavItem[] = [
  { label: "Suppliers", to: "/procurement/suppliers", permission: "procurement:suppliers:read" },
  { label: "RFQs", to: "/procurement/rfqs", permission: "procurement:rfq:read" },
];

const ACCOUNTING_ITEMS: NavItem[] = [
  { label: "Accounting", to: "/accounting", permission: "accounting:accounts:read" },
];

const FUTURE_GROUPS: { label: string; items: string[] }[] = [];

export function AppShell({ children }: { children: ReactNode }) {
  const { hasPermission, user, logout } = useAuth();
  const navigate = useNavigate();

  const visibleCore = CORE_ITEMS.filter(
    (item) => !item.permission || hasPermission(item.permission),
  );
  const visibleHrm = HRM_ITEMS.filter(
    (item) => !item.permission || hasPermission(item.permission),
  );
  const visibleCustomers = CUSTOMER_ITEMS.filter(
    (item) => !item.permission || hasPermission(item.permission),
  );
  const visibleFieldService = FIELD_SERVICE_ITEMS.filter(
    (item) => !item.permission || hasPermission(item.permission),
  );
  const hasAnyNetwork =
    hasPermission("network:map:read") ||
    hasPermission("network:assets:read") ||
    hasPermission("network:fiber:read");
  const visibleNetwork = NETWORK_ITEMS.filter((item) => {
    if (item.permission) return hasPermission(item.permission);
    return hasAnyNetwork;
  });
  const visibleInventory = INVENTORY_ITEMS.filter(
    (item) => !item.permission || hasPermission(item.permission),
  );
  const visibleProcurement = PROCUREMENT_ITEMS.filter(
    (item) => !item.permission || hasPermission(item.permission),
  );
  const visibleAccounting = ACCOUNTING_ITEMS.filter(
    (item) => !item.permission || hasPermission(item.permission),
  );

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  return (
    <div className="flex min-h-screen">
      <aside className="hidden w-64 shrink-0 border-r border-slate-200 bg-white md:flex md:flex-col">
        <div className="px-4 py-5 font-semibold">ISP Operations ERP</div>
        <nav className="flex-1 space-y-4 overflow-y-auto px-2 pb-6 text-sm">
          <div>
            <div className="px-2 text-xs font-semibold uppercase tracking-wide text-slate-400">
              Overview
            </div>
            <ul className="mt-1 space-y-1">
              <li>
                <NavLink
                  to="/"
                  end
                  className={({ isActive }) =>
                    "block rounded px-2 py-1.5 text-slate-700 hover:bg-slate-100 " +
                    (isActive ? "bg-slate-100 font-medium text-brand" : "")
                  }
                >
                  Dashboard
                </NavLink>
              </li>
            </ul>
          </div>

          {visibleCore.length > 0 && (
            <div>
              <div className="px-2 text-xs font-semibold uppercase tracking-wide text-slate-400">
                Core ERP
              </div>
              <ul className="mt-1 space-y-1">
                {visibleCore.map((item) => (
                  <li key={item.to}>
                    <NavLink
                      to={item.to}
                      className={({ isActive }) =>
                        "block rounded px-2 py-1.5 text-slate-700 hover:bg-slate-100 " +
                        (isActive ? "bg-slate-100 font-medium text-brand" : "")
                      }
                    >
                      {item.label}
                    </NavLink>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {visibleHrm.length > 0 && (
            <div>
              <div className="px-2 text-xs font-semibold uppercase tracking-wide text-slate-400">
                HRM
              </div>
              <ul className="mt-1 space-y-1">
                {visibleHrm.map((item) => (
                  <li key={item.to}>
                    <NavLink
                      to={item.to}
                      className={({ isActive }) =>
                        "block rounded px-2 py-1.5 text-slate-700 hover:bg-slate-100 " +
                        (isActive ? "bg-slate-100 font-medium text-brand" : "")
                      }
                    >
                      {item.label}
                    </NavLink>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {visibleCustomers.length > 0 && (
            <div>
              <div className="px-2 text-xs font-semibold uppercase tracking-wide text-slate-400">
                Customers
              </div>
              <ul className="mt-1 space-y-1">
                {visibleCustomers.map((item) => (
                  <li key={item.to}>
                    <NavLink
                      to={item.to}
                      className={({ isActive }) =>
                        "block rounded px-2 py-1.5 text-slate-700 hover:bg-slate-100 " +
                        (isActive ? "bg-slate-100 font-medium text-brand" : "")
                      }
                    >
                      {item.label}
                    </NavLink>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {visibleFieldService.length > 0 && (
            <div>
              <div className="px-2 text-xs font-semibold uppercase tracking-wide text-slate-400">
                Field Service
              </div>
              <ul className="mt-1 space-y-1">
                {visibleFieldService.map((item) => (
                  <li key={item.to}>
                    <NavLink
                      to={item.to}
                      className={({ isActive }) =>
                        "block rounded px-2 py-1.5 text-slate-700 hover:bg-slate-100 " +
                        (isActive ? "bg-slate-100 font-medium text-brand" : "")
                      }
                    >
                      {item.label}
                    </NavLink>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {visibleNetwork.length > 0 && (
            <div>
              <div className="px-2 text-xs font-semibold uppercase tracking-wide text-slate-400">
                Network
              </div>
              <ul className="mt-1 space-y-1">
                {visibleNetwork.map((item) => (
                  <li key={item.to}>
                    <NavLink
                      to={item.to}
                      className={({ isActive }) =>
                        "block rounded px-2 py-1.5 text-slate-700 hover:bg-slate-100 " +
                        (isActive ? "bg-slate-100 font-medium text-brand" : "")
                      }
                    >
                      {item.label}
                    </NavLink>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {visibleInventory.length > 0 && (
            <div>
              <div className="px-2 text-xs font-semibold uppercase tracking-wide text-slate-400">
                Inventory
              </div>
              <ul className="mt-1 space-y-1">
                {visibleInventory.map((item) => (
                  <li key={item.to}>
                    <NavLink
                      to={item.to}
                      className={({ isActive }) =>
                        "block rounded px-2 py-1.5 text-slate-700 hover:bg-slate-100 " +
                        (isActive ? "bg-slate-100 font-medium text-brand" : "")
                      }
                    >
                      {item.label}
                    </NavLink>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {visibleProcurement.length > 0 && (
            <div>
              <div className="px-2 text-xs font-semibold uppercase tracking-wide text-slate-400">
                Procurement
              </div>
              <ul className="mt-1 space-y-1">
                {visibleProcurement.map((item) => (
                  <li key={item.to}>
                    <NavLink
                      to={item.to}
                      className={({ isActive }) =>
                        "block rounded px-2 py-1.5 text-slate-700 hover:bg-slate-100 " +
                        (isActive ? "bg-slate-100 font-medium text-brand" : "")
                      }
                    >
                      {item.label}
                    </NavLink>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {visibleAccounting.length > 0 && (
            <div>
              <div className="px-2 text-xs font-semibold uppercase tracking-wide text-slate-400">
                Accounting
              </div>
              <ul className="mt-1 space-y-1">
                {visibleAccounting.map((item) => (
                  <li key={item.label}>
                    <NavLink
                      to={item.to}
                      className={({ isActive }) =>
                        "block rounded px-2 py-1.5 text-slate-700 hover:bg-slate-100 " +
                        (isActive ? "bg-slate-100 font-medium text-brand" : "")
                      }
                    >
                      {item.label}
                    </NavLink>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {FUTURE_GROUPS.map((group) => (
            <div key={group.label}>
              <div className="px-2 text-xs font-semibold uppercase tracking-wide text-slate-400">
                {group.label}
              </div>
              <ul className="mt-1 space-y-1">
                {group.items.map((item) => (
                  <li
                    key={item}
                    className="cursor-not-allowed select-none rounded px-2 py-1.5 text-slate-300"
                    title="Available in a later phase"
                  >
                    {item}
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </nav>
      </aside>

      <main className="flex min-w-0 flex-1 flex-col overflow-auto">
        <div className="flex items-center justify-between border-b border-slate-200 bg-white px-4 py-2 md:hidden">
          <span className="font-semibold">ISP Operations ERP</span>
          <Button variant="secondary" size="sm" onClick={handleLogout}>
            Sign out
          </Button>
        </div>
        {children}
      </main>

      <div className="fixed right-4 top-3 hidden items-center gap-2 md:flex">
        <span className="text-sm text-slate-500">{user?.full_name}</span>
        <Button variant="secondary" size="sm" onClick={handleLogout}>
          Sign out
        </Button>
      </div>
    </div>
  );
}