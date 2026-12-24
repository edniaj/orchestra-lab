"""Run against the Django tree on PYTHONPATH, with only an in-memory database."""

import argparse
import json
import unittest
from contextlib import contextmanager
from datetime import date

import django
from django.conf import settings

settings.configure(
    SECRET_KEY="disposable-test",
    USE_I18N=False,
    INSTALLED_APPS=[__name__],
    DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}},
)
django.setup()

from django import forms
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection, models, transaction
from django.test.utils import CaptureQueriesContext


class Profile(forms.Form):
    email = forms.EmailField()
    birthday = forms.DateField(
        initial=date(2000, 1, 1), widget=forms.DateInput(format="%Y-%m-%d")
    )
    agreement = forms.FileField(required=False)


class Forms(unittest.TestCase):
    def setUp(self):
        self.saved = SimpleUploadedFile("signed.txt", b"original")
        self.saved.url = "/files/signed.txt"
        self.initial = {
            "email": "pat@example.org",
            "birthday": date(1996, 2, 29),
            "agreement": self.saved,
        }
        self.new = SimpleUploadedFile("revised.txt", b"new")

    def profile(self, data=None, *, locked=True, upload=False):
        files = {"agreement": self.new} if upload else None
        form = Profile(data, files, initial=self.initial)
        form.fields["birthday"].disabled = form.fields["agreement"].disabled = locked
        return form

    def test_invalid_redisplay(self):
        self.assertIn('value="1996-02-29"', str(self.profile()["birthday"]))
        form = self.profile({"email": "invalid"})
        self.assertEqual(list(form.errors), ["email"])
        self.assertIn('value="1996-02-29"', str(form["birthday"]))
        self.assertIn("signed.txt", str(form["agreement"]))

    def test_stale_birthday(self):
        form = self.profile({"email": self.initial["email"], "birthday": "bogus"})
        self.assertTrue(form.is_valid())
        self.assertFalse(form.has_changed())
        self.assertEqual(form.cleaned_data["birthday"], self.initial["birthday"])
        self.assertEqual(form["birthday"].value(), self.initial["birthday"])

    def test_callable_once_across_render_and_validation(self):
        dates = iter([date(1987, 7, 8)])
        self.initial["birthday"] = lambda: next(dates)
        form = self.profile({"email": "new@example.org"})
        self.assertEqual(form["birthday"].value(), date(1987, 7, 8))
        self.assertTrue(form.is_valid())
        self.assertEqual(form["birthday"].value(), form.cleaned_data["birthday"])
        self.assertEqual(form.changed_data, ["email"])

    def test_stale_upload(self):
        form = self.profile({"email": self.initial["email"]}, upload=True)
        self.assertFalse(form.has_changed())
        self.assertTrue(form.is_valid())
        self.assertIs(form.cleaned_data["agreement"], self.saved)
        self.assertEqual(form.changed_data, [])

    def test_stale_clear_after_validation(self):
        form = self.profile({"email": "new@example.org", "agreement-clear": "on"})
        self.assertTrue(form.is_valid())
        self.assertIs(form.cleaned_data["agreement"], self.saved)
        self.assertEqual(form.changed_data, ["email"])

    def test_editable_replacement(self):
        form = self.profile(
            {"email": self.initial["email"], "birthday": "1997-03-01"},
            locked=False,
            upload=True,
        )
        self.assertTrue(form.is_valid())
        self.assertEqual(form.changed_data, ["birthday", "agreement"])
        self.assertEqual(form.cleaned_data["birthday"], date(1997, 3, 1))
        self.assertIs(form.cleaned_data["agreement"], self.new)

    def test_editable_clear_and_omission(self):
        data = {"email": self.initial["email"], "birthday": "1996-02-29"}
        unchanged = self.profile(data, locked=False)
        self.assertTrue(unchanged.is_valid())
        self.assertFalse(unchanged.has_changed())
        self.assertIs(unchanged.cleaned_data["agreement"], self.saved)
        cleared = self.profile({**data, "agreement-clear": "on"}, locked=False)
        self.assertTrue(cleared.is_valid())
        self.assertEqual(cleared.changed_data, ["agreement"])
        self.assertIs(cleared.cleaned_data["agreement"], False)

    def test_editable_invalid_submission(self):
        form = self.profile(
            {"email": self.initial["email"], "birthday": "bad", "agreement-clear": "on"},
            locked=False,
            upload=True,
        )
        self.assertEqual(set(form.errors), {"birthday", "agreement"})
        self.assertIn('value="bad"', str(form["birthday"]))
        self.assertEqual(form.changed_data, ["birthday", "agreement"])


class Author(models.Model):
    pass


