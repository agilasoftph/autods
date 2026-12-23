# DocType dictionary

**Assessed tree:** `origin/develop` at `b1dda31` (9 December 2026, Asia/Manila). Warranty Claim (ADR-031), Trade In (ADR-032, appraisal facts in ADR-035), Financing (ADR-033, lender in ADR-036), and Registration (ADR-034, fee and authority labels in ADR-037) were added on 10 December 2026 (Asia/Manila). Customer Notice (ADR-038) was added the same day. ADR-039 queues its email and stores no address. Principal Target (ADR-041) links a Vehicle Make and an optional Sales Invoice.

**Method:** Every DocType JSON under `autods/`. 99 files. This catalog lists what is in the repository. It does not claim that a site has data in each table.

Two files share the name Vehicle Unit. The operational document is `autods/vehicle_sales/doctype/vehicle_unit` (40 fields, status Available / Reserved / Sold / In Service). The stub is `autods/autods/doctype/vehicle_unit` (16 fields, controller is `pass`).

Child tables have no permission rows. `issingle` is the Frappe single-document flag. Classifications are in [GAP_ANALYSIS.md](GAP_ANALYSIS.md).


## Counts
| Measure | Count |
|---|---|
| DocTypes | 99 |
| Main | 52 |
| Child | 43 |
| Single | 4 |
| Submittable | 14 |
| Module Service | 50 |
| Module Vehicle Sales | 25 |
| Module AutoDS | 17 |
| Module Sales and Pricing | 4 |
| Module Spareparts | 3 |

