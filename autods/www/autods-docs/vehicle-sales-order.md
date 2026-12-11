---
title: "Vehicle Sales Order"
sitemap: 0
no_cache: 1
---

# Vehicle Sales Order

The vehicle sale. The unit is required. Delivery status and billing status are on this form. The invoice is a Sales Invoice.

Money is posted on Sales Invoice, Payment Entry, Journal Entry, Stock Entry, and the buying documents. This page does not state a price, a rate, a tax, or a balance.

## Fields

- **Naming Series** (required). Choices: VSO-.YYYY.-.
- **Customer** (required). Link to Customer.
- **Customer Name** (read only). Text.
- **Vehicle Sales Quote** (read only). Link to Vehicle Sales Quote.
- **Order Date** (required). Date.
- **Delivery Date** (required). Date.
- **Status** (read only). Choices: Draft, To Deliver and Bill, To Bill, To Deliver, Completed, Cancelled, Closed.
- **Delivery Status** (read only). Choices: Not Delivered, Delivered, Returned.
- **Billing Status** (read only). Choices: Not Billed, Partly Billed, Fully Billed.
- **Order Type**. Choices: Sales, Fleet, Lease.
- **Company** (required). Link to Company.
- **Amended From** (read only). Link to Vehicle Sales Order.
- **Vehicle Unit (VIN/Serial)** (required). Link to Vehicle Unit.
- **Item** (read only). Link to Item.
- **Item Name** (read only). Text.
- **Make** (read only). Link to Vehicle Make.
- **Model** (read only). Link to Vehicle Model.
- **Variant** (read only). Link to Vehicle Variant.
- **Edition** (read only). Link to Vehicle Edition.
- **Year Model** (read only). Whole number.
- **Color** (read only). Text.
- **Chassis Number** (read only). Text.
- **Engine Number** (read only). Text.
- **Transmission Type** (read only). Link to Transmission Type.
- **Fuel Type** (read only). Link to Fuel Type.
- **Currency** (required). Link to Currency.
- **Exchange Rate**. Number.
- **Price List**. Link to Price List.
- **Price List Currency** (read only). Link to Currency.
- **Price List Exchange Rate**. Number.
- **Vehicle Base Price** (required). Currency.
- **Accessories**. Table of [Vehicle Sales Order Accessory](/autods-docs/vehicle-sales-order-accessory).
- **Accessories Total** (read only). Currency.
- **Net Total** (read only). Currency.
- **Additional Discount %**. Number.
- **Discount Amount**. Currency.
- **Advance Paid** (read only). Currency.
- **Sales Taxes and Charges Template**. Link to Sales Taxes and Charges Template.
- **Sales Taxes and Charges**. Table of Sales Taxes and Charges.
- **Total Taxes and Charges** (read only). Currency.
- **Grand Total** (read only). Currency.
- **Grand Total in Words** (read only). Text.
- **Customer Address**. Link to Address.
- **Address** (read only). Text.
- **Contact Person**. Link to Contact.
- **Contact** (read only). Text.
- **Shipping Address**. Link to Address.
- **Shipping Address Display** (read only). Text.
- **Mobile No** (read only). Text.
- **Contact Email** (read only). Text.
- **Terms Template**. Link to Terms and Conditions.
- **Terms and Conditions**. Text.
- **Letter Head**. Link to Letter Head.
- **Print Heading**. Link to Print Heading.
- **Print Language**. Link to Language.
- **Sales Person**. Link to Sales Person.
- **Remarks**. Text.

All forms are listed on the [AutoDS documentation index](/autods-docs).
