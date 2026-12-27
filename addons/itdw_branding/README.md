# IT-DW Branding

Applies the IT-DW corporate identity (https://www.it-dw.com/ci) to the Odoo
backend, login page, QWeb reports and notification emails.

## Colors and dark mode

Color tokens are in `static/src/scss/itdw_colors.scss`. Odoo Community's
`ir.http.color_scheme()` always returns `light`, so the dark bundle is only used
once a module supplies a dark color scheme.

## Emails

- The main company's `email_secondary_color` and `email_primary_color` (CTA
  button) are overwritten on install and on every upgrade.
- The notification footer names the sending company instead of Odoo. Odoo 19
  renders that footer only when the sender passes
  `email_notification_allow_footer` or `email_notification_force_footer` in the
  context; by default no footer is emitted at all.

## Neutralized databases

When `database.is_neutralized` is set (by `odoo-bin neutralize`), the favicon,
the appsbar and apps-menu logo, and `/web/binary/company_logo` swap to
TEST-badged variants. The parameter is read through the ORM cache, so a value
changed on a running server takes effect after a restart.

## Company logo

`res.company.logo` is seeded on install only (`noupdate="1"`), so replacing the
logo in Settings → Companies survives later module upgrades.
