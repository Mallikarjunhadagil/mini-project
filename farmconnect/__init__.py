"""Farm Connect: the farmer <-> business-buyer marketplace inside Smart Farming Assistant."""
from flask import render_template, request

import db
from . import photos, realtime
from .bp import bp
from .constants import (CATEGORIES, DELIVERY_METHODS, GRADES, ORDER_BADGES, PRODUCT_BADGES, REQUEST_BADGES, UNITS)
from .utils import current_user, fmt_qty, initials, inr, is_admin

from . import public, products, dash, orders, chat, admin   # noqa: F401,E402  (importing registers the routes)


def init_app(app):
    app.register_blueprint(bp)
    sio = realtime.init(app)

    @app.context_processor
    def fc_context():
        def counts():
            me = current_user()
            if not me:
                return {"messages": 0, "notifications": 0}
            conn = db.get_db()
            return {"messages": chat.unread_messages(conn, me["id"]),
                    "notifications": chat.unread_notifications(conn, me["id"])}

        def demo_present():
            conn = db.get_db()
            return conn.execute("SELECT (SELECT COUNT(*) FROM users WHERE is_demo=1) + (SELECT COUNT(*) FROM fc_products WHERE is_demo=1)").fetchone()[0] > 0

        return {"photo": photos.photo, "fc_counts": counts, "fc_demo_present": demo_present, "fc_realtime": realtime.enabled(),
                "inr": inr, "fmt_qty": fmt_qty, "initials": initials, "fc_is_admin": is_admin, "FC_CATEGORIES": CATEGORIES,
                "FC_GRADES": GRADES, "FC_UNITS": UNITS, "PRODUCT_BADGES": PRODUCT_BADGES}

    @app.errorhandler(403)
    def forbidden(_e):
        if request.path.startswith("/farmconnect"):
            return render_template("farmconnect/error.html", fc_active="", code=403,
                                   message="You do not have access to this page."), 403
        return "Forbidden", 403

    return sio
