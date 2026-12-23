# Module specifications

Evidence from the repository plus the target boundary. A section that says “target” is not implemented. DocType paths are the JSON that exists today.

Frappe module names are AutoDS, Vehicle Sales, Service, Spareparts, Sales and Pricing, and Principal Management.

## CRM — customer relationship

**Home:** ERPNext CRM, extended by `autods/crm/` and `autods/public/js/lead.js`, `opportunity.js`, `customer.js`, `prospect.js`.

**Evidence:** `make_opportunity` is the whitelisted override. Gravatar URLs are cleared on Lead and CRM Lead. Quote mappers exist on Vehicle Sales Quote: `make_from_opportunity`, `make_from_lead`, `make_from_prospect`, `make_from_customer`. The Lead form opens Vehicle Sales Quote. Vehicle Sales lists Lead. AutoDS has no Vehicle Lead DocType (ADR-160).

**Target:** Assignment, test drive, and campaign stay future records. They reference Opportunity and Vehicle Unit. They are not built. No DocType for them was found.

**Class:** ENHANCE.

## VSL — vehicle sales

**Home:** Frappe module Vehicle Sales.

**Evidence:** Vehicle Sales Quote (`VSQ-.YYYY.-`), Vehicle Sales Order (`VSO-.YYYY.-`), Vehicle Delivery Note (`VDN-.YYYY.-`), child accessory tables, Vehicle Delivery Checklist, Delivery Checklist Item. Quote and order require `vehicle_unit`. Order type Select: Sales, Fleet, Lease. Salesperson links to Sales Person. Taxes use Sales Taxes and Charges Template and the child table Sales Taxes and Charges.

**Behavior in controllers:** Order submit reserves Available → Reserved. Delivery submit sets Sold. Billing status is recomputed from Sales Invoice.`vehicle_sales_order`.

**Target, not built:** Quote saved with no unit. Discount approval. Commission. A profit report is described as a future script report over Sales Invoice and Vehicle Cost Ledger, and it does not exist as a report JSON today. Existing sales reports are Vehicle Sales Summary, Vehicle Sales Trend, and Vehicle Sales by Make Model.

**Built slice (ADR-034, ADR-037, ADR-044):** Registration in Vehicle Sales. Fields are `vehicle_unit` (required; status must be Sold), `filing_date` (optional Date), `filed_by` (optional link to User), `receipt_number` (optional), `certificate_number` (optional), `sales_invoice` (optional link; no amount on the registration), and `status` Draft then Submitted. Series `RG-.YYYY.-`. filing_date, filed_by (User), receipt_number, and certificate_number are already optional. The registration does not copy the unit and does not post a ledger. The fee is not a column. LTO, OR, and CR are not labels, not links, and not statuses.

Paper release is `paper_release_date` on Registration. `financing` and `vehicle_delivery_note` are links on Registration. The fee line stays on the Sales Invoice. ADR-155 adds optional `temporary_authority`, `security_interest` (link to Financing), and `compulsory_cover` (link to Insurance Company). LTO, OR, and CR stay off the labels. Customer stays off the document.

**Class:** ENHANCE.

## VIN — vehicle inventory

**Home:** Vehicle Unit in Vehicle Sales.

**Evidence:** Fields include code (unique), item, make, model, variant, edition, year, color, engine, chassis, plate, warehouse, status, customer, purchase price, current cost, receiving and delivery links, legacy `purchase_receipt` and `delivery_note` links, accessories. Reports include Available Vehicle Units, Reserved Vehicle Units, Vehicle Inventory by Status, Vehicle Inventory Cost, Inventory Value by Warehouse, Vehicle Units Summary, Vehicle Units In Service.

**Duplicate:** `autods/autods/doctype/vehicle_unit` has fewer fields and a `pass` controller. Both modules are installed, so migrate sees both names.

**Target:** One DocType. Warehouse is the location. Stock quantity for the vehicle Item stays off. Splitting VIN from `code` is an approved migration, not a silent rename.

**Class:** RETAIN the sales DocType. DEPRECATE the stub.

## VPR — vehicle procurement

**Home:** Vehicle Receiving, plus Purchase Order custom fields from `autods/vehicle_sales/setup.py`.

**Evidence:** Receiving requires supplier, item, chassis, base cost. Freight and other landed cost roll into `total_cost`. Optional Journal Entry uses accounts from Vehicle Sales Company Settings. `make_vehicle_receiving_from_purchase_order` is whitelisted. Purchase Receipt is rejected for vehicle items while the block flag is on.

**Target:** Document the single inventory debit before any change to `auto_post_je`. Purchase Invoice matching is unspecified in code and stays unspecified until finance writes the posting case.

**Class:** ENHANCE.

## SVC — service and workshop

**Home:** Frappe module Service.

