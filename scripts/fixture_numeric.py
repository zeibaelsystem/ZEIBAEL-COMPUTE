"""Shared numerical assertions for public synthetic scientific fixtures."""
import math

def check(condition,message):
    if not condition: raise RuntimeError(message)

def close(value,target,tol=1e-6):
    check(math.isfinite(float(value)) and abs(float(value)-target)<=tol,f"Expected {target}, got {value}")
