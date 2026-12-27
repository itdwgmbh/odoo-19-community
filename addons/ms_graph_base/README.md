# Microsoft Graph Base

Shared Microsoft Entra ID authentication (`ms.entra.auth`) and Microsoft Graph
request layer (`ms.graph.service`).

## Configuration

`ir.config_parameter` keys (Settings → Technical → System Parameters):

| Key | Value |
| --- | --- |
| `ms_graph.auth_mode` | `client_secret`, `certificate`, `managed_identity`, `workload_identity` |
| `ms_graph.tenant_id` | Tenant UUID or domain — secret and certificate modes |
| `ms_graph.client_id` | App registration client UUID — secret and certificate modes |
| `ms_graph.client_secret` | Client secret — secret mode |
| `ms_graph.certificate` | PEM bundle (private key + certificate), or base64 of a PEM or PKCS#12 file — certificate mode |
| `ms_graph.certificate_path` | Path to a PEM or PKCS#12 file; takes precedence over `ms_graph.certificate` |
| `ms_graph.certificate_password` | Passphrase for an encrypted PEM key or a `.pfx` |
| `ms_graph.managed_identity_client_id` | User-assigned identity client UUID; empty selects the system-assigned identity |
| `ms_graph.federated_token_file` | Path to the projected token; overrides `AZURE_FEDERATED_TOKEN_FILE` — workload identity mode |
| `ms_graph.authority` | Login endpoint override |

Keys the active mode does not use are ignored.

## Modes

**`client_secret`** — the secret is stored in the database and expires in Entra.

**`certificate`** — no shared secret leaves the host when
`ms_graph.certificate_path` points at a file readable only by the Odoo user.
Generate a key pair, upload the public half to the app registration under
Certificates & secrets → Certificates, keep the bundle on the host:

```bash
openssl req -x509 -newkey rsa:2048 -days 730 -nodes \
        -keyout key.pem -out cert.pem -subj "/CN=odoo"
cat key.pem cert.pem > /etc/odoo/entra.pem   # ms_graph.certificate_path
base64 -w0 /etc/odoo/entra.pem               # or paste into ms_graph.certificate
```

The key must be RSA and the bundle must contain the certificate. Replacing the
file needs no restart.

**`managed_identity`** — Odoo on an Azure VM, VMSS, Container App, App Service
or Function. Set `ms_graph.auth_mode`, plus
`ms_graph.managed_identity_client_id` for a user-assigned identity. On AKS this
reaches the node's kubelet identity, which every pod on the node shares; use
`workload_identity` there. Azure Arc is not supported.

**`workload_identity`** — Odoo on AKS with
[Azure Workload Identity](https://azure.github.io/azure-workload-identity/).
Set `ms_graph.auth_mode`; the admission webhook injects `AZURE_TENANT_ID`,
`AZURE_CLIENT_ID`, `AZURE_FEDERATED_TOKEN_FILE` and `AZURE_AUTHORITY_HOST`.
The matching config parameters override them.

The cluster side needs a federated credential on the app registration, plus a
service account and pod bound to it:

```bash
az identity federated-credential create --name odoo \
    --identity-name <managed-identity> --resource-group <rg> \
    --issuer "$(az aks show -g <rg> -n <cluster> --query oidcIssuerProfile.issuerUrl -o tsv)" \
    --subject system:serviceaccount:<namespace>:<serviceaccount> \
    --audience api://AzureADTokenExchange
```

```yaml
# ServiceAccount: annotate with the identity's client id
metadata:
  annotations:
    azure.workload.identity/client-id: <client-uuid>
---
# Pod template: opt in to the webhook
metadata:
  labels:
    azure.workload.identity/use: "true"
spec:
  serviceAccountName: <serviceaccount>
```

An app registration works in place of a managed identity: add the federated
credential under Certificates & secrets → Federated credentials.

Graph application permissions cannot be granted to a managed identity in the
portal — assign the app role to its service principal:

```powershell
Connect-MgGraph -Scopes AppRoleAssignment.ReadWrite.All,Application.Read.All
$graph = Get-MgServicePrincipal -Filter "appId eq '00000003-0000-0000-c000-000000000000'"
$role  = $graph.AppRole | Where-Object Value -eq 'Mail.Read'
New-MgServicePrincipalAppRoleAssignment -ServicePrincipalId <identity-object-id> `
    -PrincipalId <identity-object-id> -ResourceId $graph.Id -AppRoleId $role.Id
```

## Azure app

One app registration can cover every Graph consumer. Grant only the application
permissions your addons use, e.g. `Mail.Send` for `mail_outbound_msgraph`. All
application permissions need admin consent. Without a
`New-ApplicationAccessPolicy` restriction the app can read and send mail as any
user in the tenant; see the `mail_outbound_msgraph` README.

## Neutralize

Neutralizing a database clears the stored credentials and resets
`ms_graph.auth_mode` to `client_secret`, so the copy cannot authenticate against
Microsoft 365.
