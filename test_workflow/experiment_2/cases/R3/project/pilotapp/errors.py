class Invalid(Exception):
    """A broken client message."""


class Refused(Exception):
    """A valid request that cannot change this run."""
