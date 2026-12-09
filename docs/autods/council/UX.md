# Vehicle Sales and Service workspaces

UX note for the council. Read from `origin/develop` at `3abda7f` (9 December 2026, 19:11 Asia/Manila). Source is the workspace JSON, the sidebar JSON, the desktop icons, and the DocType forms those links name. The desk was not opened in a browser. No workspace, form, or other application file was changed.

`docs/project/UX_DESIGN_STANDARDS.md` is the target desk list this note checks. Standards for later UI work stay in [UX_DESIGN_STANDARDS.md](../UX_DESIGN_STANDARDS.md).

## Where a link lives

A module page has two navigation files.

- The Workspace `content` array is the page: number cards, shortcuts, cards, and charts. A shortcut or card renders only when `content` names it. Shortcut `doc_view` on both pages is `List`, and `stats_filter` is `[]`, so each shortcut opens the full list.
- The Workspace Sidebar is what the desktop icon opens. The icon `link_type` is `Workspace Sidebar`. The sidebar Home item then opens the workspace.

Rows in the Workspace `links` table that sit before the first Card Break are stored on the document and are not named by `content`.

Targets such as Sales Invoice and Customer are ERPNext DocTypes. This app does not ship their form JSON. The link string is still the name the desk resolves when ERPNext is installed.

Both workspaces are `public: 1` with `roles: []`. The page is shared. The form permission, not the workspace, decides who can open the document.

## Vehicle Sales

Files:

- Page: `autods/vehicle_sales/workspace/vehicle_sales/vehicle_sales.json`
- Sidebar: `autods/vehicle_sales/workspace_sidebar/vehicle_sales.json`
- Icon: `autods/desktop_icon/vehicle_sales.json` (`link_to` Vehicle Sales, parent icon ERPNext)

One Vehicle Sales sidebar file exists. Label Vehicle Sales, module Vehicle Sales, icon `car-front`.

### Page

Number cards count Vehicle Unit. The form status Select is `Available`, `Reserved`, `Sold`, `In Service`, and the card filters use those same strings.

| Card | Counts | Filter |
|---|---|---|
| Total Vehicle Units | Vehicle Unit | none |
| Available Vehicle Units | Vehicle Unit | status = Available |
| Reserved Vehicle Units | Vehicle Unit | status = Reserved |
| Sold Vehicle Units | Vehicle Unit | status = Sold |
| Vehicle Units In Service | Vehicle Unit | status = In Service |

Shortcuts:

| Label on the page | Opens | Form status (read-only on the form) |
|---|---|---|
| Vehicle Quotation | Vehicle Sales Quote | Draft, Open, Ordered, Lost, Cancelled, Expired |
| Vehicle Sales Order | Vehicle Sales Order | Draft, To Deliver and Bill, To Bill, To Deliver, Completed, Cancelled, Closed. Also delivery status Not Delivered, Delivered, Returned, and billing status Not Billed, Partly Billed, Fully Billed |
| Vehicle Delivery | Vehicle Delivery Note | Draft, Delivered, Returned, Cancelled |
| Sales Invoice | Sales Invoice (ERPNext) | ERPNext form |

The shortcut label and the form name differ for the quote (Vehicle Quotation / Vehicle Sales Quote) and the delivery (Vehicle Delivery / Vehicle Delivery Note).

Cards under Masters and Setup:

| Card | Links |
|---|---|
| Vehicle Units | Vehicle Unit, Vehicle Make, Vehicle Model, Vehicle Variant, Vehicle Edition, Vehicle Accessory |
| Selling | Customer, Customer Group, Price List, Delivery Checklist Item, Item Price, Pricing Rule, Promotional Scheme |
| Stocks | Delivery Checklist Item |

Customer, Customer Group, Price List, Item Price, Pricing Rule, and Promotional Scheme are ERPNext forms. Delivery Checklist Item is the only AutoDS form on the Selling card, and it is the only link on the Stocks card.