## Catalog
| Module | DocType | Kind | Submittable | Autoname | Roles | Fields | Path |
|---|---|---|---|---|---|---|---|
| AutoDS | Body Type | Main | No | `—` | System Manager | 2 | `autods/autods/doctype/body_type/body_type.json` |
| AutoDS | Drive Type | Main | No | `field:code` | System Manager | 2 | `autods/autods/doctype/drive_type/drive_type.json` |
| AutoDS | Financing Institution | Main | No | `—` | System Manager | 2 | `autods/autods/doctype/financing_institution/financing_institution.json` |
| AutoDS | Fuel Type | Main | No | `field:code` | System Manager | 4 | `autods/autods/doctype/fuel_type/fuel_type.json` |
| AutoDS | Inspection Item Category | Main | No | `—` | System Manager | 1 | `autods/autods/doctype/inspection_item_category/inspection_item_category.json` |
| AutoDS | Insurance | Main | No | `—` | System Manager | 2 | `autods/autods/doctype/insurance/insurance.json` |
| AutoDS | Repair Diagnostic | Main | No | `field:code` | System Manager | 5 | `autods/autods/doctype/repair_diagnostic/repair_diagnostic.json` |
| AutoDS | Repair Type | Main | No | `field:code` | System Manager | 5 | `autods/autods/doctype/repair_type/repair_type.json` |
| AutoDS | Service BOM | Main | No | `format:BOM-{vehicle_item}-{######}` | System Manager | 7 | `autods/autods/doctype/service_bom/service_bom.json` |
| AutoDS | Service BOM Item | Child | No | `—` | — | 5 | `autods/autods/doctype/service_bom_item/service_bom_item.json` |
| AutoDS | Service BOO | Main | No | `format:BOO-{vehicle_item}-{####}` | System Manager | 4 | `autods/autods/doctype/service_boo/service_boo.json` |
| AutoDS | Service BOO Item | Child | No | `—` | — | 6 | `autods/autods/doctype/service_boo_item/service_boo_item.json` |
| AutoDS | Service Job Card Operation | Child | No | `—` | — | 9 | `autods/autods/doctype/service_job_card_operation/service_job_card_operation.json` |
| AutoDS | Transmission Type | Main | No | `field:code` | System Manager | 2 | `autods/autods/doctype/transmission_type/transmission_type.json` |
| AutoDS | Vehicle Item | Main | No | `field:code` | System Manager | 15 | `autods/autods/doctype/vehicle_item/vehicle_item.json` |
| AutoDS | Vehicle Unit | Main | No | `field:code` | System Manager | 16 | `autods/autods/doctype/vehicle_unit/vehicle_unit.json` |
| AutoDS | VINCheck | Main | No | `—` | System Manager | 6 | `autods/autods/doctype/vincheck/vincheck.json` |
| Sales and Pricing | Insurance Company | Main | No | `field:company_code` | System Manager | 14 | `autods/sales_and_pricing/doctype/insurance_company/insurance_company.json` |
| Sales and Pricing | Insurance Types Offered | Child | No | `—` | — | 4 | `autods/sales_and_pricing/doctype/insurance_types_offered/insurance_types_offered.json` |
| Sales and Pricing | Pricing Strategy | Main | No | `field:strategy_code` | System Manager | 10 | `autods/sales_and_pricing/doctype/pricing_strategy/pricing_strategy.json` |
| Sales and Pricing | Sales and Pricing Settings | Single | No | `—` | System Manager | 14 | `autods/sales_and_pricing/doctype/sales_and_pricing_settings/sales_and_pricing_settings.json` |
| Service | Concern Category | Main | No | `field:code` | System Manager | 4 | `autods/service/doctype/concern_category/concern_category.json` |
| Service | Default Service Inspection | Child | No | `—` | — | 5 | `autods/service/doctype/default_service_inspection/default_service_inspection.json` |
| Service | Default Service Inspection Template | Child | No | `—` | — | 2 | `autods/service/doctype/default_service_inspection_template/default_service_inspection_template.json` |
| Service | Employee Service Skill | Main | No | `hash` | System Manager | 2 | `autods/service/doctype/employee_service_skill/employee_service_skill.json` |
| Service | Gate Pass | Main | No | `naming_series:` | System Manager | 24 | `autods/service/doctype/gate_pass/gate_pass.json` |
| Service | Inspection Item | Main | No | `field:code` | System Manager | 6 | `autods/service/doctype/inspection_item/inspection_item.json` |
| Service | Job Card | Main | Yes | `naming_series:` | Service Manager, Service User, System Manager | 31 | `autods/service/doctype/job_card/job_card.json` |
| Service | Job Card Spareparts Request | Child | No | `—` | — | 13 | `autods/service/doctype/job_card_spareparts_request/job_card_spareparts_request.json` |
| Service | Job Card Work Detail | Child | No | `—` | — | 5 | `autods/service/doctype/job_card_work_detail/job_card_work_detail.json` |
| Service | Repair Concern | Main | No | `—` | System Manager | 7 | `autods/service/doctype/repair_concern/repair_concern.json` |
| Service | Repair Concern Order Type | Child | No | `—` | — | 1 | `autods/service/doctype/repair_concern_order_type/repair_concern_order_type.json` |
| Service | Repair Estimate | Main | Yes | `naming_series:` | System Manager | 126 | `autods/service/doctype/repair_estimate/repair_estimate.json` |
| Service | Repair Estimate Charges | Child | No | `—` | — | 24 | `autods/service/doctype/repair_estimate_charges/repair_estimate_charges.json` |
| Service | Repair Estimate Concerns | Child | No | `—` | — | 6 | `autods/service/doctype/repair_estimate_concerns/repair_estimate_concerns.json` |
| Service | Repair Estimate Diagnostics | Child | No | `—` | — | 5 | `autods/service/doctype/repair_estimate_diagnostics/repair_estimate_diagnostics.json` |
| Service | Repair Estimate Overhead | Child | No | `—` | — | 13 | `autods/service/doctype/repair_estimate_overhead/repair_estimate_overhead.json` |
| Service | Repair Estimate Photos | Child | No | `—` | — | 5 | `autods/service/doctype/repair_estimate_photos/repair_estimate_photos.json` |
| Service | Repair Estimate Service Inspection | Child | No | `—` | — | 7 | `autods/service/doctype/repair_estimate_service_inspection/repair_estimate_service_inspection.json` |
| Service | Repair Estimate Services | Child | No | `—` | — | 11 | `autods/service/doctype/repair_estimate_services/repair_estimate_services.json` |
| Service | Repair Estimate Spareparts | Child | No | `—` | — | 18 | `autods/service/doctype/repair_estimate_spareparts/repair_estimate_spareparts.json` |
| Service | Repair Order | Main | Yes | `naming_series:` | System Manager | 134 | `autods/service/doctype/repair_order/repair_order.json` |
| Service | Repair Order Charges | Child | No | `—` | — | 23 | `autods/service/doctype/repair_order_charges/repair_order_charges.json` |
| Service | Repair Order Concerns | Child | No | `—` | — | 6 | `autods/service/doctype/repair_order_concerns/repair_order_concerns.json` |
| Service | Repair Order Diagnostics | Child | No | `—` | — | 5 | `autods/service/doctype/repair_order_diagnostics/repair_order_diagnostics.json` |
| Service | Repair Order Overhead | Child | No | `—` | — | 12 | `autods/service/doctype/repair_order_overhead/repair_order_overhead.json` |
| Service | Repair Order Photos | Child | No | `—` | — | 5 | `autods/service/doctype/repair_order_photos/repair_order_photos.json` |
| Service | Repair Order Service Inspection | Child | No | `—` | — | 7 | `autods/service/doctype/repair_order_service_inspection/repair_order_service_inspection.json` |
| Service | Repair Order Services | Child | No | `—` | — | 10 | `autods/service/doctype/repair_order_services/repair_order_services.json` |
| Service | Repair Order Spareparts | Child | No | `—` | — | 17 | `autods/service/doctype/repair_order_spareparts/repair_order_spareparts.json` |
| Service | RO Customer Bill | Child | No | `—` | — | 11 | `autods/service/doctype/ro_customer_bill/ro_customer_bill.json` |
| Service | RO Insurance Bill | Child | No | `—` | — | 13 | `autods/service/doctype/ro_insurance_bill/ro_insurance_bill.json` |
| Service | RO Legacy Service Row | Child | No | `—` | — | 12 | `autods/service/doctype/ro_legacy_service_row/ro_legacy_service_row.json` |
| Service | Service Appointment | Main | Yes | `naming_series:` | Service Manager, Service User, System Manager | 30 | `autods/service/doctype/service_appointment/service_appointment.json` |
| Service | Service Inspection | Main | No | `naming_series:` | System Manager | 20 | `autods/service/doctype/service_inspection/service_inspection.json` |
| Service | Service Inspection Item | Child | No | `—` | — | 10 | `autods/service/doctype/service_inspection_item/service_inspection_item.json` |
| Service | Service Inspection Template | Main | No | `field:template_name` | System Manager | 5 | `autods/service/doctype/service_inspection_template/service_inspection_template.json` |
| Service | Service Inspection Template Item | Child | No | `—` | — | 6 | `autods/service/doctype/service_inspection_template_item/service_inspection_template_item.json` |
| Service | Service Settings | Single | No | `—` | System Manager | 29 | `autods/service/doctype/service_settings/service_settings.json` |
| Service | Service Template | Main | No | `field:template_name` | Service Manager, System Manager | 21 | `autods/service/doctype/service_template/service_template.json` |
| Service | Service Template Charges | Child | No | `—` | — | 21 | `autods/service/doctype/service_template_charges/service_template_charges.json` |
| Service | Service Template Service Inspections | Child | No | `—` | — | 2 | `autods/service/doctype/service_template_service_inspections/service_template_service_inspections.json` |
| Service | Service Type | Main | No | `field:code` | System Manager | 8 | `autods/service/doctype/service_type/service_type.json` |
| Service | ShopFloor Schedule | Main | Yes | `naming_series:` | System Manager | 14 | `autods/service/doctype/shopfloor_schedule/shopfloor_schedule.json` |
| Service | Spareparts Request | Main | No | `naming_series:` | System Manager | 13 | `autods/service/doctype/spareparts_request/spareparts_request.json` |
| Service | Spareparts Request Item | Child | No | `—` | — | 6 | `autods/service/doctype/spareparts_request_item/spareparts_request_item.json` |
| Service | Technician Group | Main | No | `field:code` | System Manager | 2 | `autods/service/doctype/technician_group/technician_group.json` |
| Service | Technician Skill | Child | No | `—` | — | 2 | `autods/service/doctype/technician_skill/technician_skill.json` |
| Service | Technician Skills Group | Main | No | `field:skill_group_name` | System Manager | 3 | `autods/service/doctype/technician_skills_group/technician_skills_group.json` |
| Service | Work Area | Main | No | `field:work_area_name` | System Manager | 6 | `autods/service/doctype/work_area/work_area.json` |
| Service | Warranty Claim | Main | Yes | `naming_series:` | System Manager | 6 | `autods/service/doctype/warranty_claim/warranty_claim.json` |
| Service | Customer Notice | Main | Yes | `naming_series:` | Service User, Service Manager, System Manager | 5 | `autods/service/doctype/customer_notice/customer_notice.json` |
| Spareparts | Parts Compatibility | Main | No | `naming_series:` | System Manager | 15 | `autods/spareparts/doctype/parts_compatibility/parts_compatibility.json` |
| Spareparts | Parts Supersession | Main | No | `naming_series:` | System Manager | 10 | `autods/spareparts/doctype/parts_supersession/parts_supersession.json` |
| Spareparts | Spareparts Settings | Single | No | `—` | System Manager | 10 | `autods/spareparts/doctype/spareparts_settings/spareparts_settings.json` |
| Vehicle Sales | Compatible Vehicle Models | Child | No | `—` | — | 3 | `autods/vehicle_sales/doctype/compatible_vehicle_models/compatible_vehicle_models.json` |
| Vehicle Sales | Delivery Checklist Item | Main | No | `field:code` | Sales User, System Manager | 3 | `autods/vehicle_sales/doctype/delivery_checklist_item/delivery_checklist_item.json` |
| Vehicle Sales | Financing | Main | Yes | `naming_series:` | Sales User, System Manager | 6 | `autods/vehicle_sales/doctype/financing/financing.json` |
| Vehicle Sales | Principal Target | Main | Yes | `naming_series:` | Sales User, System Manager | 5 | `autods/vehicle_sales/doctype/principal_target/principal_target.json` |
| Vehicle Sales | Edition Features | Child | No | `—` | — | 2 | `autods/vehicle_sales/doctype/edition_features/edition_features.json` |
| Vehicle Sales | Registration | Main | Yes | `naming_series:` | Sales User, System Manager | 5 | `autods/vehicle_sales/doctype/registration/registration.json` |
| Vehicle Sales | Trade In | Main | Yes | `naming_series:` | Sales User, System Manager | 9 | `autods/vehicle_sales/doctype/trade_in/trade_in.json` |
| Vehicle Sales | Vehicle Accessory | Main | No | `field:accessory_code` | System Manager | 8 | `autods/vehicle_sales/doctype/vehicle_accessory/vehicle_accessory.json` |
| Vehicle Sales | Vehicle Cost Ledger | Main | Yes | `naming_series:` | Accounts User, System Manager | 17 | `autods/vehicle_sales/doctype/vehicle_cost_ledger/vehicle_cost_ledger.json` |
| Vehicle Sales | Pre-Delivery Inspection Checklist | Child | No | `—` | — | 4 | `autods/vehicle_sales/doctype/pre_delivery_inspection_checklist/pre_delivery_inspection_checklist.json` |
| Vehicle Sales | Vehicle Delivery Checklist | Child | No | `—` | — | 4 | `autods/vehicle_sales/doctype/vehicle_delivery_checklist/vehicle_delivery_checklist.json` |
| Vehicle Sales | Vehicle Delivery Note | Main | Yes | `naming_series:` | Sales User, Stock User, System Manager | 77 | `autods/vehicle_sales/doctype/vehicle_delivery_note/vehicle_delivery_note.json` |
| Vehicle Sales | Vehicle Delivery Note Accessory | Child | No | `—` | — | 8 | `autods/vehicle_sales/doctype/vehicle_delivery_note_accessory/vehicle_delivery_note_accessory.json` |
| Vehicle Sales | Vehicle Edition | Main | No | `field:edition_code` | System Manager | 8 | `autods/vehicle_sales/doctype/vehicle_edition/vehicle_edition.json` |
| Vehicle Sales | Vehicle Make | Main | No | `field:code` | System Manager | 2 | `autods/vehicle_sales/doctype/vehicle_make/vehicle_make.json` |
| Vehicle Sales | Vehicle Model | Main | No | `field:code` | System Manager | 7 | `autods/vehicle_sales/doctype/vehicle_model/vehicle_model.json` |
| Vehicle Sales | Vehicle Quotation Accessories | Child | No | `—` | — | 6 | `autods/vehicle_sales/doctype/vehicle_quotation_accessories/vehicle_quotation_accessories.json` |
| Vehicle Sales | Vehicle Receiving | Main | Yes | `naming_series:` | Stock User, System Manager | 52 | `autods/vehicle_sales/doctype/vehicle_receiving/vehicle_receiving.json` |
| Vehicle Sales | Vehicle Sales Company Settings | Child | No | `—` | — | 8 | `autods/vehicle_sales/doctype/vehicle_sales_company_settings/vehicle_sales_company_settings.json` |
| Vehicle Sales | Vehicle Sales Order | Main | Yes | `naming_series:` | Sales User, System Manager | 75 | `autods/vehicle_sales/doctype/vehicle_sales_order/vehicle_sales_order.json` |
| Vehicle Sales | Vehicle Sales Order Accessory | Child | No | `—` | — | 8 | `autods/vehicle_sales/doctype/vehicle_sales_order_accessory/vehicle_sales_order_accessory.json` |
| Vehicle Sales | Vehicle Sales Quote | Main | Yes | `naming_series:` | Sales User, System Manager | 71 | `autods/vehicle_sales/doctype/vehicle_sales_quote/vehicle_sales_quote.json` |
| Vehicle Sales | Vehicle Sales Quote Accessory | Child | No | `—` | — | 8 | `autods/vehicle_sales/doctype/vehicle_sales_quote_accessory/vehicle_sales_quote_accessory.json` |
| Vehicle Sales | Vehicle Sales Settings | Single | No | `—` | Accounts Manager, System Manager | 14 | `autods/vehicle_sales/doctype/vehicle_sales_settings/vehicle_sales_settings.json` |
| Vehicle Sales | Vehicle Unit | Main | No | `field:code` | System Manager | 40 | `autods/vehicle_sales/doctype/vehicle_unit/vehicle_unit.json` |
| Vehicle Sales | Vehicle Unit Accessory | Child | No | `—` | — | 8 | `autods/vehicle_sales/doctype/vehicle_unit_accessory/vehicle_unit_accessory.json` |
| Vehicle Sales | Vehicle Variant | Main | No | `field:variant_code` | System Manager | 12 | `autods/vehicle_sales/doctype/vehicle_variant/vehicle_variant.json` |

