# ISP Operations ERP

A production-grade **ISP Operations ERP** focused on the internal operations of
an Internet Service Provider — HRM, mobile workforce, customer operations,
accounting, operational billing (**not** AAA/PPPoE), inventory, procurement,
field service, and especially a **GIS-based physical fiber network management
system** capable of handling thousands of customers and tens of thousands of
network assets.

> This repository is **NOT** an ISP AAA / billing / PPPoE / hotspot / RADIUS /
> bandwidth-enforcement platform. Those concerns are explicitly out of scope.

See [`isp-erp-prompt.txt`](./isp-erp-prompt.txt) for the full specification and
[`docs/architecture.md`](./docs/architecture.md) /
[`docs/database-design.md`](./docs/database-design.md) for the design.

## Current status: **Phase 10 — Accounting**

### Phase 1 — Foundation (complete)
- Repository scaffold (mono-repo): `backend/`, `frontend/`.
- Docker Compose: PostgreSQL 18 + PostGIS, Redis, FastAPI backend, nginx frontend.
- FastAPI backend skeleton with config, DB session, health checks, structured
  errors, pagination utilities.
- Auth foundation: users / roles / permissions / RBAC dependencies, password
  hashing (argon2 via passlib), short-lived access JWT + rotating refresh
  tokens (stored hashed), login / refresh / logout / me endpoints.
- SQLAlchemy 2.x declarative models for Core/Auth schema + Alembic migrations
  (PostGIS extension enabled in initial migration).
- React + TypeScript (strict) + Vite + Tailwind + shadcn-style components.
- Frontend auth: TanStack Query client, login page, token storage, protected
  route skeleton, health status indicator.
- Initial tests: backend pytest (health + auth), frontend vitest.
- CI skeleton via GitHub Actions.

### Phase 2 — Core ERP (complete)
- **Organizations** — full CRUD, search, pagination, audit-tracked.
- **Branches** — full CRUD, scoped to organization, audit-tracked.
- **Departments** — full CRUD, parent-child hierarchy, branch assignment,
  audit-tracked.
- **Roles** — full CRUD with permission assignment (`permission_ids` on
  create/update), system-role protection (cannot delete system roles or change
  their code), audit-tracked.
- **Permissions** — full CRUD, filterable by module, audit-tracked.
- **Users** — full CRUD with role + permission assignment, superuser protection
  (cannot delete superusers), password change (`/users/me/change-password`),
  duplicate-email validation, audit-tracked.
- **Audit Logs** — read-only listing with powerful filtering (user, action,
  entity_type, entity_id), pagination, newest-first ordering.
- **System Settings** — full CRUD (JSON values, categories), audit-tracked.
- **RBAC**: Every endpoint enforces permission codes
  (`core:organizations:read/write`, `core:branches:*`, `core:departments:*`,
  `core:roles:*`, `core:users:*`, `core:audit:read`, `core:settings:*`).
  Superuser bypasses all permission checks.
- **Frontend**: Full pages for Users, Roles (with permission checkboxes),
  Organizations (with Branches + Departments tabs), Audit Logs (with filters),
  Settings. All using TanStack Query + React Hook Form + Zod validation.
  Navigation sidebar with permission-gated links. Shared components: Modal,
  Table, Pagination, Spinner.

### Phase 3 — HRM (complete)
- **Employees** — full CRUD with employee_code (unique), department, designation,
  supervisor (self-ref), branch, linked user, employment status, emergency
  contact, joining date, notes. Audit-tracked.
- **Designations** — full CRUD with department link, grade, org-scoped unique code.
- **Shifts** — full CRUD with start/end time, grace minutes, org-scoped.
- **Employee Shift Assignment** — assign shifts to employees with effective date range.
- **Holidays** — full CRUD with date, scope (org/branch), recurring flag, year filter.
- **Leave Types** — full CRUD with default days, paid/unpaid, org-scoped.
- **Leave Balances** — create/update balances per employee per leave type per year.
- **Leave Requests** — create with date range, approve/reject workflow
  (auto-updates leave balance used_days on approval), cannot re-approve,
  from_date ≤ to_date validation.
- **Attendance** — create with GPS (lat/lon/accuracy), face verification fields,
  device tracking, valid attendance types (check_in/check_out/break_resume/
  break_end/field). Attendance correction with audit trail (previous/new values,
  reason, approver).