Cards under Reports. Each `link_to` matches a Report JSON name under `autods/vehicle_sales/report/`.

| Card | Label | Report |
|---|---|---|
| Operational | Available Vehicle Units | Available Vehicle Units |
| Operational | Reserved Vehicle Units | Reserved Vehicle Units |
| Operational | Vehicle Units In Service | Vehicle Units In Service |
| Operational | Vehicle Sales Summary | Vehicle Sales Summary |
| Cost Analysis | Vehicle Inventory Cost | Vehicle Inventory Cost |
| Cost Analysis | Vehicle Unit Cost by Make Model | Vehicle Unit Cost by Make Model |
| Cost Analysis | Inventory Value by Warehouse | Inventory Value by Warehouse |
| Cost Analysis | Accessory Cost Summary | Accessory Cost Summary |
| Analytics & Insights | Vehicle Units Summary | Vehicle Units Summary |
| Analytics & Insights | Vehicle Sales by Make Model | Vehicle Sales by Make Model |
| Analytics & Insights | Vehicle Inventory by Status | Vehicle Inventory by Status |
| Analytics & Insights | Vehicle Sales Trend | Vehicle Sales Trend |

### Sidebar

| Section | Links |
|---|---|
| Home | Workspace Vehicle Sales |
| Vehicle Units & Masters | Vehicle Unit, Vehicle Make, Vehicle Model, Vehicle Variant, Vehicle Edition, Vehicle Accessory, Delivery Checklist Item |
| Transactions | Vehicle Sales Quote, Vehicle Sales Order, Vehicle Delivery Note, Vehicle Receiving, Sales Invoice |
| Reports | Vehicle Inventory Cost, Vehicle Units Summary, Vehicle Sales Summary, Vehicle Sales Trend, Vehicle Sales by Make Model |

Vehicle Receiving is a sidebar transaction. The page `content` has no shortcut and no card for it. The receiving form status is Draft, Received, Cancelled (read-only). Its permissions are Stock User and System Manager.

The sidebar report list is five reports. The page also links Available Vehicle Units, Reserved Vehicle Units, Vehicle Units In Service, Vehicle Unit Cost by Make Model, Inventory Value by Warehouse, Accessory Cost Summary, and Vehicle Inventory by Status.

### Forms the links open

| Form | File | Who the form admits |
|---|---|---|
| Vehicle Sales Quote | `autods/vehicle_sales/doctype/vehicle_sales_quote/vehicle_sales_quote.json` | Sales User, System Manager |
| Vehicle Sales Order | `autods/vehicle_sales/doctype/vehicle_sales_order/vehicle_sales_order.json` | Sales User, System Manager |
| Vehicle Delivery Note | `autods/vehicle_sales/doctype/vehicle_delivery_note/vehicle_delivery_note.json` | Sales User, Stock User, System Manager |
| Vehicle Receiving | `autods/vehicle_sales/doctype/vehicle_receiving/vehicle_receiving.json` | Stock User, System Manager |
| Vehicle Unit | two JSON files share this name | System Manager on both |

The Vehicle Unit link string is `Vehicle Unit`. These two forms use that name:

- `autods/vehicle_sales/doctype/vehicle_unit/vehicle_unit.json` (module Vehicle Sales, 40 fields, autoname `field:code`, title `plate_no`). Status is on the form and in list view. Tabs are Configurations & Accessories, Specifications, Vehicle Sales, and Insurance. The Insurance tab is a Tab Break with no fields after it in `field_order`. The sales tab links Customer, Vehicle Receiving, Vehicle Delivery Note, Sales Invoice, and the legacy Purchase Receipt and Delivery Note.
- `autods/autods/doctype/vehicle_unit/vehicle_unit.json` (module AutoDS, 16 fields, no status Select).

Vehicle Sales Settings (`autods/vehicle_sales/doctype/vehicle_sales_settings/vehicle_sales_settings.json`, single, Accounts Manager and System Manager) is not a workspace link and not a sidebar link.

