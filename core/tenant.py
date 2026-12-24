import threading
from contextlib import contextmanager

_thread_locals = threading.local()

def get_current_tenant():
    """Returns the current tenant (Company instance) for the thread."""
    return getattr(_thread_locals, 'tenant', None)

def set_current_tenant(tenant):
    """Sets the current tenant for the thread."""
    _thread_locals.tenant = tenant

def clear_current_tenant():
    """Clears the tenant from the thread local storage."""
    _thread_locals.tenant = None

@contextmanager
def override_tenant(tenant):
    """Context manager to temporarily override the active tenant."""
    previous_tenant = get_current_tenant()
    set_current_tenant(tenant)
    try:
        yield
    finally:
        set_current_tenant(previous_tenant)
