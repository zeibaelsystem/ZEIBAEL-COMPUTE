"""Shared numerical assertions for public synthetic scientific fixtures."""
import math

def assert_fixture_condition(condition,message):
    if not condition: raise RuntimeError(message)

def assert_fixture_close(value,target,tol=1e-6):
    assert_fixture_condition(math.isfinite(float(value)) and abs(float(value)-target)<=tol,f"Expected {target}, got {value}")

# Preserve the original import names for direct callers.
check = assert_fixture_condition
close = assert_fixture_close