class Book(models.Model):
    title = models.CharField(max_length=32)
    author = models.ForeignKey(Author, on_delete=models.CASCADE, related_name="books")
    editors = models.ManyToManyField(Author, related_name="edited")


class ORM(unittest.TestCase):
    # Deliberately insert out of order. Include a singleton and an empty author.
    by_author = ("GCAE", "FD", "B", "")
    by_editor = ("DEB", "BGCA", "", "F")
    catalog = sorted("".join(by_author))

    @classmethod
    def setUpClass(cls):
        with connection.schema_editor() as schema:
            schema.create_model(Author)
            schema.create_model(Book)
        cls.authors = [Author.objects.create() for _ in cls.by_author]
        books = {
            title: Book.objects.create(title=title, author=author)
            for author, titles in zip(cls.authors, cls.by_author)
            for title in titles
        }
        for editor, titles in zip(cls.authors, cls.by_editor):
            editor.edited.add(*(books[title] for title in titles))

    @contextmanager
    def queries(self, expected):
        with CaptureQueriesContext(connection) as captured:
            yield
        self.assertEqual(len(captured), expected)

    def check_page(self, *slices):
        with self.queries(0):
            source = Book.objects.order_by("title").values_list("title", flat=True)
            page, expected = source, self.catalog
            for bounds in slices:
                page, expected = page[bounds], expected[bounds]
                self.assertIsInstance(page, models.QuerySet)
        with self.queries(1):
            self.assertEqual(list(page), expected)
        with self.queries(0):
            self.assertEqual(list(page), expected)
            self.assertEqual(page.count(), len(expected))
        with self.queries(1):
            self.assertEqual(list(source), self.catalog)

    def test_offset_then_limit(self):
        self.check_page(slice(2, None), slice(None, 2))

    def test_repeated_offsets_and_inner_range(self):
        self.check_page(slice(1, None), slice(2, None), slice(1, 6))

    def test_bounded_slice_stays_bounded(self):
        self.check_page(slice(2, 6), slice(1, 12), slice(None, 9))

    def test_lazy_until_first_read_then_cached(self):
        with transaction.atomic():
            with self.queries(0):
                page = Book.objects.order_by("title")[1:][:3]
            Book.objects.create(title="AA", author=self.authors[0])
            with self.queries(1):
                self.assertEqual([b.title for b in page], ["AA", "B", "C"])
            transaction.set_rollback(True)
        with self.queries(0):
            self.assertEqual([b.title for b in page], ["AA", "B", "C"])
        with self.queries(1):
            self.assertEqual([b.title for b in page.all()], ["B", "C", "D"])

    def test_empty_slice(self):
        with self.queries(0):
            self.assertEqual(list(Book.objects.order_by("title")[3:][:0]), [])

    def check_prefetch(self, bounds, *, size=4, reverse=False, edited=False):
        relation = "edited" if edited else "books"
        groups = self.by_editor if edited else self.by_author
        expected = [sorted(t, reverse=reverse)[bounds] for t in groups[:size]]
        with self.queries(0):
            books = Book.objects.order_by("-title" if reverse else "title")[bounds]
            lookup = models.Prefetch(relation, queryset=books, to_attr="selection")
            directory = Author.objects.order_by("pk")[:size].prefetch_related(lookup)
        with self.queries(2):
            authors = list(directory)
        with self.queries(0):
            self.assertEqual(list(directory), authors)
            self.assertEqual([[b.title for b in a.selection] for a in authors], expected)

    def test_one_parent(self):
        self.check_prefetch(slice(1, 2), size=1)

    def test_many_parents(self):
        self.check_prefetch(slice(1, 2))

    def test_descending_page(self):
        self.check_prefetch(slice(2, 4), reverse=True)

    def test_many_to_many(self):
        self.check_prefetch(slice(1, 3), edited=True)

    def test_open_ended_and_unsliced(self):
        self.check_prefetch(slice(1, None))
        self.check_prefetch(slice(None))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--task", choices=("forms", "orm", "joint"), required=True)
    task = parser.parse_args().task
    cases = [
        case
        for group in (Forms, ORM)
        if task in ("joint", group.__name__.lower())
        for case in unittest.defaultTestLoader.loadTestsFromTestCase(group)
    ]
    result = unittest.TestResult()
    passed = set()
    result.addSuccess = passed.add
    unittest.TestSuite(cases).run(result)
    failed = [case.id().removeprefix("__main__.") for case in cases if case not in passed]
    print(json.dumps({"passed": len(passed), "total": len(cases), "failed": failed}))
    return int(bool(failed))


if __name__ == "__main__":
    raise SystemExit(main())
