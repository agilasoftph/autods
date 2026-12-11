---
title: "VIN Decode"
sitemap: 0
no_cache: 1
---

# VIN Decode

Records a decode for one Vehicle Unit.

The controller writes the make, the model, and the year as text. The unit code stays the chassis. VINCheck stays unchanged.

## Prerequisites

- [Vehicle Unit](/autods-docs/vehicle-unit)

## How to create VIN Decode

1. Open the VIN Decode list.
2. Add VIN Decode.
3. Fill the form.
4. Save.
5. Submit.

Series is required. It is VIN-.YYYY.-.

Vehicle Unit is required. The unit this decode belongs to. Plate, chassis, engine, and the unit code stay on the unit.

Make is read only. The controller writes the make stored on the unit. A blank make stays blank.

Model is read only. The controller writes the model stored on the unit. A blank model stays blank.

Year is read only. The controller writes the year stored on the unit. A missing year stays blank.

Status is read only. It is Draft, then Submitted.

## Related

- [AutoDS documentation index](/autods-docs)