**Evidence:** Service Appointment, Repair Estimate, Repair Order, Job Card, Gate Pass, ShopFloor Schedule, Service Inspection, Service Template, Work Area, Technician Group, Technician Skills Group, Employee Service Skill. Workshop parts demand is a Material Request. Planning code is `autods/service/job_card_planning.py`. Schedule conflict checks are `autods/service/vehicle_schedule_utils.py`. Settings single holds planning windows, default warehouse, and insurance fee items.

**Target:** Align Repair Order status options with the reports, or align the reports with the options, after one approved list. Keep approval on the server. Submit or explicitly document the draft Material Request. Quality inspection records that exist (Service Inspection) stay the inspection document.

**Class:** ENHANCE.

## PRT — parts

**Home:** Frappe module Spareparts, plus ERPNext stock.

**Evidence:** Parts Compatibility (part, make, model, variant, transmission, year from/to, applies-to-all, active). Parts Supersession. Reports such as Parts Compatibility List, Compatible Parts by Model, Open Orders Parts Demand, Parts Supersession List, Top Parts by Usage. Counter-sale links on the workspace point at Quotation, Sales Order, Delivery Note, and Sales Invoice.

**Target:** Kits, min, and max are ERPNext Item reorder and product bundle features first. A new DocType is justified only when those do not cover the dealer case. That case is not specified here as a built design.

**Class:** RETAIN compatibility. ENHANCE supersession (master validation only; ADR-094).

## WTY — warranty and recall

**Home:** Intended inside Service, using Customer.`custom_is_warranty` and charge `bill_type` Warranty.

**Evidence:** Repair Order header field `warranty` links to Customer. `make_sales_invoice` can build a warranty payer invoice from charges. VINCheck (`autods/autods/doctype/vincheck`) stores a notice message and has no recall campaign parent.

**Built slice (ADR-031, ADR-114):** Warranty Claim in Service. Fields are `vehicle_unit` (required, unit status Sold), `repair_order` (required, same unit), `sales_invoice` (optional link; no amount on the claim), and `status` Draft then Submitted. Series `WC-.YYYY.-`. The claim does not post a ledger. Warranty billing is still the Repair Order Sales Invoice. ADR-114 shows Repair Order `principal_decision` and company on the claim, and stores `remote_name` and `last_synced_on` after sync.

Failure date, coverage, campaign, failed-part return, and principal decision live on Repair Order (`failure_date`, `coverage`, `campaign`, `failed_part_return`, `principal_decision`). Partial adds no amount. ADR-114 lets a submitted recall open or create a Repair Order. VINCheck stays a shell.

**Class:** ENHANCE the slice. CREATE the rest when those fields are decided.

## FNI — finance and insurance

**Home:** Sales and Pricing, plus the AutoDS shells.

**Evidence:**

| DocType | Path | Used by the sale or the repair? |
|---|---|---|
| Insurance Company | `autods/sales_and_pricing/doctype/insurance_company` | No controller linkage to Vehicle Sales Quote or Repair Order was found. It has its own Customer link. |
| Pricing Strategy | `autods/sales_and_pricing/doctype/pricing_strategy` | Table options `Pricing Rule`. Not called by the quote controller. |
| Insurance | `autods/autods/doctype/insurance` | Code and name only. |
| Financing Institution | `autods/autods/doctype/financing_institution` | Code and name only. |

Repair Order `insurance_company` is a Link to Customer, not to Insurance Company.

**Built slice (ADR-033, ADR-036, ADR-043):** Financing in Vehicle Sales. Fields are `vehicle_sales_order` (required; the order must name a Vehicle Unit, and that unit is not copied), `financing_institution` (required link to the code-and-name lender master), `decision` (optional Select: blank, Approval, Condition, or Decline; it is not document status), `policy` (optional link to Insurance), `sales_invoice` (optional link; no amount on the record), and `status` Draft then Submitted. Series `FN-.YYYY.-`. The record does not post a ledger. There is no second invoice link, no amortization table, and no term, rate, or installment amount. Down payment, proceeds, amortization, premium, and an ERPNext loan tool stay off the document. ADR-155 adds optional `security_interest`. There is no second invoice. Document status stays Draft, then Submitted. Financing Institution stays code and name.

**Class:** ENHANCE the slice. REFACTOR the shells.

## UVC — used vehicle and trade-in

**Home:** Intended on Vehicle Unit, inside Vehicle Sales.

**Evidence:** Vehicle Unit already has purchase date, purchase price, and status.

**Built slice (ADR-032, ADR-035):** Trade In in Vehicle Sales. Fields are `vehicle_sales_order` (required; the order names the unit being sold), `acquired_vehicle_unit` (required; a different Vehicle Unit), `odometer` (optional whole number, zero or more), `condition` (optional Good, Fair, or Poor), `encumbered` (check; the incoming registration carries a security interest), `sales_invoice` (optional link; no amount on the trade-in), and `status` Draft then Submitted. Series `TI-.YYYY.-`. The trade-in does not create the unit and does not post a ledger. The allowance is not a column. It stays on the Sales Invoice.

