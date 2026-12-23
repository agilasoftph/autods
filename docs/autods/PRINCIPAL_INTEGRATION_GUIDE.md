# Principal Integration Guide

This guide explains how to configure the integration between an AutoDS dealer site and an AutoDS Principal site for secure, reliable data exchange.

## Architecture Overview

The integration follows a hub-and-spoke model:

```
┌─────────────────────┐         HTTPS/Token Auth         ┌─────────────────────────┐
│   Dealer Site       │  ─────────────────────────────▶  │   Principal Site        │
│   (AutoDS app)      │                                  │   (AutoDS Principal)    │
│                     │  ◀─────────────────────────────  │                         │
│ - Vehicle Sales     │       Decisions & Targets        │ - Network Dealers       │
│ - Workshop          │                                  │ - Warranty Decisions    │
│ - Warranty Claims   │                                  │ - Target Quantities     │
└─────────────────────┘                                  └─────────────────────────┘
```

**Data Flow:**
1. **Outbound (Dealer → Principal):** Deliveries and warranty claims are exported
2. **Inbound (Principal → Dealer):** Decisions and target quantities are received

## Prerequisites

### Dealer Site Requirements
- Frappe v16 with ERPNext v16
- AutoDS app installed
- System Manager access

### Principal Site Requirements
- Frappe v16 with ERPNext v16
- AutoDS Principal app installed
- API credentials generated

## Step-by-Step Configuration

### Step 1: Configure the Principal Site

1. **Install AutoDS Principal app**
   ```bash
   bench get-app /path/to/autods_principal
   bench --site principal.example install-app autods_principal
   ```

2. **Create API User**
   - Go to User List → Add User
   - Set User Type: "System User"
   - Enable API Access
   - Assign "System Manager" role (or create a dedicated API role)
   - Generate API Key and API Secret
   - Save these credentials securely

3. **Configure Company**
   - Ensure the Company record exists on the principal site
   - Note the exact Company name (case-sensitive)

### Step 2: Configure the Dealer Site

1. **Install AutoDS app**
   ```bash
   bench get-app /path/to/autods
   bench --site dealer.example install-app autods
   ```

2. **Configure Principal Settings**
   - Go to Principal Settings (search "Principal Settings")
   - Set **Brand**: The desk icon name (e.g., "Toyota")
   - Set **Site Identifier**: Your dealer site's unique name (e.g., "north.dealer.example")
   - Set **Dealer Code**: Your dealer code as known by the principal (e.g., "D-001")
   - Check **Auto Sync** to enable automatic synchronization

3. **Add Principal Connection**
   In Principal Settings, add a connection row:

   | Field | Description | Example |
   |-------|-------------|---------|
   | Company | Your local company | "Dealer North Corp" |
   | Vehicle Make | The brand this connection handles | "TOY" (Vehicle Make code) |
   | Supplier | The principal's supplier record | "Toyota Philippines" |
   | Remote URL | Principal site HTTPS URL | "https://principal.example" |
   | Remote Company | Company name on principal site | "Principal Corp" |
   | API Key | From principal API user | (paste key) |
   | API Secret | From principal API user | (paste secret) |
   | Remote Claim DocType | Leave blank for webhook | "" |
   | Remote Order DocType | For Principal Order sync | "Principal Order" |
   | Remote Advisory DocType | For pulling advisories | "Advisory" |
   | Enabled | Check to activate | ☑ |

4. **Test Connection**
   - Click **Connect** button
   - Verify "Connected." message appears
   - Check **Last Connect Ok** shows ☑

### Step 3: Verify Integration

1. **Check Principal Sync Log**
   - Go to Principal Sync Log list
   - Verify Connect direction shows "Success"
   - No secrets should appear in messages

2. **Test Export (Manual)**
   Run from bench console:
   ```python
   from autods.principal_management.principal_export import build_export
   payload = build_export()
   print(payload)
   ```

3. **Test Inbound (From Principal)**
   The principal site can call:
   ```
   POST /api/method/autods.principal_management.principal_inbound.receive
   {
       "kind": "decision",
       "dealer_document_reference": "WC-00001",
       "decision": "Accepted"
   }
   ```

## API Reference

### Dealer Site Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `autods.principal_management.principal_export.get_export` | GET | Returns current deliveries and claims |
| `autods.principal_management.principal_inbound.receive` | POST | Receives decisions and targets |
| `autods.principal_management.principal_sync.connect` | POST | Tests connection (System Manager) |

### Principal Site Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `autods_principal.principal.integration.ping` | GET | Connection validation |
| `autods_principal.principal.integration.receive_export` | POST | Receives dealer exports |

### Export Payload Structure

```json
{
    "site_identifier": "north.dealer.example",
    "dealer": "D-001",
    "deliveries": [
        {
            "name": "VDN-00001",
            "docstatus": 1,
            "posting_date": "2026-01-15",
            "chassis_number": "CHS123ABC456",
            "vehicle_unit": "CHS123ABC456",
            "make": "TOY"
        }
    ],
    "claims": [
        {
            "name": "WC-00001",
            "docstatus": 1,
            "repair_order": "RO-00001",
            "vehicle_unit": "CHS123ABC456",
            "vehicle_chassis_number": "CHS123ABC456",
            "failure_date": "2026-01-10",
            "odometer": "50000",
            "coverage": "Standard",
            "campaign": "",
            "failed_part_return": 0
        }
    ]
}
```