## Identity and status options on operational documents

### Insurance Company
- status: Active / Inactive
Links: customer → Customer

### Pricing Strategy
- status: Active / Inactive

### Gate Pass
- status: Entry Only / Exit Only / Completed / Cancelled
Links: repair_order → Repair Order; customer → Customer; vehicle_unit → Vehicle Unit

### Job Card
- status: Open / Work In Progress / On Hold / Completed / Cancelled
Links: repair_order → Repair Order; customer → Customer; vehicle_unit → Vehicle Unit

### Job Card Spareparts Request
- status: Requested / Approved / Rejected / Issued / Cancelled
Links: item_code → Item

### Job Card Work Detail
- status: Pending / In Progress / Completed

### Repair Estimate
- status: Draft / Submitted / Approved / Rejected / Converted to RO
Links: customer → Customer; vehicle_unit → Vehicle Unit; company → Company; insurance_company → Customer; warranty → Customer; vehicle_warehouse → Warehouse; repair_order → Repair Order

### Repair Estimate Charges
- service_item_type: Service / Spareparts / Overhead
- bill_type: Customer / Insurance / Warranty
Links: item → Item; item_tax_template → Item Tax Template; bill_to → Customer; warehouse → Warehouse

### Repair Estimate Overhead
- bill_type: Customer / Insurance / Warranty
Links: item → Item; bill_to → Customer; item_tax_template → Item Tax Template

