# DocType dictionary

Inventory of every AutoDS DocType JSON on 9 December 2026 (Asia/Manila). Classifications are the Phase 0 recommendation. They are not a delete list.

Two files are both named Vehicle Unit. The Vehicle Sales file is canonical. The AutoDS file is a legacy stub and must not be extended. See `docs/project/DECISION_LOG.md`.

| DocType | Module | Kind | Autoname | Phase 0 class | Key links |
|---|---|---|---|---|---|
| Body Type | AutoDS | Master | `—` | RETAIN | — |
| Drive Type | AutoDS | Master | `field:code` | RETAIN | — |
| Financing Institution | AutoDS | Master | `—` | ENHANCE. Master only; not linked to a vehicle sale. | — |
| Fuel Type | AutoDS | Master | `field:code` | RETAIN | — |
| Inspection Item Category | AutoDS | Master | `—` | RETAIN | — |
| Insurance | AutoDS | Master | `—` | REFACTOR. Overlaps Insurance Company and Customer custom_is_insurance. | — |
| Repair Diagnostic | AutoDS | Master | `field:code` | RETAIN | — |
| Repair Type | AutoDS | Master | `field:code` | ENHANCE. Still carries retired body-repair and general-repair flags. | — |
| Service BOM | AutoDS | Master | `format:BOM-{vehicle_item}-{######}` | ENHANCE. Present, not wired into the Repair Order charges flow. | `vehicle_item` → Item, `service_job_item` → Item |
| Service BOM Item | AutoDS | Child table | `—` | ENHANCE | `uom` → UOM, `item_code` → Item |
| Service BOO | AutoDS | Master | `format:BOO-{vehicle_item}-{####}` | ENHANCE. Present, not wired into Job Card planning. | `vehicle_item` → Item, `service_item` → Item |
| Service BOO Item | AutoDS | Child table | `—` | ENHANCE | `technician_group` → Technician Group, `item_code` → Item |
| Service Job Card Operation | AutoDS | Child table | `—` | ENHANCE | `technician` → Employee, `item_code` → Item |
| Transmission Type | AutoDS | Master | `field:code` | RETAIN | — |
| VINCheck | AutoDS | Master | `—` | ENHANCE. Schema only; controller is empty. | — |
| Vehicle Item | AutoDS | Master | `field:code` | DEPRECATE as a parallel catalog. Vehicle sales uses Item.custom_vehicle_item. | `model` → Vehicle Model, `make` → Vehicle Make, `transmission_type` → Transmission Type, `drive_type` → Drive Type, `fuel_type` → Fuel Type, `item` → Item, `body_type` → Body Type |
| Vehicle Unit | AutoDS | Master | `field:code` | DEPRECATE after an approved migration. Legacy stub. | `model` → Vehicle Model, `make` → Vehicle Make, `transmission_type` → Transmission Type, `drive_type` → Drive Type, `fuel_type` → Fuel Type, `item` → Item, `body_type` → Body Type |
| Insurance Company | Sales and Pricing | Master | `field:company_code` | ENHANCE. Not the Customer used by Repair Order insurance. | `customer` → Customer, `payment_terms` → Payment Terms Template |
| Insurance Types Offered | Sales and Pricing | Child table | `—` | ENHANCE | — |
| Pricing Strategy | Sales and Pricing | Master | `field:strategy_code` | ENHANCE. Not applied by Vehicle Sales Quote. | — |
| Sales and Pricing Settings | Sales and Pricing | Single | `—` | ENHANCE. Names series for documents that do not exist yet. | `default_price_list` → Price List, `default_currency` → Currency, `default_insurance_company` → Insurance Company |
| Concern Category | Service | Master | `field:code` | RETAIN | `service_type` → Service Type |
| Default Service Inspection | Service | Child table | `—` | RETAIN | `quality_inspection_template` → Service Inspection Template |
| Default Service Inspection Template | Service | Child table | `—` | RETAIN | `service_inspection_template` → Service Inspection Template |
| Employee Service Skill | Service | Master | `hash` | ENHANCE. Skill is free text, not a link to Technician Skill. | `employee` → Employee |
| Gate Pass | Service | Master | `naming_series:` | RETAIN | `repair_order` → Repair Order, `job_card` → Job Card, `customer` → Customer, `vehicle_unit` → Vehicle Unit, `entry_guard` → Employee, `exit_guard` → Employee |
| Inspection Item | Service | Master | `field:code` | RETAIN | — |
| Job Card | Service | Submittable | `naming_series:` | ENHANCE. Material Request is inserted as draft. | `repair_order` → Repair Order, `customer` → Customer, `vehicle_unit` → Vehicle Unit, `work_area` → Work Area, `technician` → Employee, `technician_skills_group` → Technician Skills Group, `repair_type` → Repair Type |
| Job Card Spareparts Request | Service | Child table | `—` | RETAIN | `item_code` → Item, `uom` → UOM, `requested_by` → Employee, `stock_entry` → Stock Entry, `material_request` → Material Request, `approved_by` → Employee |
| Job Card Work Detail | Service | Child table | `—` | RETAIN | — |
| RO Customer Bill | Service | Child table | `—` | DEPRECATE. Invoice source is Repair Order Charges. | `item` → Item, `uom` → UOM, `currency` → Currency |
| RO Insurance Bill | Service | Child table | `—` | DEPRECATE. Invoice source is Repair Order Charges. | `item` → Item, `uom` → UOM, `currency` → Currency, `item_tax_template` → Item Tax Template |
| RO Legacy Service Row | Service | Child table | `—` | DEPRECATE | `service_item` → Item, `uom` → UOM, `currency` → Currency, `bill_to` → Customer |
| Repair Concern | Service | Master | `—` | RETAIN | `diagnostic` → Repair Diagnostic |
| Repair Concern Order Type | Service | Child table | `—` | RETAIN | `service_type` → Service Type |
| Repair Estimate | Service | Submittable | `naming_series:` | RETAIN | `customer` → Customer, `vehicle_unit` → Vehicle Unit, `repair_type` → Repair Type, `company` → Company, `currency` → Currency, `tax_category` → Tax Category, `taxes_and_charges` → Sales Taxes and Charges Template, `service_type` → Service Type |
| Repair Estimate Charges | Service | Child table | `—` | RETAIN | `item` → Item, `service_type` → Service Type, `uom` → UOM, `item_tax_template` → Item Tax Template, `bill_to` → Customer, `warehouse` → Warehouse, `service_template` → Service Template |
| Repair Estimate Concerns | Service | Child table | `—` | RETAIN | `concern_category` → Concern Category, `concern` → Repair Concern |
| Repair Estimate Diagnostics | Service | Child table | `—` | RETAIN | `concern` → Repair Concern, `diagnostic` → Repair Diagnostic |
| Repair Estimate Overhead | Service | Child table | `—` | DEPRECATE. Replaced by the charges table. | `item` → Item, `uom` → UOM, `bill_to` → Customer, `item_tax_template` → Item Tax Template, `service_template` → Service Template |
| Repair Estimate Photos | Service | Child table | `—` | RETAIN | `taken_by` → Employee |
| Repair Estimate Service Inspection | Service | Child table | `—` | RETAIN | `quality_inspection` → Service Inspection, `inspected_by` → Employee |
| Repair Estimate Services | Service | Child table | `—` | DEPRECATE. Replaced by the charges table. | `service_item` → Item, `service_type` → Service Type, `bill_to` → Customer, `item_tax_template` → Item Tax Template, `service_template` → Service Template |
| Repair Estimate Spareparts | Service | Child table | `—` | DEPRECATE. Replaced by the charges table. | `item` → Item, `uom` → UOM, `bill_to` → Customer, `item_tax_template` → Item Tax Template, `service_template` → Service Template, `warehouse` → Warehouse |
| Repair Order | Service | Submittable | `naming_series:` | ENHANCE. Status options still include Converted to RO. | `service_type` → Service Type, `repair_type` → Repair Type, `service_advisor` → Employee, `customer` → Customer, `vehicle_unit` → Vehicle Unit, `vehicle_make` → Vehicle Make, `vehicle_model` → Vehicle Model, `vehicle_variant` → Vehicle Variant |
| Repair Order Charges | Service | Child table | `—` | RETAIN | `item` → Item, `service_type` → Service Type, `uom` → UOM, `bill_to` → Customer, `warehouse` → Warehouse, `service_template` → Service Template |
| Repair Order Concerns | Service | Child table | `—` | RETAIN | `concern_category` → Concern Category, `concern` → Repair Concern |
| Repair Order Diagnostics | Service | Child table | `—` | RETAIN | `concern` → Repair Concern, `diagnostic` → Repair Diagnostic |
| Repair Order Overhead | Service | Child table | `—` | DEPRECATE. Replaced by the charges table. | `item` → Item, `uom` → UOM, `service_template` → Service Template, `bill_to` → Customer |
| Repair Order Photos | Service | Child table | `—` | RETAIN | `taken_by` → Employee |
| Repair Order Service Inspection | Service | Child table | `—` | RETAIN | `quality_inspection` → Service Inspection, `inspected_by` → Employee |
| Repair Order Services | Service | Child table | `—` | DEPRECATE. Replaced by the charges table. | `service_item` → Item, `service_type` → Service Type, `service_template` → Service Template, `bill_to` → Customer |
| Repair Order Spareparts | Service | Child table | `—` | DEPRECATE. Replaced by the charges table. | `item` → Item, `uom` → UOM, `service_template` → Service Template, `bill_to` → Customer, `warehouse` → Warehouse |
| Service Appointment | Service | Submittable | `naming_series:` | RETAIN | `service_advisor` → Employee, `customer` → Customer, `vehicle_unit` → Vehicle Unit, `service_type` → Service Type, `repair_type` → Repair Type, `repair_estimate` → Repair Estimate, `repair_order` → Repair Order |
| Service Inspection | Service | Master | `naming_series:` | RETAIN | `repair_order` → Repair Order, `inspected_by` → Employee, `service_inspection_template` → Service Inspection Template |
| Service Inspection Item | Service | Child table | `—` | RETAIN | `item_code` → Inspection Item, `uom` → UOM |
| Service Inspection Template | Service | Master | `field:template_name` | RETAIN | — |
| Service Inspection Template Item | Service | Child table | `—` | RETAIN | `item_code` → Inspection Item, `uom` → UOM |
| Service Settings | Service | Single | `—` | ENHANCE | `default_warehouse` → Warehouse, `default_price_list` → Price List, `default_cost_center` → Cost Center, `default_service_level_agreement` → Service Level Agreement, `planning_default_work_area` → Work Area, `planning_default_technician_skills_group` → Technician Skills Group, `insurance_participation_item` → Item, `insurance_depreciation_item` → Item |
| Service Template | Service | Master | `field:template_name` | RETAIN | `vehicle_make` → Vehicle Make, `vehicle_model` → Vehicle Model, `vehicle_variant` → Vehicle Variant, `vehicle_edition` → Vehicle Edition, `vehicle_transmission_type` → Transmission Type, `vehicle_drive_type` → Drive Type, `vehicle_fuel_type` → Fuel Type, `vehicle_body_type` → Body Type |
| Service Template Charges | Service | Child table | `—` | RETAIN | `item` → Item, `service_type` → Service Type, `uom` → UOM, `bill_to` → Customer, `warehouse` → Warehouse |
| Service Template Service Inspections | Service | Child table | `—` | RETAIN | `service_inspection_template` → Service Inspection Template |
| Service Type | Service | Master | `field:code` | RETAIN | `default_work_area` → Work Area, `default_technician_skills_group` → Technician Skills Group |
| ShopFloor Schedule | Service | Submittable | `naming_series:` | RETAIN | `work_area` → Work Area, `job_card` → Job Card, `repair_order` → Repair Order, `vehicle_unit` → Vehicle Unit, `technician` → Employee |
| Spareparts Request | Service | Master | `naming_series:` | ENHANCE. Sets Material Request.spareparts_request, which no patch creates. | `job_card` → Job Card, `repair_order` → Repair Order, `requested_by` → Employee, `approved_by` → Employee |
| Spareparts Request Item | Service | Child table | `—` | ENHANCE | `item_code` → Item, `uom` → UOM, `warehouse` → Warehouse |
| Technician Group | Service | Master | `field:code` | RETAIN | — |
| Technician Skill | Service | Child table | `—` | RETAIN | — |
| Technician Skills Group | Service | Master | `field:skill_group_name` | RETAIN | — |
| Work Area | Service | Master | `field:work_area_name` | RETAIN | — |
| Parts Compatibility | Spareparts | Master | `naming_series:` | RETAIN | `part` → Item, `vehicle_make` → Vehicle Make, `vehicle_model` → Vehicle Model, `vehicle_variant` → Vehicle Variant, `transmission_type` → Transmission Type |
| Parts Supersession | Spareparts | Master | `naming_series:` | ENHANCE. Save rejects a self-replacement and a directed cycle (ADR-094). | `original_part` → Item, `superseded_part` → Item |
| Spareparts Settings | Spareparts | Single | `—` | RETAIN | `default_spareparts_warehouse` → Warehouse, `default_spareparts_cost_center` → Cost Center, `default_spareparts_income_account` → Account, `default_spareparts_expense_account` → Account |
| Compatible Vehicle Models | Vehicle Sales | Child table | `—` | RETAIN | `vehicle_make` → Vehicle Make, `vehicle_model` → Vehicle Model, `vehicle_variant` → Vehicle Variant |
| Delivery Checklist Item | Vehicle Sales | Master | `field:code` | RETAIN | — |
| Edition Features | Vehicle Sales | Child table | `—` | RETAIN | — |
| Vehicle Accessory | Vehicle Sales | Master | `field:accessory_code` | RETAIN | `item` → Item |
| Vehicle Cost Ledger | Vehicle Sales | Submittable | `naming_series:` | ENHANCE. Automotive subledger; not an ERPNext Landed Cost Voucher. | `vehicle_unit` → Vehicle Unit, `company` → Company, `account` → Account, `cost_center` → Cost Center, `journal_entry` → Journal Entry, `amended_from` → Vehicle Cost Ledger |
| Vehicle Delivery Checklist | Vehicle Sales | Child table | `—` | RETAIN | `checklist_item` → Delivery Checklist Item |
| Vehicle Delivery Note | Vehicle Sales | Submittable | `naming_series:` | ENHANCE. Cancel returns the unit to Reserved unconditionally. | `customer` → Customer, `vehicle_sales_order` → Vehicle Sales Order, `sales_invoice` → Sales Invoice, `company` → Company, `amended_from` → Vehicle Delivery Note, `vehicle_unit` → Vehicle Unit, `item` → Item, `make` → Vehicle Make |
| Vehicle Delivery Note Accessory | Vehicle Sales | Child table | `—` | RETAIN | `accessory` → Vehicle Accessory, `item` → Item |
| Vehicle Edition | Vehicle Sales | Master | `field:edition_code` | RETAIN | `variant` → Vehicle Variant |
| Vehicle Make | Vehicle Sales | Master | `field:code` | RETAIN | — |
| Vehicle Model | Vehicle Sales | Master | `field:code` | ENHANCE. fuel_type is a Select and also a Link elsewhere. | `make` → Vehicle Make |
| Vehicle Quotation Accessories | Vehicle Sales | Child table | `—` | DEPRECATE. No parent field references this child table. | `accessory` → Vehicle Accessory, `item` → Item |
| Vehicle Receiving | Vehicle Sales | Submittable | `naming_series:` | ENHANCE. Landed cost is a field, not a Landed Cost Voucher. | `supplier` → Supplier, `purchase_order` → Purchase Order, `company` → Company, `vehicle_unit` → Vehicle Unit, `item` → Item, `make` → Vehicle Make, `model` → Vehicle Model, `variant` → Vehicle Variant |
| Vehicle Sales Company Settings | Vehicle Sales | Child table | `—` | RETAIN | `company` → Company, `default_vehicle_warehouse` → Warehouse, `default_cost_center` → Cost Center, `default_vehicle_inventory_account` → Account, `default_cogs_account` → Account, `default_stock_received_but_not_billed` → Account, `default_supplier_account` → Account |
| Vehicle Sales Order | Vehicle Sales | Submittable | `naming_series:` | ENHANCE | `customer` → Customer, `vehicle_sales_quote` → Vehicle Sales Quote, `company` → Company, `amended_from` → Vehicle Sales Order, `vehicle_unit` → Vehicle Unit, `item` → Item, `make` → Vehicle Make, `model` → Vehicle Model |
| Vehicle Sales Order Accessory | Vehicle Sales | Child table | `—` | RETAIN | `accessory` → Vehicle Accessory, `item` → Item |
| Vehicle Sales Quote | Vehicle Sales | Submittable | `naming_series:` | ENHANCE. A quote saves with no unit. `allocation_status` is Unallocated until a unit is set. | `party_name` → Customer, `company` → Company, `amended_from` → Vehicle Sales Quote, `vehicle_unit` → Vehicle Unit, `item` → Item, `make` → Vehicle Make, `model` → Vehicle Model, `variant` → Vehicle Variant |
| Vehicle Sales Quote Accessory | Vehicle Sales | Child table | `—` | RETAIN | `accessory` → Vehicle Accessory, `item` → Item |
| Vehicle Sales Settings | Vehicle Sales | Single | `—` | RETAIN | — |
| Vehicle Unit | Vehicle Sales | Master | `field:code` | RETAIN. Canonical vehicle identity. | `item` → Item, `make` → Vehicle Make, `model` → Vehicle Model, `variant` → Vehicle Variant, `edition` → Vehicle Edition, `transmission_type` → Transmission Type, `drive_type` → Drive Type, `fuel_type` → Fuel Type |
| Vehicle Unit Accessory | Vehicle Sales | Child table | `—` | RETAIN | `accessory` → Vehicle Accessory, `item` → Item |
| Vehicle Variant | Vehicle Sales | Master | `field:variant_code` | RETAIN | `model` → Vehicle Model, `transmission_type` → Transmission Type, `drive_type` → Drive Type, `fuel_type` → Fuel Type, `body_type` → Body Type |

Paths are omitted from the table so it stays readable. Each DocType lives at `autods/<module_folder>/doctype/<scrubbed_name>/`. The duplicate Vehicle Unit paths are `autods/vehicle_sales/doctype/vehicle_unit/` and `autods/autods/doctype/vehicle_unit/`.

