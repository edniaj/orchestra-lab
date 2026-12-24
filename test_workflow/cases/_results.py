"""Evaluator-only Django test reporter. Copied into a disposable grading tree."""

import json
import os
from time import perf_counter
from unittest import TextTestResult

from django.test.runner import DiscoverRunner


class Evidence(TextTestResult):
    def startTest(self, test):
        self.started = perf_counter()
        super().startTest(test)

    def record(self, test, status):
        started = getattr(self, "started", None)
        elapsed = (perf_counter() - started) * 1000 if started is not None else None
        record = json.dumps({
            "check_id": test.id(), "check_status": status, "duration_ms": elapsed,
        })
        if os.environ["CASE_EVIDENCE"] == "-":
            print("\nCASE_RECORD " + record, flush=True)
        else:
            with open(os.environ["CASE_EVIDENCE"], "a", encoding="utf-8") as output:
                output.write(record + "\n")

    def addSuccess(self, test):
        super().addSuccess(test)
        self.record(test, "pass")

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.record(test, "fail")

    def addError(self, test, err):
        super().addError(test, err)
        self.record(test, "error")

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self.record(test, "skip")

    def addExpectedFailure(self, test, err):
        super().addExpectedFailure(test, err)
        self.record(test, "expected_failure")

    def addUnexpectedSuccess(self, test):
        super().addUnexpectedSuccess(test)
        self.record(test, "unexpected_success")

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            self.record(subtest, "fail")


class Runner(DiscoverRunner):
    def get_resultclass(self):
        return Evidence