- **RBAC**: 16 new permission codes (`hrm:employees:*`, `hrm:designations:*`,
  `hrm:shifts:*`, `hrm:holidays:*`, `hrm:leave:*`, `hrm:attendance:*`).
- **Frontend**: Full pages for Employees, Designations, Shifts, Holidays,
  Leave (tabbed: Leave Types + Leave Requests + Leave Balances), Attendance.
  All using TanStack Query + React Hook Form. HRM section in navigation sidebar.

### Phase 4 — Mobile (complete)
- **React Native + Expo app** (`mobile/` directory) with TypeScript (strict)
- **18 screens**: Login, Dashboard, Attendance, GPS, Jobs, Customer List/Detail/Location,
  Network Asset, TJ Box, Enclosure, Splitter, Fiber Survey, Photo Capture, Equipment
  Scan, Job Completion, Notifications, Profile (13 as placeholders for later phases)
- **Employee login** with JWT stored in `expo-secure-store`
- **GPS capture** via `expo-location` with accuracy display + configurable threshold
  warning (from `/mobile/settings`)
- **Facial attendance architecture**: Camera-based face capture with placeholder
  verification (returns `face_verified: true, face_score: 0.0`; actual face recognition
  to be integrated later). Full 4-step attendance flow: type → GPS → face → submit
- **Offline-first architecture**: SQLite local queue (`expo-sqlite`) with idempotency
  keys (UUID), automatic sync when online (`expo-network`), retry with backoff,
  sync status indicator, batch sync via `POST /mobile/sync`
- **Backend mobile endpoints**: `/mobile/profile`, `/mobile/settings`,
  `/mobile/attendance`, `/mobile/gps`, `/mobile/sync` (batch with idempotency)
- **Backend models**: `GpsRecord`, `SyncQueue` + migration `0003_mobile`
- **4 new permission codes** (`mobile:*`), **12 new backend tests** (47 total)
- GPS accuracy validation with configurable threshold (accept with warning if exceeded)
- Sync idempotency: duplicate requests with same key return same record_id (no duplicates)

### Phase 5 — Customers + Field Service (complete)
- **Customers** — full CRUD (customer_code unique, name, phone, email, address,
  installation_date, status, assigned_technician_id, branch_id, notes). Audit-tracked.
  NO PPPoE/RADIUS/bandwidth fields (operational records only, per spec).
- **Customer Location History** — append-only location records (latitude, longitude,
  accuracy, address, source, collected_by, collection_method). When a new location
  is added, previous locations are set `is_current=False` and the new one is
  `is_current=True` — history is never overwritten.
- **Customer Visits** — record field visits (employee, purpose, visited_at, GPS,
  photos, notes).
- **Work Orders** — full CRUD with state machine:
  `open → assigned → accepted → in_progress → completed → approved`
  (or `→ cancelled` at any stage). Invalid transitions rejected with 400.
  Auto-creates `WorkOrderEvent` on each transition. Completion report field.
  Approval gated by separate `field_service:approve` permission.
- **Work Order Events** — auto-generated audit trail per work order (event_type,
  actor, GPS, notes, timestamp).
- **RBAC**: 5 new permission codes (`customers:read/write`,
  `field_service:read/write/approve`).
- **Frontend**: Full pages for Customers (list + detail with location history +
  visits tabs), Field Service (work orders with create/edit/transition/delete,
  colored status badges, events view). Navigation sidebar updated.
- **Mobile**: Customer List, Customer Detail, Customer Location Capture, Jobs,
  Job Completion, Photo Capture screens updated from placeholders to functional
  with live API calls. Customer list → detail navigation, GPS location capture
  with offline queue, work order status transitions with state-machine validation.
- 9 new backend tests (56 total).

### Phase 6 — Network GIS (complete)
- **Network Assets** — unified table with `asset_type` discriminator
  (olt, pop, odf, tj_box, enclosure, splitter, dist_box, pole, manhole, cabinet, dc_site).
  Full CRUD with unique `asset_code`, lat/lon, accuracy, installed_at, owner, department,
  parent_asset (hierarchy), capacity, photos, documents, notes. Audit-tracked.
- **PostGIS geometry** — `geography(Point,4326)` column on `network_assets`,
  `geography(LineString,4326)` on `fiber_cables`, with GiST spatial indexes.
  On SQLite (tests), falls back to lat/lon bounding-box filtering.
