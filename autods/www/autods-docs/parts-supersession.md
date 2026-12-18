---
title: "Parts Supersession"
base_template: "autods/templates/autods_docs.html"
add_breadcrumbs: 1
sitemap: 0
no_cache: 1
---

# Parts Supersession

**Parts Supersession records which part replaces another.**

The two parts have to be different items. The quantity on hand stays on the Item.

## Prerequisites

Create these records first.

- Item

## How to create Parts Supersession

Add the record, then save it.

1. Open the Parts Supersession list.
2. Add Parts Supersession.
3. Fill the form.
4. Save.

## Fields

Naming Series is PS.#########.

Original Part is required. It names Item.

Superseded Part is required. It names Item.

Supersession Type is Direct Replacement, Upgrade, Downgrade, and Alternative.

Effective Date is filled on this form.

End Date is filled on this form.

Is Two-Way is a tick on this form.

Status is Active and Inactive.

Supersession Reason is filled on this form.

Compatibility Notes is filled on this form.

## Checks

Original Part and Superseded Part are both required.

Original Part and Superseded Part must be different items. A part cannot replace itself.

An Active Direct Replacement that is not Two-Way cannot close a cycle. The chain has to end on a part that does not lead back to the original part.

Upgrade, Downgrade, and Alternative are saved without that chain check. A Two-Way record is saved without that chain check. An Inactive record is saved without that chain check.

## Related

Other pages for this form.

- [AutoDS documentation index](/autods-docs)
