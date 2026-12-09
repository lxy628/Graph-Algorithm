"""Shared mathematical failure conditions."""


class NegativeCycleError(ValueError):
    """A relevant negative-weight cycle makes requested shortest distances undefined."""