- **Map API** — `GET /network/map?bbox=...` returns lightweight `MapItem` list
  within bounding box (viewport-based, never loads all assets). `GET /network/map/nearby`
  for radius search. PostgreSQL uses `ST_MakeEnvelope` + `ST_DWithin`; SQLite
  uses haversine fallback.
- **Fiber Cables** — full CRUD with configurable `core_count` (2/4/6/12/24/48/72/96/144
  or custom). **Auto-generates N FiberCore rows** on cable creation (core_number
  1..N, status="available"). Route geometry as GeoJSON + PostGIS LineString.
- **Fiber Cores** — individual core management with status (available/reserved/
  in_use/faulty/dark/spliced/retired), source/destination asset links, customer link.
- **Splices** — physical fiber splicing (enclosure, source_core → destination_core,
  splice_loss, technician, timestamp). Foundation for network trace (Phase 7).
- **Splitter Ports** — individual port representation (input/output, port_index,
  connected_core, status). Configurable ratios (1:2, 1:4, 1:8, 1:16, 1:32, 1:64).
- **Customer Network Links** — explicit customer-to-network connections (link_kind:
  splitter_port or core, target_asset, target_core, target_port_index).
  **Physical proximity ≠ network connection** — all links are explicit DB rows.
- **RBAC**: 7 new permission codes (`network:assets:*`, `network:fiber:*`,
  `network:splices:*`, `network:map:read`).
- **Frontend**: Full-screen **Leaflet map** with OpenStreetMap tiles, viewport
  bbox queries (only loads visible assets), layer control per asset type, colored
  markers, fiber cable polylines, search, "Add Asset" at map center. Asset
  management page (CRUD with filters). Fiber management page (tabbed: Cables /
  Cores / Splices).
- **Mobile**: Network Asset, TJ Box, Enclosure, Splitter, Fiber Survey screens
  updated from placeholders to functional with GPS capture + offline queue.
  Network API client added to mobile.
- 19 new backend tests (75 total).

### Phase 7 — Network Trace (complete)
- **Customer → OLT trace** — walks explicit DB relationships: Customer →
  CustomerNetworkLink → SplitterPort → FiberCore → Splice → FiberCore → ... → OLT.
  Never uses geographic proximity. Returns ordered node list with
  kind/id/label/detail per hop. Handles splitter port → sibling core traversal.
- **OLT → Customer trace** (reverse) — walks from OLT through fiber cables/cores/
  splices to all connected customers. Returns multiple trace paths.
- **Core trace** — shows a single fiber core's cable, upstream and
  downstream splices, and connected endpoints.
- **Trace API**: `GET /network/trace/customer/{id}`,
  `GET /network/trace/olt/{id}`, `GET /network/trace/core/{id}`
- **1 new permission code** (`network:trace:read`)
- **Frontend**: Network Trace visualization page with trace type selector
  (Customer→OLT / OLT→Customers / Core), ID input, vertical node list
  with arrows, color-coded by kind (customer=blue, OLT=green, fiber=orange,
  core=yellow, splice=red, splitter=cyan), found/error status.
- **6 new backend tests** (81 total).

### Phase 8 — Inventory (complete)
- **Warehouses** — org-scoped unique code, address + coordinates, manager
  link, active flag. Cannot be deleted while it holds stock or is
  referenced by a purchase order.
- **Stock item catalog** — org-scoped unique SKU, unit of measure, unit
  cost, reorder level, category, and `asset_class` (the network
  `asset_type` the item is typically installed into).
- **Stock levels** — one row per (warehouse, item), maintained lazily by
  movements. Exposes on-hand, reserved, available, reorder level, and an
  `is_low` flag. Dedicated `/low` endpoint reports shortfall per pair,
  plus a `/summary` endpoint (item/warehouse counts, total quantity,
  total value, low-stock count).
- **Stock movements** — append-only audit trail. Every quantity change
  writes a `stock_movement` row recording the signed delta and the
  resulting `balance_after`, so on-hand quantity is always reproducible
  from history. Types: `receipt`, `issue`, `adjustment` (signed delta),
  and `transfer_in`/`transfer_out` (paired rows). Issuing below zero is
  rejected with 409.
- **Stock ↔ network assets** — movements may carry `network_asset_id`,
  so field consumption of spares is attributed to the asset it was
  installed into. Filter the movement history by asset to answer
  "what was fitted to this OLT?" — this is the Phase 8 link between
  inventory and the network model.
