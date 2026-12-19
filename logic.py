"""Pricing, routing, smart-search parsing and planning logic for the Swiggy Campus prototype."""
import calendar
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from data import CAMPUS_SLOTS, DISHES, RESTAURANTS

IST = ZoneInfo("Asia/Kolkata")
APP_MARKUP = 0.15          # typical extra charged on app menus vs in-store
TAX = 0.05
SLOW_HOUR_DISCOUNT = 0.25  # café student price in slow hours


def now_ist(demo_hour=None) -> datetime:
    n = datetime.now(IST)
    if demo_hour is not None:
        n = n.replace(hour=int(demo_hour), minute=int(round((demo_hour % 1) * 60)), second=0, microsecond=0)
    return n


def _hour(dt: datetime) -> float:
    return dt.hour + dt.minute / 60


def is_open(rest: dict, dt: datetime) -> bool:
    h = _hour(dt)
    if rest["close"] > 24 and h < rest["close"] - 24:
        h += 24
    return rest["open"] <= h < rest["close"]


def in_slow_hours(rest: dict, dt: datetime) -> bool:
    h = _hour(dt)
    return any(a <= h < b for a, b in rest.get("slow_hours", []))


def unit_price(dish: dict, portion: str) -> int:
    return dish["half"] if portion == "Half" and dish.get("half") else dish["price"]


def upcoming_slots(dt: datetime, prep: int = 10, count: int = 4):
    """Next Campus Drop slots that can still be booked (order closes 30 min before)."""
    out = []
    for day in range(2):
        base = (dt + timedelta(days=day)).replace(second=0, microsecond=0)
        for label, h, m in CAMPUS_SLOTS:
            slot = base.replace(hour=h, minute=m)
            if slot - timedelta(minutes=max(30, prep + 20)) >= dt:
                out.append((label, slot))
    return out[:count]


def slot_text(label: str, slot: datetime, dt: datetime) -> str:
    day = "Today" if slot.date() == dt.date() else "Tomorrow"
    return f"{label} · {day} {clock_text(slot)}"


def clock_text(dt: datetime) -> str:
    return dt.strftime("%I:%M %p").lstrip("0")