### Repair Estimate Service Inspection
- status: Pending / In Progress / Completed / Rejected

### Repair Estimate Services
- bill_type: Customer / Insurance / Warranty
Links: service_item → Item; bill_to → Customer; item_tax_template → Item Tax Template

### Repair Estimate Spareparts
- bill_type: Customer / Insurance / Warranty
Links: item → Item; bill_to → Customer; item_tax_template → Item Tax Template; warehouse → Warehouse

### Repair Order
- status: Draft / Submitted / Approved / Rejected / Converted to RO
Links: customer → Customer; vehicle_unit → Vehicle Unit; vehicle_warehouse → Warehouse; insurance → Customer; insurance_company → Customer; warranty → Customer; concerns → Repair Order Concerns; diagnostics → Repair Order Diagnostics; quality_inspections → Repair Order Service Inspection; charges → Repair Order Charges; company → Company; table_wlxj → RO Customer Bill

### Repair Order Charges
- service_item_type: Service / Spareparts / Overhead
- bill_type: Customer / Insurance / Warranty
Links: item → Item; bill_to → Customer; warehouse → Warehouse

### Repair Order Overhead
- bill_type: Customer / Insurance / Warranty
Links: item → Item; bill_to → Customer

### Repair Order Service Inspection
- status: Pending / In Progress / Completed / Rejected