- **Purchase orders** — status workflow `draft → pending_approval →
  approved → partially_received → received`, with `cancelled` from
  draft/pending_approval/approved. Dynamic lines with quantity, unit cost,
  and line totals; subtotal/tax/total recalculated on every change.
  Approval now goes through the Phase 9 multi-level chain. Receiving
  validates that the quantity does not exceed the outstanding amount,
  writes `receipt` movements (traceable back via
  `reference_type=purchase_order`), and flips the PO to `received` only
  when every line is complete. Edits are locked once the PO leaves
  `draft`.
- **10 new permission codes** (`inventory:warehouses:*`, `items:*`,
  `stock:*`, `movements:read`, `purchase_orders:read/write/approve`).
- **16 new backend tests** (97 total), including offline sync of queued
  field stock issues.
- **Frontend**: Inventory Stock (summary cards, stock levels, movement
  history, receipt/issue/adjust + transfer modals), Warehouses, Stock
  Items, and Purchase Orders (status-gated actions, dynamic line
  editor, receive modal). Nav gated on the real inventory permission
  codes.
- **Mobile**: Consume Stock screen — warehouse + item pickers, live
  available-quantity guard, optional network-asset typeahead filtered by
  the item's `asset_class`, offline queue support.
- **Mobile sync**: `/mobile/sync` now accepts a `stock_movement` entity
  type so issues recorded offline in the field are applied server-side
  (idempotency-keyed). Transfers are deliberately rejected offline.

### Phase 9 — Procurement (complete)
- **Suppliers** — org-scoped unique code, contact details, category,
  payment terms, lead time, tax ID and bank account, active flag.
  A supplier that has quoted cannot be deleted (409); deactivate instead.
- **Requests for quotation (RFQ)** — status workflow `draft → issued →
  closed`, plus `cancelled` from draft/issued. Drafts hold a dynamic line
  list (stock item, quantity, optional target unit cost) and can still
  be edited; issuing locks the RFQ so the bid basis cannot change
  mid-flight. Cancelling rejects any quotes still in `received`.
- **Supplier quotes** — any number of suppliers may bid on an issued
  RFQ, once each. Totals (`subtotal`, `tax`, `total`) are derived from
  the bid lines server-side, and each line is flagged `over_target` when
  the bid exceeds the RFQ's target unit cost, which is what makes the
  comparison view useful. Quotes are listed cheapest-first.
- **Awarding** — accepting a quote closes the RFQ and automatically
  rejects every competing quote, so exactly one supplier can win an RFQ.
  A quote can also be rejected on its own, leaving the RFQ open.
- **Quote → purchase order** — an accepted quote converts into a draft
  purchase order (`PO-<rfq_number>`) against a chosen warehouse, carrying
  the supplier details and re-deriving its own subtotal/total. The PO
  still has to clear the approval chain before stock can be received, and
  a quote can only ever be converted once.
- **Multi-level PO approval** — replaces the Phase 8 single-step approve
  endpoint (`POST /inventory/purchase-orders/{id}/approve`, now removed).
  A draft PO is submitted with an ordered list of approvers, whose list
  position is their approval level. Levels must be decided in ascending
  order; only the assigned approver (or a superuser) may decide their
  own level. The final approval moves the PO to `approved`; a rejection
  returns it to `draft` for revision with the decision history preserved
  for audit.
- **10 new permission codes** (`procurement:suppliers:read/write`,
  `rfq:read/write`, `quotes:read/write/approve`,
  `purchase_orders:read/write/approve`).
- **14 new backend tests** (111 total), covering quote arithmetic,
  single-winner award rules, conversion guards, approval ordering,
  approver identity, and edit/delete locking while pending.
- **Frontend**: Suppliers (search, category/active filters, contact
  details) and RFQs (status filter, issue/cancel, per-RFQ quote
  comparison with over-target warnings, award, and convert-to-PO). The
  Purchase Orders page now builds and drives the approval chain, and
  reports the new `pending_approval` status. Nav gated on the real
  procurement permission codes.


### Phase 10 — Accounting (complete)
- **Chart of accounts** — org-scoped unique code, account type
  (`asset`/`liability`/`equity`/`income`/`expense`) and kind
  (`cash`/`bank`/`accounts_receivable`/`accounts_payable`/`inventory`/
  `other`), optional parent account, active flag. An account with
  journal lines cannot be deleted (409); deactivate it instead.