Financing Institution, Insurance, and Insurance Company are forms in this app. Vehicle Sales does not link them. Purchase Order is not a link.

## Service

Files:

- Page: `autods/service/workspace/service/service.json`
- Module-folder sidebar: `autods/service/workspace_sidebar/service.json`
- Second sidebar file, same document name Service: `autods/workspace_sidebar/service.json`
- Icon: `autods/desktop_icon/service.json` (`link_to` Service, `restrict_removal` 1, no parent icon)

Vehicle Sales keeps a single sidebar, at `autods/vehicle_sales/workspace_sidebar/vehicle_sales.json`. Service has that module-folder file and a second file at `autods/workspace_sidebar/service.json` with the same document name.

### Page

Number cards placed in `content`:

| Workspace label | Number Card name | Counts | Filter |
|---|---|---|---|
| Total Revenue | Total Revenue | Sum of Repair Order `grand_total` | `repair_date` this month, `docstatus` = 1. The card record’s own label is Total Revenue |
| Total Repair Orders | Total Repair Orders | Count of Repair Order | `repair_date` this month. The card has no `docstatus` filter |
| Open Job Cards | Open Job Cards | Count of Job Card | status in Open, Work In Progress. The card record’s own label is Open Jobs |

Total Revenue reads Repair Order. The Sales Invoice shortcut is a separate list, with an empty stats filter.

These Number Card files are in `autods/service/number_card/` and are not named by Service `content`:

| Card | Counts |
|---|---|
| Warranty Orders | Submitted Repair Orders this month that have a charge with `bill_type` Warranty |
| Insurance Orders | Submitted Repair Orders this month that have a charge with `bill_type` Insurance |
| Customer Orders | Submitted Repair Orders this month that have a charge with `bill_type` Customer |
| Average Order Value | Average Repair Order `grand_total`, submitted, this month |
| Active Technicians | Job Cards this month with repair order and technician set |
| Completed Job Cards | Job Cards this month with status Completed |
| Parts Value Consumed | Sum of Repair Order Charges amount where `service_item_type` is Spareparts, parent repair order submitted in the last month |

Shortcuts, in page order. Each opens a list.

| Label on the page | Opens | Form status |
|---|---|---|
| Appointment | Service Appointment | Scheduled, Confirmed, In Progress, Completed, No-show, Cancelled |
| Repair Estimate | Repair Estimate | Draft, Submitted, Approved, Rejected, Converted to RO |
| Repair Order | Repair Order | Draft, Submitted, Approved, Rejected, Converted to RO |
| Job Card | Job Card | Open, Work In Progress, On Hold, Completed, Cancelled |
| Spareparts Request | Spareparts Request | Draft, Requested, Approved, Rejected, Issued, Cancelled |
| Shopfloor Schedule | ShopFloor Schedule | Scheduled, In Progress, Completed, Cancelled |
| Sales Invoice | Sales Invoice (ERPNext) | ERPNext form |
| Gate Pass | Gate Pass | Entry Only, Exit Only, Completed, Cancelled |

The estimate and the order share one status list. The order form still offers Converted to RO.

Cards under Setup and Masters:

| Card | Links |
|---|---|
| Repair Setup | Service Type, Service Template, Repair Concern |
| Vehicles | Vehicle Unit, Vehicle Make, Vehicle Model |
| Job Management | Work Area, Technician Group, Technician Skills Group, Service Inspection Template |

Job Management links masters. Job Card, Gate Pass, Spareparts Request, and ShopFloor Schedule are shortcuts, not links inside that card.

Cards under Reports:

