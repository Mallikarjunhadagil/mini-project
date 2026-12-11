"""Farmer <-> buyer matching: score listings against a buyer's requirement (and the reverse)."""
from .constants import UNITS
from .utils import category_for, distance_km


def _name_score(requirement_name, product_name):
    r, p = requirement_name.lower().strip(), product_name.lower().strip()
    if not r or not p:
        return 0
    if r == p:
        return 60
    if r in p or p in r:
        return 50
    rw, pw = set(r.split()), set(p.split())
    return 40 if rw & pw else 0


def score(req, prod, farmer):
    """Return (score, reasons) or None when the listing cannot satisfy the requirement."""
    if prod["status"] != "active" or prod["quantity"] * UNITS.get(prod["unit"], 1) <= 0:
        return None
    reasons = []
    pts = _name_score(req["product"], prod["name"])
    if pts:
        reasons.append("Same crop")
    else:
        cat = req["category"] or category_for(req["product"])
        if cat and prod["category"] == cat:
            pts, _ = 15, reasons.append("Same category")
        else:
            return None
    if req["max_price"] and prod["price"] > req["max_price"]:
        return None                                    # over budget: not a match
    if req["max_price"]:
        pts += 10
        reasons.append("Within budget")
    stock_kg = prod["quantity"] * UNITS.get(prod["unit"], 1)
    if stock_kg >= req["quantity"]:
        pts += 15
        reasons.append("Enough stock")
    else:
        pts += int(10 * stock_kg / max(req["quantity"], 1))
        reasons.append(f"Covers {int(100 * stock_kg / req['quantity'])}% of the quantity")
    if req["district"] and prod["district"]:
        if req["district"] == prod["district"]:
            pts += 15
            reasons.append("Same district")
        else:
            km = distance_km(req["district"], prod["district"])
            if km is not None:
                pts += max(0, 10 - km // 40)
                reasons.append(f"About {km} km away")
    if farmer["verified"]:
        pts += 5
        reasons.append("Verified farmer")
    return pts, reasons


def products_for_requirement(conn, req, limit=5):
    rows = conn.execute(
        """SELECT p.*, u.name AS farmer_name, u.verified AS verified, u.id AS fid FROM fc_products p
           JOIN users u ON u.id = p.farmer_id WHERE p.status = 'active'""").fetchall()
    out = []
    for p in rows:
        res = score(req, p, {"verified": p["verified"]})
        if res:
            out.append({"product": p, "score": res[0], "reasons": res[1]})
    out.sort(key=lambda m: -m["score"])
    return out[:limit]


def requirements_for_farmer(conn, farmer_id, limit=6):
    """Open buyer requirements that one of this farmer's active listings could fill."""
    prods = conn.execute("SELECT * FROM fc_products WHERE farmer_id=? AND status='active'", (farmer_id,)).fetchall()
    if not prods:
        return []
    farmer = conn.execute("SELECT verified FROM users WHERE id=?", (farmer_id,)).fetchone()
    reqs = conn.execute(
        """SELECT r.*, u.name AS buyer_name, u.business_name, u.business_type, u.verified AS buyer_verified
           FROM fc_requirements r JOIN users u ON u.id = r.buyer_id WHERE r.status='open' ORDER BY r.id DESC""").fetchall()
    out = []
    for r in reqs:
        best = None
        for p in prods:
            res = score(r, p, farmer)
            if res and (best is None or res[0] > best["score"]):
                best = {"requirement": r, "product": p, "score": res[0], "reasons": res[1]}
        if best:
            out.append(best)
    out.sort(key=lambda m: -m["score"])
    return out[:limit]
