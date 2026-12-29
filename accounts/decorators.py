"""Role-based access control decorators for Candidate, Employer, and Admin views."""

from functools import wraps
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import redirect


def role_required(*allowed_roles):
    """Restrict a view to authenticated, unblocked users with one of the allowed roles."""

    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            user = request.user
            if getattr(user, "is_blocked", False):
                messages.error(
                    request,
                    "Your account has been suspended by an administrator. Contact support for assistance.",
                )
                return redirect("portal:contact")

            if user.is_superuser and "admin" in allowed_roles:
                return view_func(request, *args, **kwargs)

            if user.role not in allowed_roles:
                messages.error(
                    request,
                    "You do not have permission to access that dashboard.",
                )
                return HttpResponseForbidden(
                    "403 Forbidden: Your account role cannot access this section."
                )
            return view_func(request, *args, **kwargs)

        return _wrapped

    return decorator