- **Fiscal periods** — org-scoped code, date range, `open`/`closed`
  status with close-out metadata. Overlapping periods for an
  organization are rejected, and nothing posts into a closed period.
- **Double-entry journals** — draft entries with dynamic lines
  (account, debit xor credit, optional subledger party). Posting
  requires at least two lines and total debit == total credit.
  Posted entries are immutable: no edit, no delete, no re-post —
  corrections go through a reversal entry, which mirrors the lines,
  marks the original `reversed`, and links both ways.
- **Ledger and reports** — per-account ledger with running balance
  (normal-balance aware), trial balance, income statement
  (income minus expenses = net income), and balance sheet
  (assets = liabilities + equity + retained earnings). All reports
  read posted/reversed entries only.
- **Receivables and payables** — outstanding balance per party
  (customer/supplier/employee) derived from lines on the
  `accounts_receivable` / `accounts_payable` control accounts.
- **8 new permission codes** (`accounting:accounts:read/write`,
  `periods:read/write`, `journals:read/write/post`,
  `reports:read`); every change is audit-tracked.
- **15 new backend tests** (126 total), covering balanced posting,
  immutability, reversal, closed-period blocking, ledger running
  balances, receivable/payable outstanding amounts, and that the
  trial balance and balance sheet balance.
- **Frontend**: Accounting page with organization switcher and three
  tabs — chart of accounts (add/delete), journal entries (create
  draft with dynamic lines showing debit/credit totals, post,
  reverse, delete drafts), and reports (trial balance, income
  statement summary, receivables/payables outstanding). Nav gated on
  the real accounting permission codes.


## Frontend design system

The web frontend uses the Quantum Broadband glass + emboss design
language shared with `qb-bizbill`: deep-red primary (`#7a1218` ->
`#d0202f`) with green (`#1f9d55`) accents, frosted-glass surfaces with
emboss shadows and inset inputs, bundled Russo One / Source Sans Pro /
Source Serif Pro fonts (no CDN), a dark-red left sidebar (collapsible
on desktop, slide-over on mobile) with the Quantum `BrandMark`, and a
glass sticky topbar. Color, shadow and z-index tokens live in
`frontend/tailwind.config.js` and `frontend/src/index.css`; component
classes (`.btn`, `.input`, `.card`, `.table`, `.badge`, `.stat`) are
defined there too, so presentation changes do not touch API calls,
routes or page data flow.

## Live deployment

| | |
|---|---|
| URL | http://103.177.54.6:8040 |
| Swagger docs | http://103.177.54.6:8040/docs |
| Admin email | `mithun@qbinternet.com` |
| Admin password | stored in `/opt/isp-erp/.env` on the server |

## Repository layout

```
isp-erp/
  docs/                     # architecture + database design
  backend/                  # FastAPI + SQLAlchemy + Alembic
  frontend/                 # React + TS + Vite + Tailwind (web)
  mobile/                   # React Native + Expo (field workforce app)
    src/
      api/                 # client, auth, mobile API functions
      store/               # auth + sync context providers
      db/                  # SQLite offline queue
      components/          # Button, Input, Card, GPSCapture, FaceCapture, etc.
      screens/             # 18 screens (Login, Dashboard, Attendance, GPS, etc.)
      navigation/          # stack + tab navigators
      types/               # shared TypeScript types
      utils/               # idempotency + datetime helpers
    App.tsx
    package.json
  docker-compose.yml
  .env.example
  README.md
  docs/
    architecture.md
    database-design.md
```

## API endpoints (Phase 2)

