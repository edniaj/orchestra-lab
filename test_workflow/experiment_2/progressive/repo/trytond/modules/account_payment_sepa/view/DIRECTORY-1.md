# `trytond/modules/account_payment_sepa/view/`
[Index](DIRECTORY.md)

- [`configuration_form.xml`](configuration_form.xml) — data `sepa_mandate_sequence`
- [`mandate_form.xml`](mandate_form.xml) — form `party, account_number, company` +6
- [`mandate_list.xml`](mandate_list.xml) — tree `party, account_number, identification` +2
- [`message_form.xml`](message_form.xml) — form `type, company, origin` +3
- [`message_list.xml`](message_list.xml) — tree `type, message, state` +1
- [`party_identifier_form.xml`](party_identifier_form.xml) — data `sepa_es_suffix`
- [`party_reception_direct_debit_form.xml`](party_reception_direct_debit_form.xml) — data `sepa_mandate`
- [`payment_form.xml`](payment_form.xml) — data `sepa_mandate, sepa_info_id, sepa_return_reason_code` +1
