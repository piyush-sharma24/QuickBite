from functools import wraps
from django.shortcuts import render


def admin_login_required(view_func):

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):

        if not request.session.get("admin_logged_in"):

            return render(
                request,
                "adminpanel/unauthorized.html",
                status=401
            )

        return view_func(request, *args, **kwargs)

    return wrapper