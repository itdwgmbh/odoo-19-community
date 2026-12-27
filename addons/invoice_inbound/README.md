# Inbound Invoice Management

One `invoice.inbound` record per incoming supplier invoice, moving through
Incoming, Validated, Rejected and Paid. The addon files and tracks invoices. It
posts nothing to Accounting.

## Configuration

Settings → Invoice Inbox. The page needs *Administration: Settings* in addition
to the Invoice Inbox manager group.

| Setting | Purpose |
| --- | --- |
| Document Intelligence Endpoint | Foundry resource root. Empty disables OCR. |
| Analysis Timeout (s) | Wait budget per analysis |
| Invoice Mailbox | Mailbox UPN. Empty disables mailbox ingestion. |
| Source Folder | Well-known folder name or folder id |
| Processed Folder | Where mail is moved. Empty means mark read only. |

Entra credentials are the `ms_graph.*` keys owned by `ms_graph_base`. The
`azure_ai_base` README covers the **Cognitive Services User** role assignment the
Foundry resource needs. The app registration needs `Mail.Read` and
`Mail.ReadWrite` for mailbox ingestion.

## Behaviour

- E-invoices are read locally: CII (ZUGFeRD 2.x, Factur-X, XRechnung) and UBL
  (XRechnung, Peppol BIS Billing), standalone XML or embedded in a PDF. ZUGFeRD
  1.0 is not supported.
- Everything else goes to Azure Document Intelligence (`prebuilt-invoice`). It
  recognises a credit note only by a negative total; otherwise set **Document
  Type** by hand.
- **Extract Again** overwrites hand corrections.
- Every unread message in the source folder is marked read and, if set, moved,
  with or without an invoice attachment.
- The mailbox is one global setting: every ingested invoice lands in the cron
  user's company. Separate mailboxes per company are not supported.

## Access

*Invoice Inbox / User* reads, creates and edits invoices. *Manager* also changes
status, archives and deletes.
