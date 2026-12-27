# Inbound Mail via Microsoft Graph

Technical addon. Provides the AbstractModel `ms.graph.mailbox` for reading a
Microsoft 365 mailbox through Graph. It ships no mailbox configuration, scheduled
action or UI; consumers own those.

## Configuration

None of its own. Configure the Entra credential as described in the
`ms_graph_base` README.

## Azure prerequisites

Application permissions on the app registration, with admin consent:

| Permission | Needed for |
| --- | --- |
| `Mail.ReadBasic.All` | `_list_messages`, `_delta_messages` |
| `Mail.Read` | `_get_message`, `_fetch_mime`, attachments, `_find_folder` |
| `Mail.ReadWrite` | `_mark_read`, `_move_message`, `_delete_message` |

`Mail.Read` covers reading; add `Mail.ReadWrite` only if a consumer marks,
moves or deletes messages. Restrict the app to the mailboxes it may touch
with `New-ApplicationAccessPolicy` (see the `mail_outbound_msgraph` README
for the PowerShell) — without it, the app reads every mailbox in the tenant.

## API

The methods are on `ms.graph.mailbox` in `models/ms_graph_mailbox.py`. The
mailbox methods take the UPN first and return `(True, value)` or
`(False, error_message)`. Their docstrings document paging, delta sync and
ingestion.
