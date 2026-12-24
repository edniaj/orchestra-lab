# Forms and validation

The [forms package](../django/forms/__init__.py) exposes both plain forms and model-backed forms. [BoundField](../django/forms/boundfield.py) connects a field to a particular form. Shared validators live in [core](../django/core/validators.py).

| Area | Source | Documentation | Tests |
| --- | --- | --- | --- |
| Form data and errors | [BaseForm](../django/forms/forms.py) | [ref/forms/api.txt](../docs/ref/forms/api.txt) | [forms_tests/tests/test_forms.py](../tests/forms_tests/tests/test_forms.py) |
| Field validation | [Fields](../django/forms/fields.py) | [ref/forms/validation.txt](../docs/ref/forms/validation.txt) | [forms_tests/field_tests](../tests/forms_tests/field_tests) |
| HTML controls | [Widgets](../django/forms/widgets.py) | [ref/forms/widgets.txt](../docs/ref/forms/widgets.txt) | [forms_tests/widget_tests](../tests/forms_tests/widget_tests) |
| Form collections | [BaseFormSet](../django/forms/formsets.py) | [topics/forms/formsets.txt](../docs/topics/forms/formsets.txt) | [forms_tests/tests/test_formsets.py](../tests/forms_tests/tests/test_formsets.py) |
| Model integration | [ModelForm](../django/forms/models.py) | [topics/forms/modelforms.txt](../docs/topics/forms/modelforms.txt) | [model_forms](../tests/model_forms) |