### Repair Order Services
- bill_type: Customer / Insurance / Warranty
Links: service_item → Item; bill_to → Customer

### Repair Order Spareparts
- bill_type: Customer / Insurance / Warranty
Links: item → Item; bill_to → Customer; warehouse → Warehouse

### RO Legacy Service Row
- bill_type: Customer / Insurance / Warranty
Links: service_item → Item; bill_to → Customer

### Service Appointment
- status: Scheduled / Confirmed / In Progress / Completed / No-show / Cancelled
Links: customer → Customer; vehicle_unit → Vehicle Unit; repair_order → Repair Order

### Service Inspection
- status: Draft / Pending / In Progress / Completed / Rejected
Links: repair_order → Repair Order; inspection_items → Service Inspection Item

### Warranty Claim
- status: Draft / Submitted
Links: vehicle_unit → Vehicle Unit; repair_order → Repair Order; sales_invoice → Sales Invoice

### Customer Notice
- status: Draft / Submitted
Links: service_appointment → Service Appointment; sales_invoice → Sales Invoice
ADR-039 queues one email on submit. The address is not a field.

### Service Template Charges
- service_item_type: Service / Spareparts / Overhead
- bill_type: Customer / Insurance / Warranty
Links: item → Item; bill_to → Customer; warehouse → Warehouse

