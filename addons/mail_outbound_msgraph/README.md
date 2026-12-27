# Outbound Mail via Microsoft Graph

Adds a `delivery_method` to `ir.mail_server`. With `Microsoft Graph`, mail is sent
through `/users/{upn}/sendMail` instead of SMTP.

## Configuration

1. Install `ms_graph_base` and configure the Entra credential (see that addon's
   README).
2. On the `ir.mail_server` record:
   - Set **Delivery Method** to *Microsoft Graph*.
   - Set **MS Graph Default Sender** to a real tenant mailbox UPN. This is the
     From used when a message's From header doesn't resolve to a tenant mailbox
     (cron mails, `noreply@`, etc.).

## Azure prerequisites

The app registration needs **Mail.Send** application permission with admin
consent. Without a scope restriction the app can send as any mailbox in the
tenant — restrict it with Exchange Online PowerShell:

```powershell
# Mail-enabled security group containing every mailbox Odoo may send from.
New-DistributionGroup -Name "odoo-mail-senders" -Type "Security" `
    -PrimarySmtpAddress "odoo-mail-senders@example.com"

Add-DistributionGroupMember -Identity "odoo-mail-senders" `
    -Member "odoo@example.com"

New-ApplicationAccessPolicy `
    -AppId <APP_CLIENT_ID> `
    -PolicyScopeGroupId "odoo-mail-senders@example.com" `
    -AccessRight RestrictAccess `
    -Description "Odoo outbound mail — restricted to odoo-mail-senders"
```

## Behaviour

- A sender-not-found error is retried once with the default sender.
- A failed mail is not retried by the mail queue; resend it from
  *Sending Failures*.
- Attachments are inlined in the request, so a message is limited by the Graph
  request size (about 4 MB).
