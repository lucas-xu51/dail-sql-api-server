"""Request-local wall-clock profiling; no changes to prompts or selection."""
from contextvars import ContextVar
from contextlib import contextmanager
from functools import wraps
from inspect import iscoroutinefunction
from time import perf_counter

profile_values = ContextVar("profile_values", default=None)

@contextmanager
def profile_block(name):
    values = profile_values.get()
    if values is None:
        yield
        return
    start = perf_counter()
    try:
        yield
    finally:
        values[name] = values.get(name, 0.0) + (perf_counter() - start) * 1000


def profile_stage(name):
    def decorate(fn):
        if iscoroutinefunction(fn):
            @wraps(fn)
            async def wrapped(*args, **kwargs):
                with profile_block(name):
                    return await fn(*args, **kwargs)
        else:
            @wraps(fn)
            def wrapped(*args, **kwargs):
                with profile_block(name):
                    return fn(*args, **kwargs)
        return wrapped
    return decorate