| Card | Label on the card | Report name |
|---|---|---|
| Operational | Open Repair Orders | Open Repair Orders |
| Operational | Job Cards by Status | Job Cards by Status |
| Operational | Repair Order Aging | Repair Order Aging |
| Operational | Repair Order Summary | Service Repair Order Summary |
| Operational | Job Card Summary | Job Card Summary |
| Cost Analysis | Labor vs Parts by Repair Type | Labor vs Parts by Repair Type |
| Cost Analysis | Parts Cost by Bill Type | Parts Cost by Bill Type |
| Cost Analysis | Cost by Service Type | Cost by Service Order Type |
| Cost Analysis | Service Revenue Analysis | Service Revenue Analysis |
| Cost Analysis | Service Parts Consumption | Service Parts Consumption |
| Analytics & Insights | Repair Orders by Status | Repair Orders by Status |
| Analytics & Insights | Revenue by Repair Type | Revenue by Repair Type |
| Analytics & Insights | Top Customers by Revenue | Top Customers by Revenue |
| Analytics & Insights | Technician Performance | Technician Performance |

Repair Order Summary on the card opens the report Service Repair Order Summary. Cost by Service Type opens Cost by Service Order Type.

Open Repair Orders (`autods/service/report/open_repair_orders/open_repair_orders.py`) keeps rows whose status is outside `Completed` and `Cancelled`. Those two strings are not options on the Repair Order form. The report client filter (`open_repair_orders.js`) offers Draft, In Progress, and Paint. In Progress and Paint are not options on the form. The form options are Draft, Submitted, Approved, Rejected, and Converted to RO.

Charts, all report charts under `autods/service/dashboard_chart/`. Each chart’s report is also a card link above.

| Chart | Report |
|---|---|
| Repair Orders by Status Chart | Repair Orders by Status |
| Job Cards by Status Chart | Job Cards by Status |
| Repair Order Aging Chart | Repair Order Aging |
| Labor vs Parts by Repair Type Chart | Labor vs Parts by Repair Type |
| Parts Cost by Bill Type Chart | Parts Cost by Bill Type |
| Cost by Service Type Chart | Cost by Service Order Type |
| Revenue by Repair Type Chart | Revenue by Repair Type |
| Top Customers by Revenue Chart | Top Customers by Revenue |
| Technician Performance Chart | Technician Performance |

### Sidebar the module file links

`autods/service/workspace_sidebar/service.json`:

| Section | Links |
|---|---|
| Home | Workspace Service |
| Orders & Appointments | Service Appointment, Repair Estimate, Repair Order |
| Job Management | Job Card, Spareparts Request, Gate Pass, ShopFloor Schedule |
| Setup & Masters | Vehicle Unit, Service Type, Service Template, Repair Concern, Work Area, Technician Group, Service Inspection Template |
| Reports | Service Repair Order Summary, Job Card Summary, Service Revenue Analysis, Service Parts Consumption, Technician Performance |
| Settings | Service Settings |

Sales Invoice is a page shortcut and is not a sidebar item. Technician Skills Group is on the Job Management card and is not a sidebar item. Vehicle Make and Vehicle Model are on the Vehicles card and are not sidebar items. Service Settings is a sidebar item and is not a page card. The settings form is a single, permission System Manager (`autods/service/doctype/service_settings/service_settings.json`).

The page report cards also link Open Repair Orders, Job Cards by Status, Repair Order Aging, Labor vs Parts by Repair Type, Parts Cost by Bill Type, Cost by Service Order Type, Revenue by Repair Type, and Top Customers by Revenue. Those eight are not on this sidebar.

### Second Service sidebar file

`autods/workspace_sidebar/service.json` has the same name, Service, and the same module, Service. Its Orders, Job Management, and Setup sections match the module file, with two differences that matter on the desk if this file is the one imported:

- A Dashboard item, `link_type` Dashboard, with no `link_to`.
- Settings is one link labeled Settings that opens Service Settings. There is no Reports section.

### Forms the service links open

Repair Order, Repair Estimate, and Service Appointment each have an HTML field `dashboard_html` whose markup is `<div class="autods-repair-dashboard-root"></div>`. Job Card has a Dashboard tab with the same markup. That dashboard is the form. It is not a workspace.

