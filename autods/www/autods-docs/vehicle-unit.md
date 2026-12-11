---
title: "Vehicle Unit"
sitemap: 0
no_cache: 1
---

# Vehicle Unit

The vehicle in stock. Plate, engine, and chassis are on this form. The quantity for the unit is this record.

Money is posted on Sales Invoice, Payment Entry, Journal Entry, Stock Entry, and the buying documents. This page does not state a price, a rate, a tax, or a balance.

## Fields

- **Code (Serial Number / VIN)**. Text.
- **Description**. Text.
- **Image** (hidden). Image file.
- **Item**. Link to Item.
- **Make**. Link to Vehicle Make.
- **Model**. Link to Vehicle Model.
- **Variant**. Link to Vehicle Variant.
- **Edition**. Link to Vehicle Edition.
- **Year Model**. Whole number.
- **Color**. Text.
- **Engine Number**. Text.
- **Chassis Number**. Text.
- **Transmission Type**. Link to Transmission Type.
- **Drive Type**. Link to Drive Type.
- **Fuel Type**. Link to Fuel Type.
- **Body Type**. Link to Body Type.
- **Purchase Date**. Date.
- **Purchase Price**. Currency.
- **Current Cost** (read only). Currency.
- **Warehouse**. Link to Warehouse.
- **Vehicle Receiving** (read only). Link to Vehicle Receiving.
- **Vehicle Delivery Note** (read only). Link to Vehicle Delivery Note.
- **Sales Invoice** (read only). Link to Sales Invoice.
- **Purchase Receipt (legacy)** (read only, hidden). Link to Purchase Receipt.
- **Delivery Note (legacy)** (read only, hidden). Link to Delivery Note.
- **Total Accessory / Config Cost** (read only). Currency.
- **Total Unit Cost (Base + Accessories)** (read only). Currency.
- **Accessories & Configurations**. Table of [Vehicle Unit Accessory](/autods-docs/vehicle-unit-accessory).
- **Status**. Choices: Available, Reserved, Sold, In Service.
- **Specifications**. Text.
- **Customer**. Link to Customer.
- **Plate No**. Text.

## Legacy stub

The AutoDS module still has a legacy Vehicle Unit file. The desk form is the Vehicle Sales record in the field list above. The legacy file is not the inventory record. Its fields are:

- **Code**. Text.
- **Description**. Text.
- **Image**. Image file.
- **Model**. Link to Vehicle Model.
- **Make**. Link to Vehicle Make.
- **Variant**. Text.
- **Year Model**. Text.
- **Transmission Type**. Link to Transmission Type.
- **Drive Type**. Link to Drive Type.
- **Fuel Type**. Link to Fuel Type.
- **Item**. Link to Item.
- **text_editor_wvug**. Text.
- **Body Type**. Link to Body Type.

All forms are listed on the [AutoDS documentation index](/autods-docs).