```
POST   /api/v1/auth/login               # email + password → access + refresh JWT
POST   /api/v1/auth/refresh             # rotate refresh token
POST   /api/v1/auth/logout              # revoke refresh token
GET    /api/v1/auth/me                  # current user with roles + permissions

GET    /api/v1/users                    # paginated, searchable, filterable
POST   /api/v1/users                    # create user with role/perm assignment
GET    /api/v1/users/{id}               # get single user
PUT    /api/v1/users/{id}               # update user (including roles/perms)
DELETE /api/v1/users/{id}               # delete (blocks superuser delete)
POST   /api/v1/users/me/change-password # change own password

GET    /api/v1/organizations            # paginated, searchable
POST   /api/v1/organizations            # create
GET    /api/v1/organizations/{id}       # get
PUT    /api/v1/organizations/{id}       # update
DELETE /api/v1/organizations/{id}       # delete

GET    /api/v1/branches                # filter by organization_id
POST   /api/v1/branches                # create
GET    /api/v1/branches/{id}           # get
PUT    /api/v1/branches/{id}           # update
DELETE /api/v1/branches/{id}           # delete

GET    /api/v1/departments             # filter by org, branch
POST   /api/v1/departments             # create
GET    /api/v1/departments/{id}        # get
PUT    /api/v1/departments/{id}        # update
DELETE /api/v1/departments/{id}        # delete

GET    /api/v1/roles                   # with embedded permissions
POST   /api/v1/roles                   # create with permission_ids
GET    /api/v1/roles/{id}              # get with permissions
PUT    /api/v1/roles/{id}              # update (including permission_ids)
DELETE /api/v1/roles/{id}             # delete (blocks system roles)

GET    /api/v1/permissions             # filterable by module
POST   /api/v1/permissions             # create
PUT    /api/v1/permissions/{id}        # update
DELETE /api/v1/permissions/{id}       # delete

GET    /api/v1/audit-logs              # filter by user, action, entity
GET    /api/v1/audit-logs/{id}         # get single log entry

GET    /api/v1/settings                # filterable by category
POST   /api/v1/settings                # create
GET    /api/v1/settings/{id}           # get
PUT    /api/v1/settings/{id}           # update
DELETE /api/v1/settings/{id}          # delete

GET    /api/v1/health/live             # liveness probe
GET    /api/v1/health/ready            # readiness (db + redis + postgis)
```

## Permission codes (Phase 2)

```
core:users:read        core:users:write
core:roles:read        core:roles:write
core:organizations:read  core:organizations:write
core:branches:read       core:branches:write
core:departments:read    core:departments:write
core:settings:read       core:settings:write
core:audit:read
```

## Quick start (Docker)

```bash
cp .env.example .env          # then edit secrets
docker compose build
docker compose up -d db redis
docker compose up -d backend frontend
docker compose exec backend alembic upgrade head
docker compose exec backend python -c "from app.db.session import SessionLocal; from app.bootstrap import seed_initial_data; s=SessionLocal(); print(seed_initial_data(s)); s.close()"
# visit http://localhost:8040
```

## Quick start (local dev)

Backend:

```bash
cd backend
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

## Tests

```bash
# backend (126 tests)
cd backend && pytest -q
# frontend (6 tests)
cd frontend && npm test -- --run
```

## CI

GitHub Actions (`.github/workflows/ci.yml`):
- **frontend job**: typecheck → lint → test → build
- **backend job**: ruff → alembic upgrade head (against postgis container) → pytest

## Phasing

| Phase | Status | Description |
|-------|--------|-------------|
| 1 | ✅ Complete | Foundation (auth, Docker, DB, CI) |
| 2 | ✅ Complete | Core ERP (org, branches, departments, roles, permissions, users, audit, settings) |
| 3 | ✅ Complete | HRM (employees, designations, shifts, holidays, leave, attendance) |
| 4 | ✅ Complete | Mobile (React Native + Expo + GPS + facial + offline sync) |
| 5 | ✅ Complete | Customers + Field Service (customers, locations, visits, work orders) |
| 6 | ✅ Complete | Network GIS (map, assets, fiber cables/cores, splices, splitters, PostGIS) |
| 7 | ✅ Complete | Network Trace (customer→OLT, OLT→customer, core trace) |
| 8 | ✅ Complete | Inventory (warehouses, stock items, stock levels, movements, purchase orders) |
| 9 | ✅ Complete | Procurement (suppliers, RFQ, supplier quotes, quote→PO conversion, multi-level PO approvals) |
| 10 | ✅ Complete | Accounting (chart of accounts, journals/ledger, receivables/payables, reports) |
| 11 | Pending | Operational Billing |
| 12 | Pending | Reporting + hardening |

## Security notes

- Never hard-code secrets; copy `.env.example` to `.env` and fill in real values.
- Never expose database directly to the frontend.
- All protected endpoints enforce RBAC server-side.
- Financial transactions will be immutable after posting; corrections use reversals.
- All CRUD operations on core entities are audit-logged with previous/new values.