### ShopFloor Schedule
- status: Scheduled / In Progress / Completed / Cancelled
Links: repair_order → Repair Order; vehicle_unit → Vehicle Unit

### Spareparts Request
- status: Draft / Requested / Approved / Rejected / Issued / Cancelled
Links: repair_order → Repair Order; items → Spareparts Request Item

### Parts Supersession
- status: Active / Inactive
Links: original_part → Item; superseded_part → Item
ADR-094 rejects the same item on both links and a cycle of active one-way direct replacements.

### Financing
- status: Draft / Submitted
Links: vehicle_sales_order → Vehicle Sales Order; financing_institution → Financing Institution; sales_invoice → Sales Invoice

### Principal Target
- status: Draft / Submitted
Links: vehicle_make → Vehicle Make; sales_invoice → Sales Invoice
ADR-041 stores no quantity, incentive, or holdback.

### Vehicle Cost Ledger
- cost_type: Base / Freight / Landed Cost / Accessory / Installation / Adjustment / COGS / Opening
Links: vehicle_unit → Vehicle Unit; company → Company; journal_entry → Journal Entry

### Vehicle Delivery Note
- status: Draft / Delivered / Returned / Cancelled
Links: customer → Customer; sales_invoice → Sales Invoice; company → Company; vehicle_unit → Vehicle Unit; item → Item; journal_entry → Journal Entry

