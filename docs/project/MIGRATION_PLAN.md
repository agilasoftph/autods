# Migration plan

No data migration runs in this cycle. The changes are application code, workspace JSON, one permission row, three Single flags, and `modules.txt`.

## Safe on the next `bench migrate`

| Change | Effect | Rollback |
|---|---|---|
| `Sales and Pricing` added to `modules.txt` | Module Def is created. Four DocTypes sync if their JSON is valid. Existing rows are kept | Remove the module line only after those DocTypes are exported. Removing the line does not delete tables |
| Service Appointment System Manager permission | New permission row on migrate | Remove the row in the JSON and migrate |
| Report queries | No schema change | Revert the report Python |
| Billing status query | Next invoice submit or cancel recalculates with the narrower rule. Stored status is not rewritten by a patch | Revert the method. Old statuses stay until the next update |
| Workspace and sidebar | Standard workspace records update from JSON | Revert the JSON and migrate |
| `issingle` on Vehicle Sales Settings, Spareparts Settings, and Sales and Pricing Settings | Migrate marks each as a Single. `get_settings()` already loads Vehicle Sales Settings that way. If a site has more than one row, keep one on a copy before migrating | Restore the previous JSON only if the DocType was intentionally not a Single |

## Not approved

These need a written decision and a copy of the site first.

### Remove the stub Vehicle Unit

Risk: Frappe imports both folders. If the stub is deleted, the Vehicle Sales file remains the definition and columns that exist only on the stub can be dropped where the live JSON does not list them. The stub's fields (`code`, description, image, item, model, make, text variant, year, transmission, drive, fuel, body, specifications) are a subset of the live document except `variant` as Data rather than a Link. A site whose DocType was last synced from the stub would gain fields on the next migrate from the Vehicle Sales JSON. A site last synced from Vehicle Sales should not lose columns.

Procedure when approved:

1. Compare `tabDocField` for Vehicle Unit with both JSON files on a copy of the site.
2. Export Vehicle Unit, including custom fields.
3. Delete `autods/autods/doctype/vehicle_unit` only.
4. Migrate on the copy.
5. Open a unit, a quote, a repair order, and a sales invoice that link to it.

Until that procedure is signed off, both files stay. Do not add fields to the stub.

### VIN separate from chassis and from `code`

Receiving sets `code` from `chassis_number`. Splitting them requires a patch that copies `code` into the new VIN only where the business confirms they are the same. No automatic copy is authorized.

### Legacy delivery and receipt links

`migrate_vehicle_unit_links.py` counts units that still have `purchase_receipt` or `delivery_note` and logs an error. It does not copy them onto `vehicle_receiving` or `vehicle_delivery_note`, because those documents may not exist for the old names. Reports now show the legacy Delivery Note as a column. Do not delete the hidden fields.

### Repair Order legacy tables

RO Customer Bill, RO Insurance Bill, and the old service and parts child tables still have tables if a site migrated through the rename patches. Dropping them is a data-loss patch. First confirm no report or print format reads them, and copy any amount that is not already on `charges`.

### Naming series `GR`

Changing the Repair Order default series does not rename existing documents. New documents would use a new prefix only after the options and any naming-series settings change. Do that with the service numbering review, not silently.

## Production

This plan does not authorize a production migrate. Run it on a restored copy. Take a database backup first. There is no backup automation in this repository.