def routes_for(dish_id: str, portion: str, dt: datetime, qty: int = 1, slot_choice=None):
    """All ways to get a dish, with an all-in price breakdown for each."""
    d = DISHES[dish_id]
    r = RESTAURANTS[d["rest"]]
    store = unit_price(d, portion) * qty
    regular_food = round(store * (1 + APP_MARKUP))
    student_food = store if r["partner"] else regular_food
    open_now = is_open(r, dt)
    walk = max(3, round(r["dist"] * 12))
    routes = []

    def add(key, label, icon, available, reason, eta, food, delivery, platform, packaging, note="", slot=None):
        tax = round(food * TAX)
        routes.append(dict(key=key, label=label, icon=icon, available=available, reason=reason, eta=eta,
                           food=food, delivery=delivery, platform=platform, packaging=packaging, tax=tax,
                           total=food + delivery + platform + packaging + tax, note=note, slot=slot))

    # Regular Swiggy delivery (what students pay today) - used as the comparison baseline
    add("regular", "Regular delivery", ":material/delivery_dining:", open_now, "" if open_now else "Restaurant closed now",
        d["prep"] + 15 + round(r["dist"] * 6), regular_food,
        30 + (15 if r["dist"] > 1.5 else 0), 12, 15)

    # Campus Drop: batched delivery to a campus drop point at a fixed slot
    slot = None
    if r["campus_drop"]:
        options = [s for s in upcoming_slots(dt, d["prep"], 6) if is_open(r, s[1] - timedelta(minutes=20))]
        if slot_choice:
            options = [s for s in options if slot_text(*s, dt) == slot_choice] or options
        slot = options[0] if options else None
    add("campus_drop", "Campus Drop", ":material/local_shipping:", slot is not None,
        "" if slot else ("Not on Campus Drop" if not r["campus_drop"] else "No slot while open"),
        int((slot[1] - dt).total_seconds() // 60) if slot else 999, student_food, 5, 5, 10,
        note=f"Batched to your drop point at {slot_text(*slot, dt)}" if slot else "", slot=slot)

    # Pickup: no delivery fee, in-store price at partners
    add("pickup", "Pick up", ":material/directions_walk:", open_now and r["pickup"], "" if open_now else "Restaurant closed now",
        max(d["prep"], walk), student_food, 0, 3, 10,
        note=f"{walk} min walk · no delivery fee")

    # Dine in: in-store price, café slow-hour student price
    if r["dine_in"]:
        slow = r["type"] == "cafe" and in_slow_hours(r, dt)
        food = round(store * (1 - SLOW_HOUR_DISCOUNT)) if slow else store
        add("dine_in", "Dine in", ":material/chair:", open_now, "" if open_now else "Closed now", max(d["prep"], walk),
            food, 0, 0, 0, note="Student slow-hour price" if slow else f"{walk} min walk")
    return routes


def best_route(routes, time_limit=None):
    ok = [x for x in routes if x["available"] and x["key"] != "regular" and (time_limit is None or x["eta"] <= time_limit)]
    return min(ok, key=lambda x: x["total"]) if ok else None


def regular_total(routes):
    reg = next(x for x in routes if x["key"] == "regular")
    return reg["total"]


def days_left_in_month(dt: datetime) -> int:
    """Calendar days remaining in the month, including today."""
    return calendar.monthrange(dt.year, dt.month)[1] - dt.day + 1


def monthly_budget_overage(spent: int, budget: int, additional: int = 0) -> int:
    """Return how many whole rupees spending an additional amount would exceed the budget by."""
    return max(0, int(spent) + int(additional) - int(budget))


def cart_totals(items, prefix=""):
    """Price cart lines, charging delivery per restaurant and platform once per order."""
    food = packaging = tax = 0
    delivery_by_restaurant = {}
    platform = 0
    for item in items:
        quantity = int(item.get("quantity", 1))
        food += item[f"{prefix}food"] * quantity
        packaging += item[f"{prefix}packaging"] * quantity
        tax += item[f"{prefix}tax"] * quantity
        restaurant = DISHES[item["dish_id"]]["rest"]
        delivery = item[f"{prefix}delivery"]
        delivery_by_restaurant[restaurant] = max(delivery_by_restaurant.get(restaurant, 0), delivery)
        platform = max(platform, item[f"{prefix}platform"])
    delivery = sum(delivery_by_restaurant.values())
    return dict(food=food, delivery=delivery, platform=platform, packaging=packaging, tax=tax,
                total=food + delivery + platform + packaging + tax)


def split_shared_fee(total: int, people: int) -> list[int]:
    """Divide a whole-rupee fee evenly, distributing any remainder one rupee at a time."""
    if people <= 0:
        raise ValueError("people must be greater than zero")
    base, remainder = divmod(int(total), people)
    return [base + (i < remainder) for i in range(people)]


def group_campus_drop_slots(dish_id: str, dt: datetime, count: int = 10):
    dish = DISHES[dish_id]
    restaurant = RESTAURANTS[dish["rest"]]
    if not restaurant["campus_drop"]:
        return []
    return [
        slot for slot in upcoming_slots(dt, dish["prep"], count)
        if is_open(restaurant, slot[1] - timedelta(minutes=20))
    ]


def pickup_ready_at(dish_id: str, dt: datetime):
    dish = DISHES[dish_id]
    restaurant = RESTAURANTS[dish["rest"]]
    if not restaurant["pickup"]:
        return None

    walk = max(3, round(restaurant["dist"] * 12))
    eta = max(dish["prep"], walk)
    start = dt
    for _ in range(2):
        if not is_open(restaurant, start):
            start = dt.replace(hour=int(restaurant["open"]) % 24, minute=0, second=0, microsecond=0)
            if start <= dt:
                start += timedelta(days=1)
            while not is_open(restaurant, start):
                start += timedelta(days=1)
        ready_at = start + timedelta(minutes=eta)
        if is_open(restaurant, ready_at):
            return ready_at
        start = ready_at.replace(hour=int(restaurant["open"]) % 24, minute=0, second=0, microsecond=0)
        if start <= ready_at:
            start += timedelta(days=1)
    return None


def group_available_slots(dt: datetime, from_dt=None, to_dt=None):
    slots = set()
    for dish_id in DISHES:
        for _, slot_dt in group_campus_drop_slots(dish_id, dt):
            if (from_dt is None or slot_dt >= from_dt) and (to_dt is None or slot_dt <= to_dt):
                slots.add(slot_dt)
    return [
        (label, slot)
        for slot in sorted(slots)
        for label, hour, minute in CAMPUS_SLOTS
        if (slot.hour, slot.minute) == (hour, minute)
    ]


def group_eligible_dishes(
    dt: datetime,
    order_type: str,
    from_dt=None,
    to_dt=None,
    slot=None,
    restaurant_id=None,
):
    if order_type not in {"dine_out", "pickup", "campus_drop"}:
        raise ValueError(f"Unknown group order type: {order_type}")
    if order_type in {"pickup", "campus_drop"} and (from_dt is None or to_dt is None):
        raise ValueError("A time window is required for pickup and Campus Drop")
    if order_type == "dine_out" and restaurant_id is None:
        raise ValueError("A restaurant is required for dine-out orders")

    eligible = []
    for dish_id, dish in DISHES.items():
        if restaurant_id and dish["rest"] != restaurant_id:
            continue
        portions = ["Full", "Half"] if dish.get("half") else ["Full"]
        for portion in portions:
            routes = routes_for(dish_id, portion, dt)
            route_key = {"dine_out": "dine_in", "pickup": "pickup", "campus_drop": "campus_drop"}[order_type]
            route = next((candidate for candidate in routes if candidate["key"] == route_key), None)
            if route is None:
                continue

            if order_type == "dine_out":
                if route["available"]:
                    eligible.append(dict(dish_id=dish_id, portion=portion, route=route, ready_at=dt))
                continue

            if order_type == "pickup":
                ready_at = pickup_ready_at(dish_id, dt)
                if ready_at is not None:
                    route = dict(route, available=True, eta=int((ready_at - dt).total_seconds() // 60))
                if ready_at is not None and from_dt <= ready_at <= to_dt:
                    eligible.append(dict(dish_id=dish_id, portion=portion, route=route, ready_at=ready_at))
                continue

            selected_slot = next(
                (candidate for candidate in group_campus_drop_slots(dish_id, dt)
                 if candidate[1] == slot),
                None,
            )
            if selected_slot is None or not from_dt <= slot <= to_dt:
                continue
            route = dict(
                route,
                available=True,
                slot=selected_slot,
                eta=int((slot - dt).total_seconds() // 60),
                note=f"Batched to your drop point at {slot_text(*selected_slot, dt)}",
            )
            eligible.append(dict(dish_id=dish_id, portion=portion, route=route, ready_at=slot))
    return eligible


def group_order_totals(items, order_type: str, dt: datetime, slot=None):
    if order_type not in {"dine_out", "pickup", "campus_drop"}:
        raise ValueError(f"Unknown group order type: {order_type}")

    rows = {}
    totals = dict(food=0, delivery=0, platform=0, packaging=0, tax=0, regular_total=0)
    restaurant_ids = set()
    for item in items:
        dish_id = item["dish_id"]
        dish = DISHES[dish_id]
        restaurant_ids.add(dish["rest"])
        if order_type == "dine_out" and len(restaurant_ids) > 1:
            raise ValueError("Dine-out group orders must use one restaurant")
        routes = routes_for(dish_id, item["portion"], dt)
        route_key = {"dine_out": "dine_in", "pickup": "pickup", "campus_drop": "campus_drop"}[order_type]
        route = next((candidate for candidate in routes if candidate["key"] == route_key), None)
        if route is None:
            raise ValueError(f"{dish['name']} is not available for {order_type}")
        if order_type == "campus_drop":
            selected_slot = next(
                (candidate for candidate in group_campus_drop_slots(dish_id, dt)
                 if candidate[1] == slot),
                None,
            )
            if selected_slot is None:
                raise ValueError(f"{dish['name']} cannot arrive at the selected Campus Drop slot")
        elif order_type == "pickup":
            ready_at = pickup_ready_at(dish_id, dt)
            if ready_at is None:
                raise ValueError(f"{dish['name']} is not available for pickup")
            route = dict(route, available=True, eta=int((ready_at - dt).total_seconds() // 60))
        elif not route["available"]:
            raise ValueError(f"{dish['name']} is not available for {order_type}")

        quantity = int(item.get("quantity", 1))
        member = item["member"]
        base = (route["food"] + route["packaging"] + route["tax"]) * quantity
        row = rows.setdefault(member, dict(items=[], amount=0, base=0, shared_fee=0))
        row["items"].append(dish["name"])
        row["base"] += base
        totals["food"] += route["food"] * quantity
        totals["packaging"] += route["packaging"] * quantity
        totals["tax"] += route["tax"] * quantity
        totals["delivery"] = max(totals["delivery"], route["delivery"])
        totals["platform"] = max(totals["platform"], route["platform"])
        totals["regular_total"] += regular_total(routes) * quantity

    members = list(rows)
    fee_shares = split_shared_fee(totals["delivery"] + totals["platform"], len(members)) if members else []
    for member, fee_share in zip(members, fee_shares):
        rows[member]["shared_fee"] = fee_share
        rows[member]["amount"] = rows[member]["base"] + fee_share
    totals["total"] = totals["food"] + totals["delivery"] + totals["platform"] + totals["packaging"] + totals["tax"]
    totals["rows"] = rows
    totals["shares"] = {member: row["amount"] for member, row in rows.items()}
    return totals


def window_routes(dish_id: str, portion: str, dt: datetime, from_dt: datetime, to_dt: datetime, routes=None):
    """Routes that can have the dish ready inside [from_dt, to_dt].

    Pickup / dine in / delivery can be scheduled: if the food would be ready before the window opens,
    the order is placed later so it is ready at the window start (the restaurant must be open then).
    Campus Drop uses the first slot that falls inside the window. Each returned route has `ready_at`.
    """
    d = DISHES[dish_id]
    r = RESTAURANTS[d["rest"]]
    routes = routes or routes_for(dish_id, portion, dt)
    out = []
    for rt in routes:
        if rt["key"] == "campus_drop":
            if not r["campus_drop"]:
                continue
            for label, slot in upcoming_slots(dt, d["prep"], 12):
                if from_dt <= slot <= to_dt and is_open(r, slot - timedelta(minutes=20)):
                    drop = next(x for x in routes_for(dish_id, portion, dt, slot_choice=slot_text(label, slot, dt))
                                if x["key"] == "campus_drop")
                    if drop["available"] and drop["slot"] and drop["slot"][1] == slot:
                        out.append(dict(drop, ready_at=slot, scheduled=True))
                        break
            continue
        ready = dt + timedelta(minutes=rt["eta"])
        chosen, scheduled = rt, False
        if ready < from_dt:
            order_at = from_dt - timedelta(minutes=rt["eta"])
            later = next(x for x in routes_for(dish_id, portion, order_at) if x["key"] == rt["key"])
            if not later["available"]:
                continue
            chosen, ready, scheduled = later, order_at + timedelta(minutes=later["eta"]), True
        elif not rt["available"]:
            continue
        if from_dt <= ready <= to_dt:
            out.append(dict(chosen, ready_at=ready, scheduled=scheduled))
    return out


# ---------------- Structured search ----------------
def search(filters: dict, dt: datetime, only_in_budget: bool = False):
    budget = filters.get("budget")
    from_dt = filters["from_dt"]
    to_dt = filters["to_dt"]
    distance = filters["distance"]
    veg = filters["veg"]
    results = []
    for did, d in DISHES.items():
        rest = RESTAURANTS[d["rest"]]
        if rest["dist"] > distance:
            continue
        if veg and not d["veg"]:
            continue
        for portion in (["Half", "Full"] if d.get("half") else ["Full"]):
            routes = routes_for(did, portion, dt)
            qualifying = window_routes(did, portion, dt, from_dt, to_dt, routes)
            if not qualifying:
                continue
            best = min(qualifying, key=lambda x: x["total"])
            if not best:
                continue
            over = best["total"] - budget if budget is not None else 0
            if only_in_budget and budget is not None and over > 0:
                continue
            results.append(dict(dish_id=did, portion=portion, best=best, regular=regular_total(routes),
                                over=over, budget=budget, time_limit=None))
    # rank: within budget first, then student rating, then price
    results.sort(key=lambda x: (x["over"] > 0, -DISHES[x["dish_id"]]["rating"], x["best"]["total"]))
    # keep one portion per dish (the cheapest within budget)
    seen, out = set(), []
    for r in results:
        if r["dish_id"] in seen:
            continue
        seen.add(r["dish_id"])
        out.append(r)
    return out, budget, None


def week_plan(total_budget: int, dt: datetime, veg=False):
    """Five weekday lunches via the 1 PM Campus Drop slot, cheapest well-rated options, within budget."""
    lunch_time = dt.replace(hour=12, minute=0)
    cands = []
    for did, d in DISHES.items():
        if "lunch" not in d["meal"] or (veg and not d["veg"]):
            continue
        portion = "Half" if d.get("half") else "Full"
        routes = routes_for(did, portion, lunch_time)
        cd = next(r for r in routes if r["key"] == "campus_drop")
        if cd["available"]:
            cands.append((cd["total"], -d["rating"], did, portion))
    per_day = total_budget / 5

    def pick(order):
        chosen, used = [], set()
        for total, _, did, portion in order:
            if DISHES[did]["rest"] in used:
                continue
            chosen.append(dict(dish_id=did, portion=portion, total=total))
            used.add(DISHES[did]["rest"])
            if len(chosen) == 5:
                break
        return chosen

    # Prefer variety close to the per-day budget; fall back to the cheapest mix if that overshoots
    picks = pick(sorted(cands, key=lambda c: (abs(c[0] - per_day * 0.9), c[1])))
    if sum(p["total"] for p in picks) > total_budget:
        picks = pick(sorted(cands))
    days = ["Mon", "Tue", "Wed", "Thu", "Fri"]
    return [dict(day=days[i], **p) for i, p in enumerate(sorted(picks, key=lambda p: p["total"]))]


def cafes_for_hangout(meet_dt: datetime, radius_km: float, people: int):
    out = []
    for rid, r in RESTAURANTS.items():
        if not r["dine_in"] or r["dist"] > radius_km or not is_open(r, meet_dt):
            continue
        cap = r.get("tables", 4)
        busy = (meet_dt.hour * 7 + len(r["name"])) % max(cap, 1)   # deterministic "live" availability
        free = max(0, cap - busy) if (13 <= meet_dt.hour <= 14 or 19 <= meet_dt.hour <= 21) else max(1, cap - busy // 2)
        seats_ok = free >= max(1, -(-people // 4))
        out.append(dict(rid=rid, free=free, seats_ok=seats_ok, slow=in_slow_hours(r, meet_dt)))
    out.sort(key=lambda c: (not c["seats_ok"], not c["slow"], RESTAURANTS[c["rid"]]["dist"]))
    return out