| Form | Who the form admits |
|---|---|
| Service Appointment | Service User, Service Manager, System Manager |
| Job Card | Service User, Service Manager, System Manager |
| Repair Estimate | System Manager |
| Repair Order | System Manager |
| Gate Pass | System Manager |
| ShopFloor Schedule | System Manager |
| Spareparts Request | System Manager |
| Service Template | Service Manager, System Manager |
| Service Settings | System Manager |

Service User and Service Manager are permission labels on these forms. [ROLE_PERMISSION_MATRIX.md](../ROLE_PERMISSION_MATRIX.md) records that this app does not ship Role JSON for them.

## Role workspaces still missing

Workspace JSON in this repository:

| Workspace | File | Roles |
|---|---|---|
| Vehicle Sales | `autods/vehicle_sales/workspace/vehicle_sales/vehicle_sales.json` | none (`roles: []`, public) |
| Service | `autods/service/workspace/service/service.json` | none (`roles: []`, public) |
| Spareparts | `autods/spareparts/workspace/spareparts/spareparts.json` | none (`roles: []`, public) |

No other Workspace file exists. No workspace is named for a role. Desktop icons exist for those three module names, and each icon’s `roles` array is empty.

`docs/project/UX_DESIGN_STANDARDS.md` lists sixteen desks. `docs/project/TARGET_ARCHITECTURE.md` calls that list seventeen role workspaces. This note uses the sixteen names in the standards table and does not add a name. Parts manager and parts personnel are one row there.

A row is a missing role workspace when no Workspace document is that desk. A shortcut on Vehicle Sales or Service is a shared module link. It does not make the role desk exist.

| Desk | Role workspace | What Vehicle Sales or Service already opens |
|---|---|---|
| Executive | Missing | No margin card, and no branch or brand filter, on either page |
| Dealership manager | Missing | Reserved Vehicle Units counts units in status Reserved. The order form can show To Deliver and a billing status. No link lists reserved units that are not delivered, and no link lists repair orders without an invoice |
| Sales manager | Missing | Quote, order, delivery, and Sales Invoice lists. The filters are empty. The order form already has To Deliver, To Bill, and the billing status Select |
| Sales executive | Missing | The same four lists. Nothing on the workspace filters by owner or by Sales Person |
| Vehicle inventory controller | Missing | The five Vehicle Unit counts and the Operational report card on Vehicle Sales |
| Procurement officer | Missing | Vehicle Receiving on the Vehicle Sales sidebar. Purchase Order is not linked. The receiving form has no “receiving not complete” list filter on the workspace |
| Service manager | Missing | The Service page counts and the repair-order and job-card lists, on a public workspace |
| Service advisor | Missing | Appointment and Repair Estimate lists. The advisor dashboard is `dashboard_html` on those forms |
| Workshop supervisor | Missing | ShopFloor Schedule list |
| Technician | Missing | Job Card list, unfiltered. Technician Performance is a report and a chart. The job card dashboard is the form’s Dashboard tab |
| Parts manager and personnel | Missing as a role desk | These two workspaces do not link Parts Compatibility. The public Spareparts workspace is the module page |
| Warranty officer | Missing | The Warranty Orders number card is on disk and is not on the Service page. No claim form is linked |
| Finance and insurance officer | Missing | The Insurance Orders number card is on disk and is not on the Service page. The Vehicle Unit Insurance tab has no fields. Financing Institution, Insurance, and Insurance Company are not linked from either workspace |
| Accounting | Missing | Sales Invoice is an unfiltered shortcut on both pages. Journal Entry, Payment Entry, and Vehicle Cost Ledger are not links |
| Customer relations | Missing | No complaint, reminder, or follow-up document is linked |
| System administrator | Missing as an AutoDS desk | Service Settings is on the Service sidebar. Vehicle Sales Settings is a single and is not linked from the Vehicle Sales workspace or sidebar |

The standard already says these desks wait until the role permissions exist, and that empty workspaces should not be added ahead of that. This note records the gap. It does not add the workspaces.
