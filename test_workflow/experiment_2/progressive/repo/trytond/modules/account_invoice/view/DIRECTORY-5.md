# `trytond/modules/account_invoice/view/`
[Index](DIRECTORY.md)

- [`payment_method_tree.xml`](payment_method_tree.xml) — tree `company, name, journal`
- [`payment_term_form.xml`](payment_term_form.xml) — form `name, active, lines` +1
- [`payment_term_line_form.xml`](payment_term_line_form.xml) — form `type, sequence, amount` +4
- [`payment_term_line_list.xml`](payment_term_line_list.xml) — tree `payment, type, ratio` +1
- [`payment_term_line_list_sequence.xml`](payment_term_line_list_sequence.xml) — tree `type, ratio, amount`
- [`payment_term_line_relativedelta_form.xml`](payment_term_line_relativedelta_form.xml) — form `line, sequence, months` +5
- [`payment_term_line_relativedelta_list.xml`](payment_term_line_relativedelta_list.xml) — tree `line, months, month` +4