**Security Note:** Customer contact, plate number, cost, and ledger data are excluded.

### Decision Payload Structure

```json
{
    "kind": "decision",
    "dealer_document_reference": "WC-00001",
    "decision": "Accepted"
}
```

Valid decisions: "Accepted", "Partial", "Rejected"

### Target Payload Structure

```json
{
    "kind": "target",
    "vehicle_make": "TOY",
    "quantity": 100
}
```

## Automatic Synchronization

### Scheduled Sync

The hourly scheduler job `run_auto_sync` performs:
1. Posts current export (deliveries and claims) to principal
2. Pulls advisories, coverage rules, and catalog from principal
3. Pulls Principal Target quantities
4. Syncs submitted Principal Orders

### Event-Driven Sync

On document submit/cancel:
- **Vehicle Delivery Note:** Calls `notify_delivery`
- **Warranty Claim:** Calls `notify_claim`

Both trigger immediate webhook to principal site.

## Error Handling and Retry

### Retry Logic

The integration includes automatic retry for transient failures:
- **Retryable errors:** HTTP 408, 429, 500, 502, 503, 504, timeouts, network errors
- **Retry attempts:** 3 (configurable)
- **Delay pattern:** 1s, 2s, 4s (exponential backoff)

### Error Logging

All sync operations log to Principal Sync Log:
- Direction: In/Out/Connect
- Document Type: The affected DocType
- Outcome: Success/Failed/Partial
- Message: Details with secrets redacted

## Duplicate Prevention

The integration prevents duplicate records:
1. **Dealer side:** `remote_name` on synced documents
2. **Principal side:** `duplicate_key` combining doctype, name, site, and dealer

Re-syncing the same document updates the existing record.

## Security Considerations

1. **HTTPS Required:** All connections must use HTTPS
2. **No Redirects:** Redirects to other hosts are refused
3. **Token Auth:** Standard Frappe token authentication
4. **Secret Redaction:** API keys/secrets never appear in logs
5. **Permission Checks:** All endpoints require authentication
6. **Minimal Data:** Exports exclude sensitive customer and cost data

## Troubleshooting

### Connection Failed

1. Check Remote URL is HTTPS with no path
2. Verify API Key and Secret are correct
3. Confirm Remote Company exists on principal site
4. Check principal site has AutoDS Principal app installed

### Sync Not Running

1. Verify Auto Sync is checked in Principal Settings
2. Check scheduler is running: `bench --site site.example scheduler status`
3. Review Principal Sync Log for errors

### Missing Data

1. Confirm Vehicle Make matches between sites
2. Check Company matches the connection
3. Verify documents are submitted (docstatus = 1)

### Error: "Principal Connection was not found"

The company/make combination doesn't match any enabled connection. Check:
- Connection is Enabled
- Company matches the document's company
- Vehicle Make matches the unit's make

## Multi-Brand, Multi-Company Setup

For dealers with multiple brands and companies:

1. Create one Principal Connection per company/make/supplier combination
2. Each connection can have different principal sites
3. Documents automatically route to the matching connection

Example:
```
Connection 1: Dealer North / TOY / Toyota Philippines → principal-toyota.example
Connection 2: Dealer North / HON / Honda Philippines → principal-honda.example
Connection 3: Dealer South / TOY / Toyota Philippines → principal-toyota.example
```

## Test Plan

### Offline Tests (No Site Required)

```bash
python3 -m unittest autods.principal_management.test_principal_sync
python3 -m unittest autods.principal_management.test_principal_export
python3 -m unittest autods.principal_management.test_integration_e2e
python3 -m unittest autods.test_principal_package
```

Run the Principal app checks from the AutoDS Principal checkout:

```bash
python3 -m unittest autods_principal.test_rules autods_principal.test_autods_contract autods_principal.test_principal_module autods_principal.test_autods_remote autods_principal.test_dealer_connectivity autods_principal.test_site_integration
```

### Integration Tests (Requires Frappe Site)

```bash
bench --site dealer.example run-tests --app autods --module autods.principal_management
```

### End-to-End Test

1. Create Vehicle Delivery Note on dealer site
2. Submit the delivery
3. Check Principal Sync Log shows outbound success
4. Check principal site received the delivery in Network Delivery
5. Set decision on Network Warranty Claim
6. Trigger decision sync
7. Check dealer site received decision on Repair Order

## Version Compatibility

| Component | Required Version |
|-----------|------------------|
| Frappe | v16.x |
| ERPNext | v16.x |
| AutoDS | develop branch |
| AutoDS Principal | develop branch |
| Python | 3.11+ |

## Related Documents

- `docs/autods/DECISION_LOG.md` — ADR-114, ADR-117, ADR-118
- `docs/autods/MODULE_SPECIFICATIONS.md` — OEM Principal module
- `docs/autods/QUALITY_CONTROL_REGISTER.md` — Test results