Incoming registration is `incoming_registration` on Trade In. The transfer document is `transfer_document` on Trade In. Customer is the optional `customer` link on Trade In (ADR-154). Blank stays blank. Journal Entry is the optional `journal_entry` link on Trade In (ADR-157). The desk types that Journal Entry. Blank stays blank. The trade-in stores no allowance amount.

**Class:** ENHANCE the slice. CREATE the rest when those fields are decided.

## OEM — principal

**Home:** Vehicle Make (`autods/vehicle_sales/doctype/vehicle_make`), autoname `field:code`. Principal Target is a Vehicle Sales document.

**Evidence:** Make is linked from the unit, the quote, the order, the delivery, and parts compatibility.

**Built slice (ADR-041, ADR-042):** Principal Target links a Vehicle Make, an optional `quantity`, and an optional Sales Invoice. `quantity` is an optional Int, zero or more when set, blank allowed. Status is Draft then Submitted. Series `PT-.YYYY.-`. There is a quantity column. Incentive and holdback stay on the Sales Invoice. The invoice is the only money link. Vehicle Make stays the brand key.

**Built slice (ADR-060):** Principal Management is the desk module. The desktop icon opens its sidebar and its 12-column workspace. The shortcuts and the card link Vehicle Make and Principal Target. Those DocTypes stay in Vehicle Sales. No new DocType. No amount. No dock button.

**Built slice (ADR-110):** Principal Settings is a Single. Brand is the desk icon name. The existing icon record stays Principal Management.

**Built slice (ADR-114):** Principal Management holds Principal Connection, Principal Order, Principal Advisory, Principal Coverage Rule, Principal Catalog Row, and Principal Sync Log. Connect uses HTTPS token auth. Auto-sync posts a submitted Warranty Claim and Principal Order, and pulls advisories, coverage, catalog rows, and Draft Principal Target quantity. Catalog Accept writes the existing master. Rates stay on Purchase Order. Warranty Claim stays in Service.

**Built slice (ADR-117):** Principal Settings stores Site Identifier and Dealer Code. Site Identifier is the dealer hostname stored on the principal Network Dealer, for example `dealer.example`. The dealer site publishes `get_export` and posts delivery and claim webhooks to a separate AutoDS Principal site. The principal writes a decision or a Draft Principal Target quantity through `receive`. Connect logs in, pings the Principal app, and does not require a Company record on that Principal site.

**Built slice (ADR-118):** Warranty Claim submit posts that webhook. Hourly Auto Sync posts the current export. `get_export` may return empty lists.

**Class:** ENHANCE the slice. RETAIN the make master.

## CEX — customer experience

**Home:** Customer Notice in Service. Static file `autods/public/customer_portal.html` stays unwired.

**Evidence:** The file is a self-contained page (title CElectro). Hooks do not register a website route for it. Service Appointment is the scheduling document inside the desk.

**Built slice (ADR-038, ADR-039, ADR-040):** Customer Notice in Service. Fields are `service_appointment` and `sales_invoice`. Exactly one is set. The customer stays on that document. `status` is Draft then Submitted. Series `CN-.YYYY.-`. Submit queues one email to `Customer.email_id`. The address is not a field. `/customer-notice` lists the ADR-039 sentence for a Portal User. The notice does not post a ledger. `user_data_fields` stays the commented template. `customer_portal.html` stays unwired.

No new module, so no new desktop icon or workspace. Customer Notice stays off the workspace JSON. Principal Target quantity is an optional Int, zero or more when set, blank allowed (ADR-042). Incentive and holdback stay on the Sales Invoice.

**Class:** ENHANCE the slice. The mock file stays until a human decides to remove it.

## ADM — administration

**Home:** Settings singles and `autods/vehicle_sales/setup.py`.

**Evidence:**

| Single | `issingle` | Notable fields |
|---|---|---|
| Vehicle Sales Settings | 1 | Series defaults, `block_vehicle_items_in_standard_flow`, `auto_post_je`, `auto_create_vehicle_unit`, company settings table |
| Service Settings | 1 | Warehouse, price list, planning window, insurance fee items |
| Spareparts Settings | 1 | Settings JSON, System Manager |
| Sales and Pricing Settings | 1 | Settings JSON, System Manager |

Numbering series are also stored on each transaction DocType. Accounting dimension patches add Vehicle Unit and Repair Order for reporting. No Branch field was found on the vehicle transactions.

**Target:** ERPNext Branch, approval thresholds, and a role fixture for Service User and Service Manager, each as its own approved change. Privacy fields are declared in hooks only after the field list is approved.

**Class:** ENHANCE.
