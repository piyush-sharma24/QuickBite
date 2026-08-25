from functools import wraps
from django.shortcuts import redirect


def restaurant_login_required(view_func):

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):

        if not request.session.get("restaurant_logged_in"):
            return redirect("restaurant_login")

        return view_func(request, *args, **kwargs)

    return wrapper