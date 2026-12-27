# SEPA XML Base

Reads and creates SEPA credit transfer (pain.001) and direct debit (pain.008)
XML. Consumers map their records onto the payload below and own the transport to
the bank. No configuration or UI.

## API

The methods are on `sepa.xml` in `models/sepa_xml.py`; `VERSIONS` there lists
the versions written. Pass `version=` when a bank asks for an older one. The
build, parse and validate methods return `(True, value)` or
`(False, error_message)`.

## Payload

```python
{
    "message_id": "…",                  # generated when absent
    "creation_date_time": datetime,     # now when absent
    "initiating_party": {"name": "…", "identifier": "…"},
    "payments": [{
        "payment_id": "…",              # generated when absent
        "requested_date": date,         # today when absent
        "batch_booking": True,
        "charge_bearer": "SLEV",
        "service_level": "SEPA",
        "category_purpose": "SUPP",
        "debtor": {…},                  # credit transfer: who pays
        "creditor": {…},                # direct debit: who collects
        "creditor_scheme_id": "DE98ZZZ09999999999",   # direct debit
        "local_instrument": "CORE",     # direct debit, or B2B
        "sequence_type": "RCUR",        # direct debit: FRST/RCUR/OOFF/FNAL
        "ultimate_debtor": "…",         # credit transfer, name or party dict
        "ultimate_creditor": "…",       # direct debit, name or party dict
        "transactions": [{
            "end_to_end_id": "…",       # NOTPROVIDED when absent
            "instruction_id": "…",
            "amount": "1234.56",        # str, Decimal, int or float
            "currency": "EUR",
            "creditor": {…},            # credit transfer: who is paid
            "debtor": {…},              # direct debit: who is charged
            "remittance_info": "…",     # unstructured
            "creditor_reference": "RF…",# structured, wins over the above
            "purpose": "GDDS",
            "ultimate_creditor": "…",   # credit transfer
            "ultimate_debtor": "…",     # direct debit
            "mandate": {                # direct debit, required
                "id": "MNDT-0001",
                "signature_date": date,
                "amendment": {
                    "original_mandate_id": "…",
                    "original_creditor_scheme_id": "…",
                    "original_creditor_name": "…",
                    "original_debtor_iban": "…",
                    "same_mandate_new_debtor_account": True,
                },
            },
        }],
    }],
}
```

A party is `{"name", "iban", "bic", "country", "address_lines", "identifier"}`.
Only `name` and `iban` are required, `iban` not at all for an initiating or
ultimate party.

One payment block becomes one `PmtInf`. Group transactions into blocks the way
the scheme demands: a direct debit block carries a single collection date,
sequence type and local instrument, so a run that mixes `FRST` and `RCUR`
needs a block per sequence type.

`_parse` reads any `pain.001.001.*` or `pain.008.001.*` document and returns
`{"document_type", "version", "namespace", "group_header", "payments"}`, with
payments and transactions in the payload shape above, so a parsed document can be
edited and written back.

Totals are counted from the transactions; values in the payload are ignored. Text
fields are mapped onto the SEPA character set and truncated to the schema length.