### Vehicle Receiving
- status: Draft / Received / Cancelled
Links: company → Company; vehicle_unit → Vehicle Unit; item → Item; warehouse → Warehouse; journal_entry → Journal Entry

### Registration
- status: Draft / Submitted
Links: vehicle_unit → Vehicle Unit; sales_invoice → Sales Invoice

### Trade In
- status: Draft / Submitted
- condition: blank / Good / Fair / Poor
- encumbered: Check
Links: vehicle_sales_order → Vehicle Sales Order; acquired_vehicle_unit → Vehicle Unit; customer → Customer; sales_invoice → Sales Invoice

### Vehicle Sales Order
- status: Draft / To Deliver and Bill / To Bill / To Deliver / Completed / Cancelled / Closed
- order_type: Sales / Fleet / Lease
Links: customer → Customer; company → Company; vehicle_unit → Vehicle Unit; item → Item

### Vehicle Sales Quote
- status: Draft / Open / Ordered / Lost / Cancelled / Expired
- order_type: Sales / Fleet / Lease
Links: party_name → Customer; company → Company; vehicle_unit → Vehicle Unit; item → Item

### Vehicle Unit
- status: Available / Reserved / Sold / In Service
Links: item → Item; warehouse → Warehouse; sales_invoice → Sales Invoice; accessories → Vehicle Unit Accessory; customer → Customer

## Naming series stored on the DocType
| DocType | Series field options |
|---|---|
| Gate Pass | GP.######### |
| Job Card | JC.######### |
| Repair Estimate | RE-.######### |
| Repair Order | GR.######### |
| Service Appointment | SA-.######### |
| Service Inspection | SI.######### |
| Warranty Claim | WC-.YYYY.- |
| Customer Notice | CN-.YYYY.- |
| ShopFloor Schedule | SFS.######### |
| Spareparts Request | SPR.######### |
| Parts Compatibility | PC.######### |
| Parts Supersession | PS.######### |
| Spareparts Settings | PS.######### |
| Registration | RG-.YYYY.- |
| Trade In | TI-.YYYY.- |
| Financing | FN-.YYYY.- |
| Principal Target | PT-.YYYY.- |
| Vehicle Cost Ledger | VCL-.YYYY.- |
| Vehicle Delivery Note | VDN-.YYYY.- |
| Vehicle Receiving | VRC-.YYYY.- |
| Vehicle Sales Order | VSO-.YYYY.- |
| Vehicle Sales Quote | VSQ-.YYYY.- |
