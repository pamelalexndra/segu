from functools import wraps
from flask import abort, g, redirect, url_for


def roles(*allowed):
    def decorate(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not g.user:
                return redirect(url_for("login"))
            if g.user["role"] not in allowed:
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    return decorate
