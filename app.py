"""Swiggy Campus mode — concept prototype (Swiggy Food For Thought 2.0).
Not an official Swiggy product. No real orders or payments are made."""
import html
import random
import requests
from datetime import datetime, timedelta

import streamlit as st
import streamlit.components.v1 as components
import folium
from streamlit_folium import st_folium

import activity_log as al
from theme import theme_css
from data import (CAMPUS_SLOTS, COLLEGES, COLLEGE_DROP_POINTS, DISHES, FEATURES, RESTAURANTS, REVIEWS,
                  DEFAULT_REVIEWS)
from logic import (best_route, cafes_for_hangout, group_available_slots, group_eligible_dishes,
                   group_order_totals, now_ist, regular_total, routes_for, search, cart_totals,
                   clock_text, days_left_in_month, monthly_budget_overage, slot_text, upcoming_slots,
                   week_plan, is_open)

st.set_page_config(page_title="Food For Thought · Campus food studio", page_icon=":material/restaurant:", layout="wide",
                   initial_sidebar_state="collapsed")



# ------------------------------------------------------------------ state
def init_state():
    d = dict(page="login", nickname="", verified=False, query="", parsed=None, sel=None, cart=[], orders=[],
             month_budget=4000, already_spent=0, college="", other_college="",
             drop_point=COLLEGE_DROP_POINTS["NMIMS MPSTME (Vile Parle)"][1], demo_hour=None,
             drop_slot=None,
             only_in_budget=False, group=None, last_saved=0, feedback_done=False, feedback_required=False,
             feedback_form_open=False, search_filters=None, walkthrough_completed=False,
             walkthrough_step=0, walkthrough_return="home", search_mode="solo", search_people=2, theme="dark",
             features_seen=set(), hide_checklist=False, last_order=None)
    for k, v in d.items():
        st.session_state.setdefault(k, v)


init_state()
if st.session_state.orders and not st.session_state.feedback_done:
    st.session_state.feedback_required = True
S = st.session_state
st.markdown(theme_css(S.theme), unsafe_allow_html=True)


def _apply_theme_toggle(key):
    S.theme = "dark" if st.session_state.get(key) else "light"
    al.log("change_theme", S.theme)


def theme_switch(key):
    st.toggle("Dark mode", value=S.theme == "dark", key=key, on_change=_apply_theme_toggle, args=(key,),
              help="Switch between dark and light mode.")


if (S.nickname and not S.walkthrough_completed and not S.feedback_required
        and S.page not in ("login", "verify", "walkthrough")):
    S.walkthrough_return = S.page
    S.page = "walkthrough"


def now():
    return now_ist(S.demo_hour)


def go(page, **kw):
    S.page = page
    for k, v in kw.items():
        S[k] = v
    if page in ("drop", "group", "map", "plan", "budget", "results"):
        S.features_seen.add(page)
    al.log("open_screen", page, screens_visited=page)


def choose_group_mode(order_mode):
    group = S.group or dict(name="My group", members=["You"], items=[], search_filters=None)
    group.update(order_mode=order_mode, fulfillment=None, items=[], slot=None, window_override=None)
    S.group = group
    st.session_state["grp_fulfillment"] = None
    st.session_state["grp_cd_slot"] = None
    st.session_state["grp_dine_venue"] = None
    st.session_state["group_drop_point"] = None
    go("group")


def use_next_group_slot(slot):
    group = S.group
    group["window_override"] = (slot, slot)
    label = next(label for label, hour, minute in CAMPUS_SLOTS if (slot.hour, slot.minute) == (hour, minute))
    group["slot"] = slot_text(label, slot, now())
    st.session_state["grp_cd_slot"] = group["slot"]


def reset_group_window():
    S.group.pop("window_override", None)
    S.group["slot"] = None
    st.session_state["grp_cd_slot"] = None


def switch_group_to_pickup():
    st.session_state["grp_fulfillment"] = "Pick up"


def open_walkthrough():
    S.walkthrough_step = 0
    S.walkthrough_return = S.page
    go("walkthrough")


def page_intro(title, instruction):
    st.markdown(f"<div class='section-tag'>/ {html.escape(title)}</div>", unsafe_allow_html=True)
    st.caption(instruction)


def month_spent():
    return S.already_spent + sum(o.get("budget_total", 0 if o.get("group") else o["total"]) for o in S.orders)


def show_budget_update_button(key):
    st.button("Update monthly budget", key=key, on_click=go, args=("budget",),
              help="Change your monthly food budget.")


def show_used_budget_banner(key):
    spent = month_spent()
    if spent < S.month_budget:
        return False
    current_overage = monthly_budget_overage(spent, S.month_budget)
    message = "You've used your monthly budget"
    if current_overage:
        message += f" — you're over by {rupees(current_overage)}"
    st.warning(message + ". Search is still available; results are sorted cheapest first.")
    show_budget_update_button(key)
    return True


def veg_dot(d):
    return f"<span class='{'veg' if d['veg'] else 'nonveg'}'></span>"


def rupees(x):
    return f"₹{int(round(x))}"


def college_label():
    if S.college == "Other":
        return S.other_college.strip() or "Other"
    return S.college


def topbar(subtitle=None):
    who = ""
    if S.nickname:
        tick = " <span class='chip g'>Verified</span>" if S.verified else ""
        who = f"Hi {html.escape(S.nickname)}{tick} · {html.escape(college_label())}"
    with st.container(key="topctl"):
        brand, ctl_help, ctl_theme = st.columns([5, 0.7, 1.4], vertical_alignment="center")
    brand.markdown(f"<div class='topbar'><div><div class='t'>Food For Thought <span class='pill'>prototype</span></div>"
                   f"<div class='s'>{who}</div></div></div>", unsafe_allow_html=True)
    with ctl_help:
        if S.page not in ("login", "verify", "walkthrough"):
            st.button("Help", key="walkthrough_help", icon=nav_icon("help"), help="How this app works",
                      on_click=open_walkthrough)
    with ctl_theme:
        theme_switch("theme_toggle")
    if subtitle:
        st.caption(subtitle)


def campus_settings():
    """Change campus (shown on the Budget & settings page)."""
    current_index = COLLEGES.index(S.college) if S.college in COLLEGES else 0
    chosen = st.selectbox("Your college", COLLEGES, index=current_index, key="change_college",
                          help="Used for nearby restaurants and Campus Drop points.")
    if chosen == "Other":
        other = st.text_input("College name", value=S.other_college, max_chars=80, key="change_other_college")
        if other != S.other_college:
            S.other_college = other
            al.set_field("college", college_label(), flush=False)
    if chosen != S.college:
        S.college = chosen
        S.other_college = "" if chosen != "Other" else S.other_college
        S.drop_point = COLLEGE_DROP_POINTS[chosen][0]
        st.session_state["group_drop_point"] = None
        S.cart = []
        S.group = None
        al.log("change_college", college_label(), college=college_label())
        st.toast("Campus changed. Cart and group cleared.")
        st.rerun()


def cart_label():
    """'Cart' when empty, otherwise 'Cart (n)' with the total number of items (quantities included)."""
    count = sum(int(it.get("quantity", 1)) for it in S.cart)
    return f"Cart ({count})" if count else "Cart"




def nav_icon(name):
    """Material icon shortcode for a named action, defined in one place."""
    return {
        "home": ":material/home:",
        "map": ":material/map:",
        "group": ":material/group:",
        "budget": ":material/account_balance_wallet:",
        "cart": ":material/shopping_cart:",
        "feedback": ":material/rate_review:",
        "search": ":material/search:",
        "weekly_plan": ":material/calendar_month:",
        "arrow_back": ":material/arrow_back:",
        "arrow_forward": ":material/arrow_forward:",
        "add": ":material/add:",
        "check_circle": ":material/check_circle:",
        "close": ":material/close:",
        "local_dining": ":material/local_dining:",
        "local_shipping": ":material/local_shipping:",
        "drop": ":material/local_shipping:",
        "location_on": ":material/location_on:",
        "schedule": ":material/schedule:",
        "menu": ":material/menu:",
        "help": ":material/help:",
    }.get(name, "")


def navbar():
    with st.container(key="navbar"):
        cols = st.columns(6)
        primary = [
            ("Home", "home", nav_icon("home")),
            ("Campus Drop", "drop", nav_icon("drop")),
            ("Friends", "group", nav_icon("group")),
            ("Map", "map", nav_icon("map")),
            (cart_label(), "cart", nav_icon("cart")),
        ]
        for c, (label, page, icon) in zip(cols[:5], primary):
            active = S.page == page or (page == "group" and S.page == "hangout")
            c.button(label, key=f"nav_{page}", icon=icon, on_click=go, args=(page,),
                     type="primary" if active else "secondary")
        with cols[5]:
            with st.popover("More", icon=nav_icon("menu"), key="nav_more"):
                st.caption("More")
                for label, page, icon in [
                    ("Budget", "budget", nav_icon("budget")),
                    ("Weekly plan", "plan", nav_icon("weekly_plan")),
                    ("Feedback", "feedback", nav_icon("feedback")),
                    ("How it works", "walkthrough", nav_icon("help")),
                ]:
                    active = S.page == page or (page == "group" and S.page == "hangout")
                    st.button(label, key=f"nav_{page}_more", icon=icon, on_click=go, args=(page,),
                              type="primary" if active else "secondary")


def context_strip():
    """One compact row of 3 tappable context chips: drop point, next slot, budget left."""
    now_dt = now()
    slots = upcoming_slots(now_dt, 10, 1)
    if slots:
        slot_label, slot_dt = slots[0]
        next_drop = slot_text(slot_label, slot_dt, now_dt)
    else:
        next_drop = "No more drops today"
    left = S.month_budget - month_spent()
    with st.container(key="contextstrip"):
        cols = st.columns(3)
        c, n, b = cols
        c.button(f"Delivering to: {html.escape(S.drop_point)}", key="ctx_drop_to",
                 icon=nav_icon("location_on"), on_click=go, args=("drop",), width="stretch", type="secondary")
        n.button(f"Next drop: {next_drop}", key="ctx_drop_next",
                 icon=nav_icon("schedule"), on_click=go, args=("drop",), width="stretch", type="secondary")
        b.button(f"Budget left: {rupees(left)}", key="ctx_budget",
                 icon=nav_icon("account_balance_wallet"), on_click=go, args=("budget",), width="stretch", type="secondary")


def budget_meter():
    spent, cap = month_spent(), S.month_budget
    pct = min(spent / cap, 1.0) if cap else 0
    left = cap - spent
    st.progress(pct, text=f"This month: {rupees(spent)} of {rupees(cap)} · {rupees(max(left, 0))} left")
    if left < 0:
        st.markdown(f"<span class='chip r'>Over monthly budget by {rupees(-left)}</span>", unsafe_allow_html=True)
    elif pct >= 0.8:
        st.markdown("<span class='chip r'>You've used 80%+ of this month's food budget</span>", unsafe_allow_html=True)


def fee_breakdown(rt):
    st.markdown(
        f"<div class='sub'>Food {rupees(rt['food'])} · Delivery {rupees(rt['delivery'])} · Platform {rupees(rt['platform'])}"
        f" · Packaging {rupees(rt['packaging'])} · Taxes {rupees(rt['tax'])}</div>"
        "<div class='small'>All-in means the price includes all fees and taxes.</div>", unsafe_allow_html=True)


# ------------------------------------------------------------------ pages
def page_login():
    with st.container(key="topctl"):
        brand, ctl_theme = st.columns([4, 1.8], vertical_alignment="center")
    brand.markdown("<div class='topbar'><div><div class='t'>Food For Thought <span class='pill'>prototype</span></div>"
                   "<div class='s'>A student food app concept for Swiggy</div></div></div>", unsafe_allow_html=True)
    with ctl_theme:
        theme_switch("theme_toggle_login")
    left, right = st.columns([1.05, .95], gap="large", vertical_alignment="center")
    with left:
        st.markdown("<div class='hero-kicker'>THE CAMPUS FOOD EXPERIENCE</div>"
                    "<div class='hero-title'>Good food.<br><em>Smarter</em> spending.</div>"
                    "<div class='hero-copy'>Discover affordable meals around campus, compare the real price and make every food break count.</div>",
                    unsafe_allow_html=True)
        st.markdown("<div class='feature-strip'>"
                    "<div class='feature-tile'><b>Find nearby</b><span>Explore campus food spots on one map.</span></div>"
                    "<div class='feature-tile'><b>Spend smarter</b><span>Compare transparent all-in prices.</span></div>"
                    "<div class='feature-tile'><b>Eat together</b><span>Plan group orders and split bills.</span></div>"
                    "</div>", unsafe_allow_html=True)
    with right:
        st.markdown("<div class='hero-visual'><div class='hero-visual-label'><div><span>GOOD FOOD, CLOSE BY</span><strong>Your next campus favourite.</strong></div><span>F.F.T.</span></div></div>",
                    unsafe_allow_html=True)
    st.markdown("<div class='prototype-note'><b>Prototype note:</b> This is a student-made concept, not the official Swiggy app. Restaurant names, prices, reviews and map pins are illustrative sample data. No real orders or payments are made. We record prototype interactions and feedback against the name you enter. Please do not enter any other personal details.</div>",
                unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown("### Get started (takes 3 minutes)")
        st.caption("Enter your name and your campus, then try ordering a meal. Tell us what you think at the end.")
        with st.form("login", border=False):
            nick = st.text_input("Your name", max_chars=40, placeholder="e.g. Riya",
                                 help="Shown on any dish reviews you write.")
            college_choice = st.selectbox("Your college", ["Select a college"] + COLLEGES,
                                          help="This helps show nearby restaurants and campus drop points.")
            other_college = ""
            if college_choice == "Other":
                other_college = st.text_input("College name", max_chars=80, placeholder="Enter your college",
                                              help="Enter the college or campus you attend.")
            agree = st.checkbox("I understand this is a prototype and agree to my taps and feedback being recorded",
                                help="Your name, taps and feedback are stored for prototype research.")
            ok = st.form_submit_button("Continue to Food For Thought", type="primary")
    if ok:
        if not nick.strip():
            st.error("Please enter your name.")
        elif college_choice == "Select a college":
            st.error("Please select your college.")
        elif college_choice == "Other" and not other_college.strip():
            st.error("Please enter your college name.")
        elif not agree:
            st.error("Please tick the box to continue.")
        else:
            S.nickname = nick.strip()
            S.college = college_choice
            S.other_college = other_college.strip()
            S.drop_point = COLLEGE_DROP_POINTS[college_choice][0]
            al.set_field("nickname", S.nickname, flush=False)
            al.set_field("college", college_label(), flush=False)
            al.log("sign_in", S.nickname, college=college_label())
            go("verify")
            st.rerun()


def page_verify():
    topbar()
    page_intro("Verify your student status", "Simulated verification — nothing is uploaded. Verified students get student prices, Campus Drop and a verified mark on reviews.")
    with st.container(border=True, key="verify_card"):
        st.markdown("## Verify your student status (simulated)")
        st.caption("In the real app you'd verify once with your college email. Verified students get student prices, "
                   "Campus Drop and a verified mark on their reviews.")
        st.markdown("A short tour follows.")
        c1, c2 = st.columns(2)
        if c1.button("Verify & start", type="primary", icon=nav_icon("check_circle"), key="verify_btn"):
            S.verified = True
            S.walkthrough_completed = False
            S.walkthrough_step = 0
            al.log("verify_student", "simulated", student_verified="yes")
            S.walkthrough_return = "home"
            go("walkthrough")
            st.rerun()
        if c2.button("Skip for now", key="verify_skip"):
            S.verified = False
            S.walkthrough_completed = False
            S.walkthrough_step = 0
            al.log("verify_skipped", student_verified="skipped")
            S.walkthrough_return = "home"
            go("walkthrough")
            st.rerun()


WALKTHROUGH_STEPS = [
    ("Search by budget and time",
     "Tell us your budget and when you need food. Every price includes all fees.",
     ":material/search:", "home"),
    ("Campus Drop to your hostel",
     "Pick a time slot, choose your hostel shelf and collect your food. Cheaper than delivery. Order ahead for tomorrow.",
     ":material/local_shipping:", "drop"),
    ("Eat with friends",
     "Split the bill; fees are shared fairly.",
     ":material/group:", "group"),
    ("Find food on the map",
     "Real places around your campus.",
     ":material/map:", "map"),
    ("Stay within your budget",
     "A monthly budget and a weekly lunch plan.",
     ":material/account_balance_wallet:", "budget"),
]


def page_walkthrough():
    topbar()
    page_intro("How it works", "A short visual tour of the main features. Skip it any time, and reopen it from Help.")
    steps = list(WALKTHROUGH_STEPS)
    index = max(0, min(S.walkthrough_step, len(steps) - 1))
    title, text, icon, page = steps[index]
    st.progress((index + 1) / len(steps), text=f"Step {index + 1} of {len(steps)}")
    with st.container(border=True, key="walkthrough_card"):
        st.markdown(f"## {icon}")
        st.markdown(f"### {title}")
        st.write(text)
    with st.container(key="walkthrough_actions"):
        if st.button("Try it now", key="walkthrough_try", icon=nav_icon("arrow_forward"), type="secondary",
                    help="Finish the tour and open this feature.", width="stretch"):
            S.walkthrough_completed = True
            go(page)
            st.rerun()
        next_col, skip_col = st.columns([2, 1])
        if next_col.button("Next", type="primary", key="walkthrough_next", help="Go to the next guide step.",
                          width="stretch"):
            if index + 1 < len(steps):
                S.walkthrough_step = index + 1
                st.rerun()
            else:
                S.walkthrough_completed = True
                go(S.walkthrough_return or "home")
                st.rerun()
        if skip_col.button("Skip", key="walkthrough_skip", help="Close the guide and go to the app.",
                       width="stretch"):
            S.walkthrough_completed = True
            go(S.walkthrough_return or "home")
            st.rerun()


TIME_PRESETS = [("asap", "As soon as possible"), ("1h", "Within 1 hour"), ("2h", "Within 2 hours"),
                ("breakfast", "Breakfast · 8:00–10:00"), ("lunch", "Lunch · 12:30–2:00"),
                ("snacks", "Snacks · 4:00–6:00"), ("dinner", "Dinner · 7:30–9:30"),
                ("late", "Late night · 10:30–12:00"), ("custom", "Pick a time…")]
MEAL_WINDOWS = {"breakfast": ((8, 0), (10, 0)), "lunch": ((12, 30), (14, 0)), "snacks": ((16, 0), (18, 0)),
                "dinner": ((19, 30), (21, 30)), "late": ((22, 30), (24, 0))}


def _at(day, hour, minute):
    return day.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(hours=hour, minutes=minute)


def time_window(preset, base, custom=None):
    """(from_dt, to_dt, label) for a preset. Meal windows that already ended today move to tomorrow."""
    if preset == "asap":
        return base, base + timedelta(minutes=45), "next 45 min"
    if preset in ("1h", "2h"):
        hours = 1 if preset == "1h" else 2
        return base, base + timedelta(hours=hours), f"next {hours} hour{'s' if hours > 1 else ''}"
    if preset == "custom":
        start, end = custom
        f, t = _at(base, *hm(start)), _at(base, *hm(end))
        if t <= base:
            f, t = f + timedelta(days=1), t + timedelta(days=1)
        return max(f, base), t, f"{clock_text(f)}–{clock_text(t)}"
    (fh, fm), (th, tm) = MEAL_WINDOWS[preset]
    f, t = _at(base, fh, fm), _at(base, th, tm)
    day = "today"
    if t <= base:
        f, t, day = f + timedelta(days=1), t + timedelta(days=1), "tomorrow"
    return max(f, base), t, f"{dict(TIME_PRESETS)[preset].split(' · ')[0].lower()} {day}"


def _hm_label(h, m):
    if h == 24:
        return "Midnight"
    suffix = "AM" if h < 12 else "PM"
    return f"{(h - 1) % 12 + 1}:{m:02d} {suffix}"


# Custom time choices from 7:00 AM to midnight in 30-minute steps: label -> (hour, minute)
CUSTOM_TIMES = {_hm_label(h, m): (h, m) for h in range(7, 24) for m in (0, 30)}
CUSTOM_TIMES["Midnight"] = (24, 0)


def custom_time_options():
    return list(CUSTOM_TIMES)


def hm(label):
    return CUSTOM_TIMES[label]


def run_home_search(preset, custom, budget, people, distance, veg):
    base = now()
    from_dt, to_dt, label = time_window(preset, base, custom)
    if to_dt <= from_dt:
        st.error("The end time must be after the start time.")
        return
    filters = dict(budget=int(budget), people=int(people), from_dt=from_dt, to_dt=to_dt,
                   distance=float(distance), veg=bool(veg), when=label)
    S.search_filters = filters
    al.log("search", f"budget={budget}; when={label}; people={people}; distance={distance}; veg={veg}",
           searches_count=1,
           search_queries=f"₹{int(budget)}; {label}; {people} people; {distance:g} km; {'veg only' if veg else 'all'}")
    if int(people) > 1:
        S.group = dict(name="My group", members=["You"] + [f"Friend {i}" for i in range(1, int(people))],
                       items=[], slot=None, search_filters=filters)
        go("group")
    else:
        go("results")
    st.rerun()


CHECKLIST_ITEMS = [
    ("drop", "Choose a Campus Drop slot"),
    ("results", "Search for food"),
    ("group", "Plan a group order"),
    ("map", "Open the Food Map"),
    ("plan", "Plan your week"),
]


def hide_checklist():
    S.hide_checklist = True


def open_checklist_item(key):
    if key == "results" and not S.search_filters:
        S._scroll_search = True
        go("home")
    else:
        go(key)


def render_checklist():
    if S.hide_checklist:
        return
    with st.container(border=True, key="checklist_card"):
        st.markdown("### Try these in the prototype")
        done = sum(1 for key, _ in CHECKLIST_ITEMS if key in S.features_seen)
        meta, hide = st.columns([4, 1.2])
        meta.caption(f"{done} of 5 done")
        if done == len(CHECKLIST_ITEMS):
            meta.success("You've tried every headline feature. Thank you!")
            st.button("Share feedback", key="checklist_feedback", icon=nav_icon("feedback"),
                      on_click=go, args=("feedback",), type="primary", width="stretch")
        hide.button("Hide", key="checklist_hide", icon=nav_icon("close"), help="Hide this checklist.",
                    on_click=hide_checklist)
        for key, label in CHECKLIST_ITEMS:
            icon = ":material/check_circle:" if key in S.features_seen else ":material/radio_button_unchecked:"
            st.button(label, key=f"checklist_{key}", icon=icon, on_click=open_checklist_item, args=(key,),
                      type="secondary", width="stretch", help="Open this feature to try it.")


def page_home():
    topbar()
    navbar()
    context_strip()
    st.markdown(f"## What are you eating{', ' + html.escape(S.nickname) if S.nickname else ''}?")
    st.caption("Tell us your budget and when you need food. Every price we show includes all fees.")
    show_used_budget_banner("home_budget_update_used")

    next_slots = upcoming_slots(now(), 10, 1)
    next_drop_text = slot_text(next_slots[0][0], next_slots[0][1], now()) if next_slots else "soon"

    def focus_search_card():
        S._scroll_search = True
        go("home")

    def render_tile(col, key, title, icon, line, page, badge=False):
        with col:
            with st.container(border=True, key=f"tile_{key}"):
                head = f"**{title}**"
                if badge:
                    head += " <span class='pill'>Popular</span>"
                st.markdown(head, unsafe_allow_html=True)
                st.caption(line)
                label = "Search food" if key == "find_food" else title
                if key == "find_food":
                    st.button(label, key=f"tile_{key}_btn", icon=icon, on_click=focus_search_card,
                              width="stretch")
                else:
                    st.button(label, key=f"tile_{key}_btn", icon=icon, on_click=go, args=(page,),
                              width="stretch")

    st.markdown("#### Quick start")
    tiles = [
        ("campus_drop", "Campus Drop", ":material/local_shipping:",
         f"Get food at your hostel at a fixed time. Next: {next_drop_text}", "drop", True),
        ("find_food", "Find food", ":material/search:", "Search by budget and time", "home", False),
        ("group", "Eat with friends", ":material/group:", "Split the bill automatically", "group", False),
        ("map", "Food map", ":material/map:", "Find food places near campus", "map", False),
        ("plan", "Weekly lunches", ":material/calendar_month:", "Plan five lunches within a budget", "plan", False),
    ]
    with st.container(key="tile_grid"):
        row1 = st.columns(3)
        for col, (key, title, icon, line, page, badge) in zip(row1, tiles[:3]):
            render_tile(col, key, title, icon, line, page, badge)
        row2 = st.columns(3)
        for col, (key, title, icon, line, page, badge) in zip(row2, tiles[3:]):
            render_tile(col, key, title, icon, line, page, badge)

    prefs = S.setdefault("home_prefs", dict(who="Just me", people=2, budget=150, when="asap",
                                             start=None, end=None, distance=2.0, veg=False))

    def remember(field, key):
        prefs[field] = st.session_state[key]

    with st.container(border=True, key="search_card"):
        st.markdown('<div id="home-search-card"></div>', unsafe_allow_html=True)
        who_options = ["Just me", "Me and friends"]
        who = st.radio("Who's eating?", who_options, horizontal=True, key="home_who",
                       index=who_options.index(prefs["who"]), on_change=remember, args=("who", "home_who"))
        S.search_mode = "solo" if who == "Just me" else "friends"
        people = 1
        if S.search_mode == "friends":
            people = st.number_input("How many people (including you)?", min_value=2, max_value=12, step=1,
                                     value=int(prefs["people"]), key="home_people",
                                     on_change=remember, args=("people", "home_people"))
        budget = st.slider("Budget per person", 50, 500, int(prefs["budget"]), step=10, format="₹%d",
                           key="home_budget", on_change=remember, args=("budget", "home_budget"))
        preset_keys = [k for k, _ in TIME_PRESETS]
        preset = st.selectbox("When do you want it?", preset_keys, index=preset_keys.index(prefs["when"]),
                              format_func=lambda k: dict(TIME_PRESETS)[k], key="home_when",
                              on_change=remember, args=("when", "home_when"))
        custom = None
        if preset == "custom":
            opts = custom_time_options()
            default_start = prefs["start"] or next((o for o in opts[:-1] if hm(o) >= (now().hour + 1, 0)), opts[0])
            c1, c2 = st.columns(2)
            start = c1.selectbox("From", opts[:-1], index=opts[:-1].index(default_start),
                                 key="home_from", on_change=remember, args=("start", "home_from"))
            end_opts = [o for o in opts if hm(o) > hm(start)]
            default_end = prefs["end"] if prefs["end"] in end_opts else end_opts[min(3, len(end_opts) - 1)]
            end = c2.selectbox("To", end_opts, index=end_opts.index(default_end),
                               key="home_to", on_change=remember, args=("end", "home_to"))
            custom = (start, end)
        distances = [0.5, 1.0, 2.0]
        distance = st.radio("How far can you go?", distances, index=distances.index(prefs["distance"]),
                            horizontal=True, key="home_distance", format_func=lambda km: f"{km:g} km",
                            on_change=remember, args=("distance", "home_distance"))
        veg = st.toggle("Veg only", value=prefs["veg"], key="home_veg", on_change=remember, args=("veg", "home_veg"))
        if st.button("Search food", type="primary", icon=nav_icon("search"), key="home_search"):
            run_home_search(preset, custom, budget, people, distance, veg)

    if S.pop("_scroll_search", False):
        components.html(
            '<script>setTimeout(() => { const el = document.getElementById("home-search-card"); if (el) el.scrollIntoView({ behavior: "smooth", block: "start" }); }, 0);</script>',
            height=0,
        )

    render_checklist()

    base = now()
    home_filters = dict(budget=None, people=1, from_dt=base,
                        to_dt=base + timedelta(hours=6), distance=2.0, veg=False)
    res, _, _ = search(home_filters, base)
    st.markdown("### Top picks near you")
    st.caption("Highly rated by students, open in the next few hours. Prices are all-in.")
    if res:
        render_result_grid(res[:4], prefix="home", show_budget=False)
    else:
        st.info("Nothing nearby is open right now. Try searching for a later time.")

    with st.expander("Try a different time of day (demo)"):
        st.caption("See Campus Drop slots, cafe slow hours and late-night options at other times.")
        if S.demo_hour is not None:
            st.markdown(f"<span class='chip b'>Demo time: {clock_text(now())}</span>", unsafe_allow_html=True)
        hours = {"Now": None, "8 AM": 8, "1 PM": 13, "4 PM": 16, "9 PM": 21, "1 AM": 1}
        current = next((label for label, hour in hours.items() if hour == S.demo_hour), "Now")
        choice = st.radio("Time", list(hours), index=list(hours).index(current), horizontal=True,
                          key="demo_time", help="Preview opening hours and Campus Drop slots at another time.")
        if hours[choice] != S.demo_hour:
            S.demo_hour = hours[choice]
            al.log("demo_time", choice)
            st.rerun()


def drop_result_card(r, rt, slot_label):
    d = DISHES[r["dish_id"]]
    rest = RESTAURANTS[d["rest"]]
    portion = f" · {r['portion']} portion" if d.get("half") else ""
    saved = r["regular"] - rt["total"]
    with st.container(border=True):
        st.markdown(f"<div class='dish'>{veg_dot(d)}{d['name']}</div>"
                    f"<div class='sub'>{rest['name']} · {rest['dist']} km{portion}</div>"
                    f"<div class='sub'>Rating {d['rating']} / 5 from {d['n']} students</div>",
                    unsafe_allow_html=True)
        st.markdown(f"<span class='price'>{rupees(rt['total'])}</span> <span class='small'>all-in</span><br>"
                    f"<span class='sub'>Campus Drop · {rt['note'] or slot_label}</span>", unsafe_allow_html=True)
        if saved > 0:
            st.markdown(f"<span class='save'>Saves {rupees(saved)} vs regular delivery</span>", unsafe_allow_html=True)
        with st.container(key=f"btns_drop_{r['dish_id']}"):
            c1, c2 = st.columns(2)
        c1.button("Details", key=f"drop_det_{r['dish_id']}", on_click=open_dish, args=(r["dish_id"], r["portion"]))
        c2.button("Add", key=f"drop_add_{r['dish_id']}", type="secondary", on_click=add_to_cart,
                  args=(r["dish_id"], r["portion"], "campus_drop", slot_label),
                  help=f"Add {d['name']} for the {slot_label} drop.")


def page_drop():
    topbar()
    navbar()
    context_strip()
    page_intro("Campus Drop", "Fixed-time batched delivery to a campus drop point.")
    now_dt = now()

    # A. Introduction card
    with st.container(border=True):
        st.markdown("Order once and collect at your hostel. Many orders, one rider, one fixed time, so it costs less.")
        st.caption("Orders close 30 minutes before each drop slot.")
        c1, c2, c3 = st.columns(3)
        c1.markdown("**1. Pick a time slot**")
        c2.markdown("**2. We batch the orders**")
        c3.markdown(f"**3. Collect at {html.escape(S.drop_point)}**")

    # B. Step 1 — Choose your drop point
    st.markdown("#### Step 1 — Choose your drop point")
    college_points = COLLEGE_DROP_POINTS.get(S.college, COLLEGE_DROP_POINTS["Other"])
    if S.drop_point not in college_points:
        S.drop_point = college_points[0]
    S.drop_point = st.selectbox("Drop point", college_points,
                                index=college_points.index(S.drop_point), key="drop_point_sel",
                                help="Where the rider leaves your order at the fixed drop time.")
    st.button("Change campus", key="drop_change_campus", type="secondary", on_click=go, args=("budget",),
              help="Campus settings live on the Budget & settings page.")

    # C. Step 2 — Choose a time
    st.markdown("#### Step 2 — Choose a time")
    slots = upcoming_slots(now_dt, 10, 4)
    slot_map = {slot_text(l, s, now_dt): (l, s) for l, s in slots}
    options = list(slot_map)
    if S.drop_slot not in options:
        S.drop_slot = options[0] if options else None

    def slot_label_text(text):
        label, slot_dt = slot_map[text]
        day = "Today" if slot_dt.date() == now_dt.date() else "Tomorrow"
        close_in = int((slot_dt - timedelta(minutes=30) - now_dt).total_seconds() // 60)
        parts = [f"{label} · {day} {clock_text(slot_dt)}"]
        parts.append("Order ahead for tomorrow" if day == "Tomorrow" else f"Orders close in {close_in} min")
        if text == options[0]:
            parts.append("Next drop")
        return "  ·  ".join(parts)

    if options:
        choice = st.radio("Choose a time", options, index=options.index(S.drop_slot),
                          key="drop_slot_radio", horizontal=True, format_func=slot_label_text,
                          label_visibility="collapsed")
        if choice != S.drop_slot:
            S.drop_slot = choice
            al.log("choose_drop_slot", choice)

    # D. Step 3 — Choose food for this drop
    st.markdown("#### Step 3 — Choose food for this drop")
    if S.drop_slot and options:
        label, slot_dt = slot_map[S.drop_slot]
        slot_label = slot_text(label, slot_dt, now_dt)
        filters = dict(budget=None, people=1, from_dt=slot_dt,
                       to_dt=slot_dt + timedelta(minutes=1), distance=2.0, veg=False)
        res, _, _ = search(filters, now_dt)
        drop_rows = []
        for r in res:
            routes = routes_for(r["dish_id"], r["portion"], now_dt, slot_choice=slot_label)
            rt = next(x for x in routes if x["key"] == "campus_drop")
            if rt["available"]:
                drop_rows.append((r, rt))
        if drop_rows:
            with st.container(key="drop_results_grid"):
                for start in range(0, len(drop_rows), 2):
                    columns = st.columns(2)
                    for column, (r, rt) in zip(columns, drop_rows[start:start + 2]):
                        with column:
                            drop_result_card(r, rt, slot_label)
        else:
            st.info("Nothing fits this drop slot yet. Orders close 30 minutes before each slot.")
            idx = options.index(S.drop_slot)
            if st.button("Try the next slot", key="drop_try_next", type="primary",
                         disabled=idx >= len(options) - 1):
                S.drop_slot = options[min(idx + 1, len(options) - 1)]
                st.rerun()
    else:
        st.info("No drop slots are available right now.")

    # E. My scheduled drops
    st.markdown("### My scheduled drops")
    drop_orders = [o for o in S.orders if any(it.get("route") == "campus_drop" for it in o.get("items", []))]
    drop_cart_items = [it for it in S.cart if it.get("route") == "campus_drop"]
    if not drop_orders and not drop_cart_items:
        st.info("Nothing scheduled yet. Choose a time slot above.")
    for o in drop_orders:
        with st.container(border=True):
            cd_items = [it for it in o["items"] if it.get("route") == "campus_drop"]
            slot_vals = sorted({it["slot"] for it in cd_items if it.get("slot")})
            st.markdown(f"<div class='sub'>Pickup point: {html.escape(o.get('drop', S.drop_point))}</div>",
                        unsafe_allow_html=True)
            if slot_vals:
                st.markdown(f"<div class='sub'>Drop time: {', '.join(slot_vals)}</div>", unsafe_allow_html=True)
            for it in cd_items:
                d = DISHES[it["dish_id"]]
                st.markdown(f"- {d['name']} ({it['portion']})")
            if o.get("code"):
                st.markdown(f"**Pickup code:** {o['code']}")
                st.caption("Give this code at the drop point to collect your order.")
    for it in drop_cart_items:
        with st.container(border=True):
            d = DISHES[it["dish_id"]]
            st.markdown(f"<div class='sub'>Pickup point: {html.escape(S.drop_point)}</div>", unsafe_allow_html=True)
            if it.get("slot"):
                st.markdown(f"<div class='sub'>Drop time: {it['slot']}</div>", unsafe_allow_html=True)
            st.markdown(f"- {d['name']} ({it['portion']}) · in your cart")

    # F. Go to cart
    if drop_cart_items:
        st.button("Go to cart", key="drop_go_cart", type="primary", on_click=go, args=("cart",),
                  width="stretch")


def result_card(r, prefix, show_budget=True, monthly_overage=None):
    d = DISHES[r["dish_id"]]
    rest = RESTAURANTS[d["rest"]]
    b = r["best"]
    with st.container(border=True):
        portion = f" · {r['portion']} portion" if d.get("half") else ""
        if r["portion"] == "Half":
            portion += " (smaller serving)"
        st.markdown(f"<div class='dish'>{veg_dot(d)}{d['name']}</div>"
                    f"<div class='sub'>{rest['name']} · {rest['dist']} km{portion}</div>"
                    f"<div class='sub'>Rating {{d['rating']}} / 5 from {{d['n']}} students · "
                    + " ".join(f"<span class='chip'>{t}</span>" for t in d["tags"][:2]) + "</div>",
                    unsafe_allow_html=True)
        saved = r["regular"] - b["total"]
        over = (f"<span class='chip r'>Over budget by {rupees(r['over'])}</span>" if r["over"] > 0
                else "<span class='chip g'>Within budget</span>") if show_budget else ""
        monthly = ""
        if monthly_overage is not None:
            monthly = (f"<span class='chip r'>Would put you {rupees(monthly_overage)} over monthly budget</span>"
                       if monthly_overage > 0 else "<span class='chip g'>Within monthly budget</span>")
        if b["key"] == "campus_drop":
            eta = b["note"].replace("Batched to your drop point at ", "")
        elif b.get("scheduled"):
            eta = f"ready at {clock_text(b['ready_at'])}"
        else:
            eta = f"ready in {b['eta']} min"
        st.markdown(f"<span class='price'>{rupees(b['total'])}</span> <span class='small'>all-in</span> {over} {monthly}<br>"
                    f"<span class='sub'>Cheapest: <b>{{b['label']}}</b> · {{eta}}</span><br>"
                    + (f"<span class='save'>Saves {rupees(saved)} vs regular delivery</span>" if saved > 0 else ""),
                    unsafe_allow_html=True)
        with st.container(key=f"btns_{prefix}_{r['dish_id']}"):
            c1, c2 = st.columns(2)
        c1.button("Details", key=f"{prefix}_det_{r['dish_id']}", on_click=open_dish, args=(r["dish_id"], r["portion"]),
                  help="Compare portions and ways to get this dish.")
        c2.button("Add", key=f"{prefix}_add_{r['dish_id']}", type="secondary", on_click=add_to_cart,
                  args=(r["dish_id"], r["portion"], b["key"], slot_text(*b["slot"], now()) if b.get("slot") else ""),
                  kwargs=dict(ready_at=b.get("ready_at") if b.get("scheduled") and b["key"] != "campus_drop" else None),
                  help="Add this dish and its recommended route to your cart.")


def render_result_grid(results, prefix, show_budget=True, show_monthly=False):
    with st.container(key="results_grid"):
        for start in range(0, len(results), 2):
            columns = st.columns(2)
            for column, result in zip(columns, results[start:start + 2]):
                with column:
                    result_card(
                        result,
                        prefix=prefix,
                        show_budget=show_budget,
                        monthly_overage=result.get("monthly_overage") if show_monthly else None,
                    )


def open_dish(did, portion):
    S.sel = dict(dish_id=did, portion=portion)
    al.log("view_dish", DISHES[did]["name"], dishes_viewed=DISHES[did]["name"])
    go("dish")


def add_to_cart(did, portion, route_key, slot_label="", member="You", ready_at=None):
    """ready_at: for a pickup / dine in / delivery scheduled for later (from a time-window search)."""
    order_at = now()
    if ready_at is not None:
        base_route = next(x for x in routes_for(did, portion, order_at) if x["key"] == route_key)
        order_at = max(order_at, ready_at - timedelta(minutes=base_route["eta"]))
    routes = routes_for(did, portion, order_at, slot_choice=slot_label or None)
    rt = next(x for x in routes if x["key"] == route_key)
    if not rt["available"]:
        st.toast(f"{rt['label']} isn't available at that time")
        return
    regular = next(route for route in routes if route["key"] == "regular")
    if rt["slot"]:
        slot_label = slot_text(*rt["slot"], now())
    elif ready_at is not None:
        slot_label = f"Scheduled · ready at {clock_text(ready_at)}"
    else:
        slot_label = ""
    item = dict(dish_id=did, portion=portion, route=route_key, slot=slot_label,
                quantity=1, food=rt["food"], delivery=rt["delivery"], platform=rt["platform"],
                packaging=rt["packaging"], tax=rt["tax"], regular_food=regular["food"],
                regular_delivery=regular["delivery"], regular_platform=regular["platform"],
                regular_packaging=regular["packaging"], regular_tax=regular["tax"],
                regular=regular_total(routes), member=member)
    S.cart.append(item)
    name = DISHES[did]["name"]
    al.log("add_to_cart", f"{name} ({portion}) via {rt['label']}", items_added=f"{name} ({portion})",
           routes_chosen=rt["label"], **({"campus_drop_slots": item["slot"]} if item["slot"] else {}))
    st.toast(f"Added {name} · {rupees(rt['total'])} all-in")


def ensure_cart_pricing(item):
    if "food" in item:
        return
    routes = routes_for(item["dish_id"], item["portion"], now(), slot_choice=item.get("slot") or None)
    route = next(rt for rt in routes if rt["key"] == item["route"])
    regular = next(rt for rt in routes if rt["key"] == "regular")
    item.update(food=route["food"], delivery=route["delivery"], platform=route["platform"],
                packaging=route["packaging"], tax=route["tax"], regular_food=regular["food"],
                regular_delivery=regular["delivery"], regular_platform=regular["platform"],
                regular_packaging=regular["packaging"], regular_tax=regular["tax"])


def page_results():
    topbar()
    navbar()
    context_strip()
    page_intro("Search results", "Compare food options and choose one that fits your time and per-person budget.")
    spent = month_spent()
    budget_used = show_used_budget_banner("results_budget_update_used")
    filters = S.search_filters
    if not filters:
        st.info("Start a search from Home to see matching food options.")
        st.button("Go to Home", key="results_home", on_click=go, args=("home",), type="primary")
        return
    chips = [
        f"₹{filters['budget']} per person",
        filters.get("when") or f"{clock_text(filters['from_dt'])}–{clock_text(filters['to_dt'])}",
        f"{filters['people']} {'person' if filters['people'] == 1 else 'people'}",
        f"{filters['distance']:g} km",
    ]
    if filters["veg"]:
        chips.append("Veg only")
    st.markdown(" ".join(f"<span class='chip'>{c}</span>" for c in chips), unsafe_allow_html=True)
    st.caption("Prices include all fees and taxes. Campus Drop = one rider brings many orders to a campus point at a fixed time.")
    only = st.toggle("Show only options within my budget", value=S.only_in_budget, key="tog_budget",
                     help="Hide results that cost more than your per-person search budget.")
    if only != S.only_in_budget:
        S.only_in_budget = only
        al.log("toggle_within_budget", str(only))
    res, budget, _ = search(filters, now(), only_in_budget=S.only_in_budget)
    for r in res:
        r["monthly_overage"] = monthly_budget_overage(spent, S.month_budget, r["best"]["total"])
    has_monthly_overage = any(r["monthly_overage"] > 0 for r in res)
    if has_monthly_overage and not budget_used:
        largest_overage = max(r["monthly_overage"] for r in res)
        st.warning(f"Some options would put you over your monthly budget by up to {rupees(largest_overage)}. "
                   "Search is still available; results are sorted cheapest first.")
        show_budget_update_button("results_budget_update_options")
    if budget_used or has_monthly_overage:
        res.sort(key=lambda r: (r["best"]["total"], -DISHES[r["dish_id"]]["rating"]))
    st.caption(f"{len(res)} options · budget {rupees(budget)} per person · all-in includes all fees and taxes")
    if not res:
        st.info("No options match this search. Go Home to widen your budget, distance or time window.")
        st.button("Edit search", key="results_edit", on_click=go, args=("home",), type="primary")
    render_result_grid(res[:12], prefix="res",
                       show_monthly=budget_used or has_monthly_overage)


def page_dish():
    sel = S.sel
    d = DISHES[sel["dish_id"]]
    rest = RESTAURANTS[d["rest"]]
    topbar()
    navbar()
    context_strip()
    page_intro("Dish details", "Choose a portion and delivery route, then add the dish to your cart.")
    st.button("Back", key="dish_back", icon=nav_icon("arrow_back"), on_click=go,
              args=("results" if S.search_filters else "home",), help="Return to the previous food list.")
    st.markdown(f"## {veg_dot(d)}{d['name']}", unsafe_allow_html=True)
    st.markdown(f"<div class='sub'>{rest['name']} · {rest['cuisine']} · {rest['dist']} km"
                + (" · <span class='chip g'>Campus Price partner: in-store prices</span>" if rest["partner"] else "")
                + "</div>", unsafe_allow_html=True)
    st.markdown(f"Rating {d['rating']} / 5 from {d['n']} verified students")

    if d.get("half"):
        portion = st.radio("Portion", ["Half", "Full"], index=0 if sel["portion"] == "Half" else 1, horizontal=True,
                           key="portion_radio",
                           captions=[f"{rupees(d['half'])} · smaller serving", f"{rupees(d['price'])} · regular"],
                           help="A half portion is a smaller serving at a lower price.")
        if portion != sel["portion"]:
            sel["portion"] = portion
            al.log("choose_portion", f"{d['name']}: {portion}", portions_chosen=f"{d['name']}: {portion}")
    else:
        portion = "Full"

    st.markdown("##### How do you want it?")
    slot_opts = [slot_text(l, s, now()) for l, s in upcoming_slots(now(), d["prep"], 4)]
    routes = routes_for(sel["dish_id"], portion, now(), slot_choice=S.get("slot_pick"))
    reg = regular_total(routes)
    best = best_route(routes)
    labels, keys = [], []
    for rt in routes:
        tag = " · cheapest" if best and rt["key"] == best["key"] else ""
        if rt["available"]:
            when = rt["note"].replace("Batched to your drop point at ", "") if rt["key"] == "campus_drop" else f"{rt['eta']} min"
            labels.append(f"{rt['label']} — {rupees(rt['total'])} · {when}{tag}")
        else:
            labels.append(f"{rt['label']} — unavailable ({rt['reason']})")
        keys.append(rt["key"])
    default = keys.index(best["key"]) if best else 0
    choice = st.radio("Route", labels, index=default, key=f"route_{sel['dish_id']}_{portion}",
                      label_visibility="collapsed", help="All-in prices include all fees and taxes.")
    rt = routes[labels.index(choice)]
    if rt["key"] == "campus_drop" and rt["available"]:
        pick = st.selectbox("Campus Drop slot", slot_opts, key="slot_pick",
                            help="Campus Drop combines many orders with one rider at a fixed time.")
        st.caption("Campus Drop means many orders, one rider, delivered at a fixed time to a campus point.")
        st.caption(f"Your campus point: **{S.drop_point}**")
    fee_breakdown(rt)
    if rt.get("note") == "Student slow-hour price":
        st.caption("A slow-hour price is a lower price offered during quieter café hours.")
    if rt["available"] and rt["key"] != "regular" and reg > rt["total"]:
        st.markdown(f"<span class='save'>You save {rupees(reg - rt['total'])} vs regular delivery ({rupees(reg)})</span>",
                    unsafe_allow_html=True)
    if st.button("Add to cart", type="primary", key="dish_add", disabled=not rt["available"]):
        add_to_cart(sel["dish_id"], portion, rt["key"], S.get("slot_pick", "") if rt["key"] == "campus_drop" else "")
        go("cart")
        st.rerun()

    st.markdown("##### What students say")
    for nick, yr, text, tags in REVIEWS.get(sel["dish_id"], DEFAULT_REVIEWS):
        with st.container(border=True):
            st.markdown(f"**Sample review** · **{nick}** <span class='small'>· {yr} · <span class='chip g'>Verified</span></span><br>{text}<br>"
                        + " ".join(f"<span class='chip'>{t}</span>" for t in tags), unsafe_allow_html=True)
    try:
        saved_reviews = al.reviews_for_dish(sel["dish_id"])
    except OSError:
        saved_reviews = []
        st.warning("Saved reviews are temporarily unavailable.")
    saved_reviews = sorted(reversed(saved_reviews), key=lambda r: r["nickname"] != S.nickname)  # yours first, newest first
    for review in saved_reviews:
        is_own = review["nickname"] == S.nickname
        review_label = "Your review" if is_own else "Student review"
        nickname = html.escape(review["nickname"])
        stars = review.get("stars")
        rating_text = f" · Rating {stars} / 5" if stars is not None else ""
        badge = (" <span class='small'>· <span class='chip g'>Verified</span></span>" if review.get("verified")
                 else " <span class='small'>· not verified</span>")
        with st.container(border=True):
            st.markdown(f"**{review_label}** · **{nickname}**{badge}{rating_text}", unsafe_allow_html=True)
            if review.get("text"):
                safe_text = html.escape(review["text"]).replace("\n", "<br>")
                st.markdown(safe_text, unsafe_allow_html=True)


def page_cart():
    topbar()
    navbar()
    context_strip()
    page_intro("Cart", "Check your items and fees, adjust quantities, then place your order.")
    if any(it["route"] == "campus_drop" for it in S.cart):
        college_points = COLLEGE_DROP_POINTS.get(S.college, COLLEGE_DROP_POINTS["Other"])
        if S.drop_point not in college_points:
            S.drop_point = college_points[0]
        slots = upcoming_slots(now(), 10, 8)
        slot_dt_by_label = {slot_text(l, s, now()): s for l, s in slots}
        cd_slots = sorted({it["slot"] for it in S.cart if it.get("route") == "campus_drop" and it.get("slot")})
        lines = []
        for sl in cd_slots:
            sdt = slot_dt_by_label.get(sl)
            if sdt:
                close_at = sdt - timedelta(minutes=30)
                lines.append(
                    f"<div class='sub'><b>{html.escape(sl)}</b> to <b>{html.escape(S.drop_point)}</b>"
                    f" · Orders for this slot close at {clock_text(close_at)}</div>"
                )
            else:
                lines.append(
                    f"<div class='sub'><b>{html.escape(sl)}</b> to <b>{html.escape(S.drop_point)}</b></div>"
                )
        with st.container(border=True, key="delivery_summary"):
            st.markdown("<div class='small'><b>Delivery summary</b></div>" + "".join(lines),
                        unsafe_allow_html=True)
            st.button("Change time", key="cart_change_time", type="secondary",
                      on_click=go, args=("drop",), width="stretch")
    if not S.cart:
        st.info("Your cart is empty. Choose food to order.")
        c1, c2 = st.columns(2)
        c1.button("Find food", key="cart_empty_home", on_click=go, args=("home",), type="primary",
                  width="stretch")
        c2.button("Browse Campus Drop", key="cart_empty_drop", on_click=go, args=("drop",), type="secondary",
                  width="stretch")
        return
    for item in S.cart:
        ensure_cart_pricing(item)
    amounts = cart_totals(S.cart)
    regular_amounts = cart_totals(S.cart, prefix="regular_")
    total, reg = amounts["total"], regular_amounts["total"]
    for i, it in enumerate(S.cart):
        d = DISHES[it["dish_id"]]
        quantity = int(it.get("quantity", 1))
        with st.container(border=True):
            route_label = {"campus_drop": "Campus Drop", "pickup": "Pick up", "dine_in": "Dine in",
                           "regular": "Regular delivery"}[it["route"]]
            st.markdown(f"<div class='dish'>{veg_dot(d)}{d['name']} <span class='small'>({it['portion']})</span></div>"
                        f"<div class='sub'>{RESTAURANTS[d['rest']]['name']} · {route_label}"
                        + (f" · {it['slot']}" if it["slot"] else "") + (f" · for {it['member']}" if it["member"] != "You" else "")
                        + f"</div><span class='price'>{rupees(it['food'] * quantity)}</span> <span class='small'>food subtotal</span>",
                        unsafe_allow_html=True)
            with st.container(key=f"cart_quantity_{i}"):
                qty_minus, qty_value, qty_plus, remove = st.columns([1, 1, 1, 2])
                if qty_minus.button("−", key=f"qty_minus_{i}", disabled=quantity <= 1):
                    it["quantity"] = quantity - 1
                    al.log("decrease_cart_quantity", d["name"])
                    st.rerun()
                qty_value.markdown(f"<div style='text-align:center;padding-top:6px'>Qty {quantity}</div>",
                                   unsafe_allow_html=True)
                if qty_plus.button("+", key=f"qty_plus_{i}"):
                    it["quantity"] = quantity + 1
                    al.log("increase_cart_quantity", d["name"])
                    st.rerun()
                if remove.button("Remove", key=f"rm_{i}"):
                    S.cart.pop(i)
                    al.log("remove_from_cart", d["name"])
                    st.rerun()
    if any(it["route"] == "campus_drop" for it in S.cart):
        st.caption("Campus Drop means many orders, one rider, delivered at a fixed time to a campus point.")
        college_points = COLLEGE_DROP_POINTS.get(S.college, COLLEGE_DROP_POINTS["Other"])
        if S.drop_point not in college_points:
            S.drop_point = college_points[0]
        S.drop_point = st.selectbox("Deliver to (hostel or campus point)", college_points,
                                    index=college_points.index(S.drop_point), key="dp_sel",
                                    help="Choose the campus point where your group will collect its order.")
    st.markdown(f"### Total {rupees(total)} <span class='small'>all-in, no surprises</span>", unsafe_allow_html=True)
    fee_breakdown(amounts)
    if reg > total:
        st.markdown(f"<span class='save'>You save {rupees(reg - total)} vs regular delivery</span>", unsafe_allow_html=True)
    spent = month_spent()
    overage = monthly_budget_overage(spent, S.month_budget, total)
    order_anyway = False
    if overage:
        st.warning(f"This order would put you {rupees(overage)} over your monthly budget.")
        show_budget_update_button("cart_budget_update")
        order_anyway = st.checkbox("Yes, order anyway",
                                   key=f"cart_order_anyway_{total}_{spent}_{S.month_budget}",
                                   help="Confirm that you want to place this order even though it exceeds your budget.")
    st.caption("Payment is simulated. No money is charged.")
    if st.button("Place order (simulated)", type="primary", key="place_order",
                 disabled=bool(overage and not order_anyway)):
        place_order(total, reg)
        st.rerun()


def place_order(total, reg, group=False, budget_total=None, drop_point=None, group_mode=None, venue=None,
                fee_totals=None):
    code = random.randint(1000, 9999)
    order = dict(items=list(S.cart), total=total, budget_total=total if budget_total is None else budget_total,
                 regular=reg, code=code, drop=S.drop_point if drop_point is None else drop_point,
                 group=group, group_mode=group_mode, venue=venue, fees=fee_totals)
    S.orders.append(order)
    S.last_order = order
    S.features_seen.add("ordered")
    S.cart = []
    r = al._rec()
    S.feedback_required = not S.feedback_done
    S.feedback_form_open = False
    al.log("place_order", f"{rupees(total)}{' (group)' if group else ''}", orders_placed=1,
           order_total_rs=int(r.get("order_total_rs") or 0) + int(total),
           money_saved_vs_regular_rs=int(r.get("money_saved_vs_regular_rs") or 0) + int(max(reg - total, 0)),
           drop_point=S.drop_point)
    go("order_done")


def continue_after_order():
    if S.feedback_required and not S.feedback_done:
        S.feedback_form_open = True
        go("feedback")
    else:
        go("dish_reviews")


def page_order_done():
    o = S.get("last_order")
    if not o:
        go("home")
        st.rerun()
        return
    topbar()
    st.success("Order placed (simulated).")
    page_intro("Order placed", "Your sample order is confirmed; no money was charged.")
    slots = sorted({it["slot"] for it in o["items"] if it["slot"] and it.get("route") == "campus_drop"})
    with st.container(border=True):
        for it in o["items"]:
            dish_line = f"- {DISHES[it['dish_id']]['name']} ({it['portion']})"
            if o["group"]:
                dish_line += f" · {RESTAURANTS[DISHES[it['dish_id']]['rest']]['name']}"
            if it.get("member") != "You":
                dish_line += f" · for {it['member']}"
            st.markdown(dish_line)
        if o.get("group_mode") == "dine_out":
            st.markdown(f"**Dine out together:** {o['venue']}. No delivery, platform, or packaging fees.")
        if slots:
            st.markdown("#### Campus Drop tracking")
            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.markdown(":material/check_circle: **Order placed**")
                st.caption("Confirmed — no money charged.")
            with c2:
                st.markdown(":material/circle: Batched with other orders")
                st.caption("One rider, one fixed time.")
            with c3:
                st.markdown(":material/directions_car: On the way")
                st.caption("Heading to your drop point.")
            with c4:
                st.markdown(f":material/location_on: Ready at {html.escape(o['drop'])}")
                st.caption("Slot: " + ", ".join(slots))
            st.markdown(f"<div class='pickup-code'>Pickup code: <b>{o['code']}</b></div>", unsafe_allow_html=True)
            st.caption("Give this code at the drop point to collect your order.")
        if any(it["route"] == "pickup" for it in o["items"]):
            if o["group"]:
                st.markdown("**Pick up from the listed restaurants.** No time slot is needed.")
            else:
                st.markdown("**Pick up:** we'll ping you when it's ready. No queue, no delivery fee.")
        if o.get("fees"):
            fee_breakdown(o["fees"])
        order_summary = f"Order total **{rupees(o['total'])}** (simulated)"
        if o["group"]:
            order_summary += f" · your monthly-budget share **{rupees(o['budget_total'])}**"
        if o["regular"] > o["total"]:
            order_summary += f" · saved **{rupees(o['regular'] - o['total'])}** vs regular delivery"
        st.markdown(order_summary)
    st.button("Continue", key="od_continue", on_click=continue_after_order, type="primary",
              help="Continue to the required app feedback or optional dish reviews.")


def page_dish_reviews():
    topbar()
    navbar()
    context_strip()
    page_intro("Rate your order", "Dish reviews are optional. Rate each dish and leave a comment only if you like.")
    order = getattr(S, "last_order", None)
    if not order:
        st.info("Place an order first to review its dishes.")
        st.button("Continue", key="dish_reviews_no_order_continue", on_click=go, args=("home",), type="primary")
        return
    dishes = list(dict.fromkeys(item["dish_id"] for item in order.get("items", [])))
    if not dishes:
        st.info("There are no ordered dishes to review.")
        st.button("Continue", key="dish_reviews_empty_continue", on_click=go, args=("thanks",), type="primary")
        return

    st.info("Your name and review will be public on the dish page.")
    review_keys = {}
    with st.form("dish_reviews_form", border=False):
        for dish_id in dishes:
            dish_name = DISHES[dish_id]["name"]
            rating_key = f"dish_review_rating_{order['code']}_{dish_id}"
            comment_key = f"dish_review_comment_{order['code']}_{dish_id}"
            review_keys[dish_id] = (rating_key, comment_key)
            st.markdown(f"#### {dish_name}")
            st.radio(f"Rate {dish_name} (1–5 stars)", [1, 2, 3, 4, 5], index=None, horizontal=True,
                     format_func=lambda rating: f"{rating} / 5", key=rating_key,
                     help="Choose a rating from 1 to 5 stars. You can skip this dish.")
            st.text_area(f"Your review for {dish_name} (optional)", max_chars=500, key=comment_key,
                         help="Write an optional comment about this dish.")
        save = st.form_submit_button("Save reviews (optional)", type="primary",
                                     help="Save any ratings or comments you entered.")
    skip = st.button("Skip reviews", key="dish_reviews_skip",
                     help="Skip dish reviews and continue to the app.")

    if save:
        saved_count = 0
        try:
            for dish_id, (rating_key, comment_key) in review_keys.items():
                rating = st.session_state.get(rating_key)
                comment = st.session_state.get(comment_key, "").strip()
                if rating is None and not comment:
                    continue
                al.save_review(S.nickname, dish_id, rating, comment, verified=S.verified)
                saved_count += 1
        except OSError as error:
            st.error(f"Could not save your review. Please try again. {error}")
        else:
            if saved_count:
                S.features_seen.add("reviewed")
                al.log("submit_dish_reviews", f"order={order['code']}, reviews={saved_count}")
            go("thanks")
            st.rerun()
    if skip:
        go("thanks")
        st.rerun()


def page_group():
    topbar("Group food plans")
    navbar()
    context_strip()
    page_intro("Order with friends", "First choose whether you are dining out together or ordering separately.")
    g = S.group
    if not g or not g.get("order_mode"):
        st.info("How would your group like to eat?")
        c1, c2 = st.columns(2)
        c1.button("Dine out together", key="group_mode_dine_out", icon=nav_icon("local_dining"), on_click=choose_group_mode,
                  args=("dine_out",), type="secondary",
                  help="Choose one restaurant, its available table time, and dishes from its menu.")
        c2.button("Order separately", key="group_mode_separately", icon=nav_icon("local_shipping"), on_click=choose_group_mode,
                  args=("order_separately",), type="secondary",
                  help="Choose pickup or one Campus Drop time for the group's dishes.")
        return

    g.setdefault("members", ["You"])
    g.setdefault("items", [])
    g.setdefault("name", "My group")
    prefs = g.get("search_filters")
    mode_name = "Dine out together" if g["order_mode"] == "dine_out" else "Order separately"
    st.markdown(f"## {mode_name} · {g['name']}")
    st.markdown(" ".join(f"<span class='chip b'>{m}</span>" for m in g["members"]), unsafe_allow_html=True)
    if st.button("Change order type", key="group_change_mode"):
        g["order_mode"] = None
        g["items"] = []
        g["slot"] = None
        g.pop("window_override", None)
        st.session_state["grp_fulfillment"] = None
        st.session_state["grp_cd_slot"] = None
        st.session_state["grp_dine_venue"] = None
        st.session_state["group_drop_point"] = None
        st.rerun()

    with st.form("grp_add", border=False, clear_on_submit=True):
        c1, c2 = st.columns([3, 2])
        friend = c1.text_input("Add friend", placeholder="Friend's name", label_visibility="collapsed",
                               help="Add a friend who will be sharing this order.")
        add_friend = c2.form_submit_button("Add", icon=nav_icon("add"), help="Add this person to the group.")
    if add_friend and friend.strip() and friend.strip() not in g["members"]:
        g["members"].append(friend.strip())
        al.log("add_friend", group_size=len(g["members"]))
        st.rerun()

    current_time = now()
    eligible = []
    config_ready = False
    billing_mode = None
    bill_time = current_time
    selected_slot = None
    slot_label = None
    drop_point = ""
    venue = None
    window_ready = False

    if g["order_mode"] == "dine_out":
        minutes = st.select_slider("When will your group arrive?", options=[0, 30, 60, 90, 120, 180],
                                   value=30, format_func=lambda value: "Now" if value == 0 else f"In {value} min",
                                   key="group_dine_minutes",
                                   help="Choose when everyone expects to reach the restaurant.")
        radius = st.select_slider("Restaurant distance", options=[0.5, 1.0, 1.5, 2.0, 3.0], value=1.0,
                                  format_func=lambda value: f"{value:g} km", key="group_dine_radius",
                                  help="Only show dine-in restaurants within this distance.")
        bill_time = current_time + timedelta(minutes=minutes)
        cafes = cafes_for_hangout(bill_time, radius, len(g["members"]))
        available_cafes = [cafe for cafe in cafes if cafe["seats_ok"]]
        if not available_cafes:
            st.info("No dine-in restaurant has enough open seats for this group at that time. Try a later arrival or wider distance.")
        else:
            venue_options = {
                f"{RESTAURANTS[cafe['rid']]['name']} · {cafe['free']} tables at {clock_text(bill_time)}":
                    cafe["rid"]
                for cafe in available_cafes
            }
            venue_label = st.selectbox("Choose one restaurant for everyone", list(venue_options),
                                       index=None, placeholder="Choose a restaurant", key="grp_dine_venue",
                                       help="Everyone's dishes must come from this same restaurant.")
            if venue_label:
                venue_id = venue_options[venue_label]
                venue = RESTAURANTS[venue_id]["name"]
                cafe = next(cafe for cafe in available_cafes if cafe["rid"] == venue_id)
                st.caption("A slow-hour price is a lower price offered during quieter café hours.")
                if cafe["slow"]:
                    st.caption("This restaurant's slow-hour price is active for your arrival time.")
                if st.button("Reserve a table (simulated)", key="group_reserve_table",
                             help="Hold a table for this group in the demo."):
                    al.log("reserve_table", venue, tables_reserved=1)
                    st.toast(f"Table held at {venue} for {len(g['members'])} at {clock_text(bill_time)} (simulated)")
                eligible = group_eligible_dishes(
                    bill_time, "dine_out", restaurant_id=venue_id
                )
                billing_mode = "dine_out"
                config_ready = True
        if not available_cafes:
            billing_mode = "dine_out"

    elif g["order_mode"] == "order_separately":
        fulfillment = st.radio("How should the food reach you?", ["Pick up", "Campus Drop"], index=None,
                               horizontal=True, key="grp_fulfillment",
                               help="Pickup has no fixed slot. Campus Drop uses one shared delivery time.")
        if fulfillment is None:
            st.info("Choose Pick up or Campus Drop to see dishes that fit your group's time.")
        else:
            window_override = g.get("window_override")
            if window_override:
                from_dt, to_dt = window_override
                label = slot_text(next(name for name, hour, minute in CAMPUS_SLOTS
                                       if (from_dt.hour, from_dt.minute) == (hour, minute)), from_dt, current_time)
                st.info(f"Using the next available Campus Drop slot: {label}.")
                st.button("Change time window", key="group_window_reset", on_click=reset_group_window)
            elif prefs:
                from_dt, to_dt = prefs["from_dt"], prefs["to_dt"]
                st.caption(f"Ready between {clock_text(from_dt)} and {clock_text(to_dt)} · "
                           f"search budget ₹{prefs['budget']} per person")
            else:
                c1, c2 = st.columns(2)
                from_time = c1.time_input("Ready from", value=None, key="group_window_from",
                                          help="Earliest time the food can arrive or be collected.")
                to_time = c2.time_input("Ready by", value=None, key="group_window_to",
                                        help="Latest time the food can arrive or be collected.")
                from_dt = to_dt = None
                if from_time is None or to_time is None:
                    st.info("Choose both times to see dishes that can reach you in that window.")
                else:
                    from_dt = datetime.combine(current_time.date(), from_time, tzinfo=current_time.tzinfo)
                    to_dt = datetime.combine(current_time.date(), to_time, tzinfo=current_time.tzinfo)
                    if to_dt <= from_dt:
                        st.error("Ready by must be later than Ready from.")
                        from_dt = to_dt = None
                    elif to_dt <= current_time:
                        st.error("This time window has passed. Choose a later time.")
                        from_dt = to_dt = None

            if from_dt is not None and to_dt is not None:
                window_ready = True
                if fulfillment == "Campus Drop":
                    drop_points = COLLEGE_DROP_POINTS.get(S.college, COLLEGE_DROP_POINTS["Other"])
                    if S.drop_point not in drop_points:
                        S.drop_point = drop_points[0]
                    drop_point = st.selectbox("Deliver to (hostel or campus point)", drop_points,
                                              index=drop_points.index(S.drop_point), key="group_drop_point",
                                              help="Where the rider leaves the group order at the fixed drop time.")
                    slots = group_available_slots(current_time, from_dt, to_dt)
                    if not slots:
                        st.warning("No fixed Campus Drop slot fits this time window. Slots are scheduled only at meal times, and restaurants must be open before dispatch.")
                        next_slot = next(
                            ((label, slot) for label, slot in group_available_slots(current_time)
                             if slot > current_time),
                            None,
                        )
                        if next_slot:
                            next_label = slot_text(next_slot[0], next_slot[1], current_time)
                            st.info(f"Next available slot: {next_label}")
                            c1, c2 = st.columns(2)
                            c1.button("Use next available slot", key="group_use_next_slot",
                                      on_click=use_next_group_slot, args=(next_slot[1],),
                                      help="Change the group time to the next valid Campus Drop slot.")
                            c2.button("Switch to Pick up", key="group_switch_pickup",
                                      on_click=switch_group_to_pickup,
                                      help="Pickup needs no fixed slot.")
                        else:
                            st.info("No Campus Drop slots are available soon. You can still switch to pickup.")
                            st.button("Switch to Pick up", key="group_switch_pickup",
                                      on_click=switch_group_to_pickup,
                                      help="Pickup needs no fixed slot.")
                    else:
                        slot_options = {
                            slot_text(label, slot, current_time): slot
                            for label, slot in slots
                        }
                        slot_label = st.selectbox("Campus Drop time", list(slot_options), index=None,
                                                  placeholder="Choose a fixed delivery time",
                                                  key="grp_cd_slot",
                                                  help="Only slots when restaurants can prepare this order are listed.")
                        if slot_label:
                            selected_slot = slot_options[slot_label]
                            eligible = group_eligible_dishes(
                                current_time, "campus_drop", from_dt, to_dt, slot=selected_slot
                            )
                            billing_mode = "campus_drop"
                            config_ready = bool(drop_point)
                        elif not drop_point:
                            st.info("Choose a drop point and a time before ordering.")
                        else:
                            st.info("Choose a Campus Drop time to see available dishes.")
                    if not drop_point:
                        st.caption("A drop point is required before placing a Campus Drop order.")
                else:
                    eligible = group_eligible_dishes(current_time, "pickup", from_dt, to_dt)
                    billing_mode = "pickup"
                    config_ready = True
                    st.caption("Pickup needs no fixed slot. Only dishes ready within your selected time window are listed.")
                if prefs:
                    eligible = [
                        option for option in eligible
                        if option["route"]["total"] <= prefs["budget"]
                        and RESTAURANTS[DISHES[option["dish_id"]]["rest"]]["dist"] <= prefs["distance"]
                        and (not prefs["veg"] or DISHES[option["dish_id"]]["veg"])
                    ]

    unique_demo_options = []
    seen_dishes = set()
    for option in eligible:
        if option["dish_id"] not in seen_dishes:
            seen_dishes.add(option["dish_id"])
            unique_demo_options.append(option)
    if len(g["members"]) == 1 and len(unique_demo_options) >= 3:
        if st.button("Add 3 demo friends (using available dishes)", key="grp_demo",
                     help="Add three example people and only dishes available for the selected time and order type."):
            for member, option in zip(["Riya", "Arjun", "Kabir"], unique_demo_options[:3]):
                g["members"].append(member)
                g["items"].append(dict(member=member, dish_id=option["dish_id"], portion=option["portion"],
                                       route=option["route"]["key"],
                                       slot=slot_label if billing_mode == "campus_drop" else None))
                al.add_to_list("group_items", f"{member}: {DISHES[option['dish_id']]['name']}")
            al.log("add_demo_friends", group_size=len(g["members"]))
            st.rerun()

    if eligible:
        st.markdown("##### Add dishes")
        dish_options = {
            f"{DISHES[option['dish_id']]['name']} ({option['portion']}) · "
            f"{RESTAURANTS[DISHES[option['dish_id']]['rest']]['name']}":
                option
            for option in eligible
        }
        with st.form("grp_item", border=False, clear_on_submit=True):
            c1, c2 = st.columns([1, 2])
            who = c1.selectbox("Who", g["members"], help="Choose who is ordering this dish.")
            dish_label = c2.selectbox("Dish", list(dish_options),
                                      help="Only dishes that can be served in the selected time are shown.")
            if st.form_submit_button("Add dish", type="secondary", help="Add this available dish to the group order."):
                option = dish_options[dish_label]
                item = dict(member=who, dish_id=option["dish_id"], portion=option["portion"],
                            route=option["route"]["key"],
                            slot=slot_label if billing_mode == "campus_drop" else None)
                g["items"].append(item)
                al.log("group_add_item", f"{who}: {DISHES[option['dish_id']]['name']}",
                       group_items=f"{who}: {DISHES[option['dish_id']]['name']}")
                st.rerun()
    elif g["order_mode"] == "order_separately":
        if st.session_state.get("grp_fulfillment") == "Pick up" and window_ready:
            st.info("No dishes can arrive in that time window. Try a later window.")
        elif st.session_state.get("grp_fulfillment") == "Campus Drop" and slot_label:
            st.info("No dishes from the available restaurants fit this Campus Drop time. Choose another slot.")
    else:
        st.info("Choose an available restaurant above to see its menu.")

    if not g["items"]:
        st.info("No dishes added yet. Choose a time and add an available dish for each person.")
        return

    for index, item in enumerate(g["items"]):
        dish = DISHES[item["dish_id"]]
        restaurant = RESTAURANTS[dish["rest"]]["name"]
        st.markdown(f"- **{item['member']}** · {dish['name']} ({item['portion']}) · {restaurant}")
        if st.button("Remove", key=f"group_remove_{index}", help="Remove this dish from the group order."):
            g["items"].pop(index)
            st.rerun()

    eligible_keys = {(option["dish_id"], option["portion"]) for option in eligible}
    invalid_items = [
        item for item in g["items"]
        if (item["dish_id"], item["portion"]) not in eligible_keys
    ] if config_ready else []
    if invalid_items:
        st.warning("One or more saved dishes do not fit the current time, restaurant, or order type. Remove them or choose a compatible option.")
    if not config_ready:
        st.info("Complete the restaurant, time, and delivery-point choices before reviewing the bill.")
    if not config_ready or invalid_items:
        return

    totals = group_order_totals(g["items"], billing_mode, bill_time, slot=selected_slot)
    shares = totals["shares"]
    payers = len(shares)
    st.markdown("##### Group bill and shares")
    for member, row in totals["rows"].items():
        st.markdown(f"**{member}** · {', '.join(row['items'])}<br>"
                    f"<span class='price'>{rupees(shares[member])}</span> "
                    f"<span class='small'>including {rupees(row['shared_fee'])} shared fees</span>",
                    unsafe_allow_html=True)
    fee_breakdown(totals)
    if billing_mode == "dine_out":
        st.markdown(f"<div class='banner'>Everyone dines at <b>{venue}</b>. Delivery, platform, and packaging fees are zero. "
                    f"Group total <b>{rupees(totals['total'])}</b>.</div>", unsafe_allow_html=True)
    elif billing_mode == "pickup":
        st.markdown(f"<div class='banner'>Pick up from each listed restaurant; no time slot is needed. "
                    f"Platform fee is charged once and packaging per dish. Group total <b>{rupees(totals['total'])}</b>.</div>",
                    unsafe_allow_html=True)
    else:
        st.caption("Campus Drop means many orders, one rider, delivered at a fixed time to a campus point.")
        st.markdown(f"<div class='banner'>One drop point, one delivery fee, and one platform fee shared across "
                    f"{payers} people with dishes. Packaging is charged per dish. "
                    f"Group total <b>{rupees(totals['total'])}</b>.</div>", unsafe_allow_html=True)

    user_share = shares.get("You", 0)
    spent = month_spent()
    overage = monthly_budget_overage(spent, S.month_budget, user_share)
    group_order_anyway = False
    if overage:
        st.warning(f"Your {rupees(user_share)} share would put you {rupees(overage)} over your monthly budget. "
                   "Only your share counts toward your budget.")
        show_budget_update_button("group_budget_update")
        group_order_anyway = st.checkbox(
            "Yes, order anyway", key=f"group_order_anyway_{user_share}_{spent}_{S.month_budget}",
            help="Confirm that you want to place your share of this group order even though it exceeds your budget."
        )
    c1, c2 = st.columns(2)
    if c1.button("Send UPI split requests", key="grp_split", help="Send simulated payment requests for each share."):
        al.log("send_split_requests", f"{payers} people", split_requests_sent=1)
        st.toast("Split requests sent (simulated)")
    if c2.button("Place group order", type="primary", key="grp_place",
                 help="Confirm the full group order.",
                 disabled=bool(overage and not group_order_anyway)):
        route_key = {"dine_out": "dine_in", "pickup": "pickup", "campus_drop": "campus_drop"}[billing_mode]
        S.cart = [
            dict(dish_id=item["dish_id"], portion=item["portion"], route=route_key,
                 slot=slot_label if billing_mode == "campus_drop" else None,
                 member=item["member"], quantity=1, total=0, regular=0)
            for item in g["items"]
        ]
        al.set_field("group_size", len(g["members"]), flush=False)
        place_order(
            totals["total"], totals["regular_total"], group=True, budget_total=user_share,
            drop_point=drop_point, group_mode=billing_mode, venue=venue, fee_totals=totals,
        )
        S.group = None
        st.rerun()


def page_budget():
    topbar()
    navbar()
    context_strip()
    page_intro("Budget & settings", "Set your monthly food budget and see how much is left. You can change your campus at the bottom.")
    st.caption("All-in prices include all fees and taxes.")
    with st.form("budget_form", border=False):
        month = st.number_input("Monthly food budget (₹)", 500, 50000, int(S.month_budget), step=250,
                                help="Set the total amount you plan to spend on food this month.")
        already_spent = st.number_input("Already spent this month (₹) · optional", min_value=0,
                                        max_value=1000000, value=int(S.already_spent), step=100,
                                        help="Enter food spending from earlier this month, before using this app.")
        if st.form_submit_button("Save budget", type="primary", help="Save your monthly budget settings."):
            S.month_budget, S.already_spent = int(month), int(already_spent)
            al.log("set_budget", f"month {month}", budget_per_month=int(month))
            st.toast("Monthly budget saved")
            st.rerun()
    budget_meter()
    days_left = days_left_in_month(now())
    left = S.month_budget - month_spent()
    if left < 0:
        st.markdown(f"You're over your monthly budget by **{rupees(-left)}**.")
    else:
        st.markdown(f"That's about **{rupees(left / days_left)} per day** for the remaining {days_left} day(s).")
    st.markdown("##### This month")
    st.markdown(f"<div class='sub'>Already spent before using the app: {rupees(S.already_spent)}</div>",
                unsafe_allow_html=True)
    for o in S.orders:
        order_spend = o.get("budget_total", 0 if o.get("group") else o["total"])
        st.markdown(f"- {rupees(order_spend)} · {len(o['items'])} item(s)" + (" · your group share" if o["group"] else ""))
    with st.expander("Change campus"):
        campus_settings()


def page_plan():
    topbar("Weekly lunch plan via the 1 PM Campus Drop")
    navbar()
    context_strip()
    page_intro("Weekly lunch plan", "Choose a budget and we will suggest up to five weekday lunches.")
    budget = st.number_input("Weekly lunch budget (₹)", min_value=30, value=800, step=50, key="weekly_budget",
                             help="Set the total amount for this five-day lunch plan.")
    veg = st.checkbox("Veg only", key="weekly_veg", help="Only include vegetarian dishes.")
    plan = week_plan(int(budget), now(), veg=veg)
    total = sum(x["total"] for x in plan)
    st.markdown(f"## Your lunches this week · {rupees(total)} of {rupees(budget)}")
    st.caption("Campus Drop means many orders, one rider, delivered at a fixed time to a campus point. "
               "All-in prices include all fees and taxes.")
    if not plan:
        st.info("No lunches are available for this plan right now. Try again later or change the food preference.")
    for x in plan:
        d = DISHES[x["dish_id"]]
        with st.container(border=True):
            st.markdown(f"**{x['day']}** · {veg_dot(d)}{d['name']} ({x['portion']})<br>"
                        f"<span class='sub'>{RESTAURANTS[d['rest']]['name']} · Rating {d['rating']} / 5</span> · "
                        f"<span class='price'>{rupees(x['total'])}</span>", unsafe_allow_html=True)
    if total > budget:
        st.warning(f"The cheapest plan is {rupees(total - budget)} over your budget.")
    if st.button("Schedule all 5 lunches (simulated)", type="primary", key="plan_sched",
                 disabled=not plan, help="Schedule the suggested lunches for this demo."):
        al.log("schedule_week_plan", rupees(total), weekly_plan_used="yes")
        st.toast("Lunches scheduled for 1 PM, Mon–Fri (simulated)")



# ------------------------------------------------------------------ campus food map
CAMPUS_MAP_CENTRES = {
    "NMIMS MPSTME (Vile Parle)": (19.1030, 72.8360),
    "IIT Bombay (Powai)": (19.1334, 72.9133),
    "University of Mumbai (Kalina)": (19.0728, 72.8628),
    "St. Xavier's College (Fort)": (18.9430, 72.8310),
}


def restaurant_map_position(rid, restaurant, centre):
    """Create clearly illustrative map positions at each restaurant's stated campus distance."""
    import math
    ids = sorted(RESTAURANTS)
    angle = (ids.index(rid) * 137.508) % 360
    distance_km = float(restaurant.get("dist", 0.5))
    lat0, lon0 = centre
    lat = lat0 + (distance_km / 111.0) * math.cos(math.radians(angle))
    lon = lon0 + (distance_km / (111.0 * math.cos(math.radians(lat0)))) * math.sin(math.radians(angle))
    return lat, lon


OVERPASS_MIRRORS = ["https://overpass-api.de/api/interpreter",
                    "https://overpass.kumi.systems/api/interpreter",
                    "https://overpass.private.coffee/api/interpreter",
                    "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]


class OverpassUnavailable(Exception):
    pass


def fetch_osm_food_places(lat: float, lon: float, radius_m: int):
    """Real OpenStreetMap food places around a campus. Returns [] if every Overpass server is unavailable.
    Failures are not cached, so the next visit tries again."""
    try:
        return _fetch_osm_food_places(round(lat, 5), round(lon, 5), int(radius_m))
    except OverpassUnavailable:
        return []


@st.cache_data(ttl=3600, show_spinner="Loading nearby food places…")
def _fetch_osm_food_places(lat: float, lon: float, radius_m: int):
    query = f"""[out:json][timeout:18];
    (node[amenity~"^(restaurant|cafe|fast_food|food_court|ice_cream)"](around:{radius_m},{lat},{lon});
     way[amenity~"^(restaurant|cafe|fast_food|food_court|ice_cream)"](around:{radius_m},{lat},{lon});
     relation[amenity~"^(restaurant|cafe|fast_food|food_court|ice_cream)"](around:{radius_m},{lat},{lon});
     node[shop~"^(bakery|confectionery)"](around:{radius_m},{lat},{lon});
     way[shop~"^(bakery|confectionery)"](around:{radius_m},{lat},{lon}););
    out center tags;"""
    elements = None
    for url in OVERPASS_MIRRORS:
        try:
            response = requests.post(url, data={"data": query}, timeout=20,
                                     headers={"User-Agent": "FoodForThoughtStudentPrototype/1.0 (student project)",
                                              "Accept": "application/json"})
            response.raise_for_status()
            elements = response.json().get("elements", [])
            break
        except (requests.RequestException, ValueError, TypeError):
            continue
    if elements is None:
        raise OverpassUnavailable()
    places, seen = [], set()
    for item in elements:
        tags = item.get("tags", {})
        name = tags.get("name") or tags.get("brand") or tags.get("operator")
        if not name:
            continue
        coords = (item.get("lat"), item.get("lon")) if item.get("type") == "node" else (
            item.get("center", {}).get("lat"), item.get("center", {}).get("lon"))
        if not all(coords):
            continue
        key = (name.strip().lower(), round(float(coords[0]), 5), round(float(coords[1]), 5))
        if key in seen:
            continue
        seen.add(key)
        amenity = tags.get("amenity") or tags.get("shop") or "food"
        cuisine = tags.get("cuisine", "").replace(";", ", ").replace("_", " ")
        places.append({"name": name.strip(), "kind": amenity.replace("_", " ").title(),
                       "cuisine": cuisine, "lat": float(coords[0]), "lon": float(coords[1]),
                       "opening_hours": tags.get("opening_hours", ""),
                       "website": tags.get("website") or tags.get("contact:website", ""),
                       "phone": tags.get("phone") or tags.get("contact:phone", ""),
                       "osm_type": item.get("type", "node"), "osm_id": item.get("id")})
    return sorted(places, key=lambda x: x["name"].lower())


def google_maps_url(place):
    """Google Maps directions/search link for a real OSM place."""
    import urllib.parse
    query = f"{place['name']} {place['lat']},{place['lon']}"
    return "https://www.google.com/maps/dir/?api=1&destination=" + urllib.parse.quote(query)


def render_demo_map(centre):
    """Illustrative demo map: price pins, nearby list and sample menus (fictional data)."""
    st.markdown("### Demo map · sample restaurants")
    st.markdown("<div class='banner'>DEMO MAP · Restaurant names, menus, prices and distances here are fictional sample data. "
                "Pins are illustrative placements around the selected campus, not verified addresses. Do not use them for navigation.</div>",
                unsafe_allow_html=True)
    now_dt = now()
    cuisine_options = ["All cuisines"] + sorted({r["cuisine"].split(",")[0] for r in RESTAURANTS.values()})
    c1, c2 = st.columns(2)
    cuisine = c1.selectbox("Sample cuisine", cuisine_options, key="map_demo_cuisine")
    demo_radius = c2.selectbox("Sample radius", [0.5, 1.0, 1.5, 2.0, 3.0], index=3,
                               format_func=lambda x: f"Within {x:g} km", key="map_demo_radius")
    candidates = []
    for rid, rest in RESTAURANTS.items():
        dishes = [d for d in DISHES.values() if d["rest"] == rid]
        if not dishes or rest["dist"] > demo_radius:
            continue
        if cuisine != "All cuisines" and not rest["cuisine"].startswith(cuisine):
            continue
        cheapest = min(dishes, key=lambda d: d["price"])
        candidates.append((rid, rest, cheapest, is_open(rest, now_dt)))
    candidates.sort(key=lambda x: x[1]["dist"])
    if not candidates:
        st.info("No sample restaurants match. Try a bigger radius or another cuisine.")
        return

    # OpenStreetMap tiles need no API key (CARTO tiles now show an "API KEY REQUIRED" watermark).
    demo_map = folium.Map(location=centre, zoom_start=15, tiles="OpenStreetMap", control_scale=True)
    if S.theme == "dark":
        demo_map.get_root().header.add_child(folium.Element(
            "<style>.leaflet-tile-pane{filter:invert(1) hue-rotate(180deg) brightness(.85) saturate(.6);}</style>"))
    folium.Marker(location=centre, tooltip="Selected campus",
                  icon=folium.Icon(color="orange", icon="graduation-cap", prefix="fa")).add_to(demo_map)
    for rid, rest, cheapest, _ in candidates:
        lat, lon = restaurant_map_position(rid, rest, centre)
        pill = ("<div style='background:#fc8019;color:#171717;font-weight:700;font-size:12px;line-height:1;"
                "padding:5px 9px;border-radius:14px;white-space:nowrap;box-shadow:0 2px 6px rgba(0,0,0,.45);"
                "transform:translate(-50%,-50%);font-family:Arial,sans-serif;'>"
                f"{html.escape(rupees(cheapest['price']))}</div>")
        folium.Marker(location=(lat, lon), tooltip=f"{rest['name']} (sample)",
                      icon=folium.DivIcon(html=pill, icon_size=(70, 24), icon_anchor=(35, 12),
                                          class_name="demo-price-pin")).add_to(demo_map)

    map_left, list_right = st.columns([1.35, 1], gap="large")
    with map_left:
        st_folium(demo_map, height=520, width=None, key="demo_food_map", returned_objects=[])
    with list_right:
        st.markdown("### Nearby food spots")
        st.caption(f"{len(candidates)} sample places · sorted by distance")
        for rid, rest, cheapest, currently_open in candidates:
            with st.container(border=True):
                name_col, price_col = st.columns([3, 1])
                name_col.markdown(f"**{html.escape(rest['name'])}**")
                price_col.markdown(f"<div style='text-align:right;color:#fc8019'>From<br><b>{html.escape(rupees(cheapest['price']))}</b></div>",
                                   unsafe_allow_html=True)
                status = "Open now" if currently_open else "Closed now"
                st.caption(f"{rest['cuisine']} · {rest['dist']:.1f} km · {status} (demo)")
                st.caption(f"Popular budget pick: {cheapest['name']} · {rupees(cheapest['price'])}")
                if st.button("View food options", key=f"demo_view_{rid}", width="stretch"):
                    S.map_selected_restaurant = rid
                    st.rerun()

        selected_rid = S.get("map_selected_restaurant")
        if selected_rid in RESTAURANTS:
            rest = RESTAURANTS[selected_rid]
            st.markdown(f"#### {rest['name']} · Sample menu")
            for did, dish in DISHES.items():
                if dish["rest"] == selected_rid:
                    st.write(f"{dish['name']} — {rupees(dish['price'])}")
                    if st.button("View dish", key=f"map_demo_dish_{did}"):
                        open_dish(did, "Half" if dish.get("half") else "Full")
                        st.rerun()


PLACES_PAGE = 8


def distance_m(a, b):
    """Straight-line distance in metres between two (lat, lon) points."""
    import math
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 6371000 * 2 * math.asin(math.sqrt(h))


def page_map():
    topbar()
    navbar()
    context_strip()
    page_intro("Food map", "Real food places around your campus. Tap a place for directions in Google Maps.")

    if S.college == "Other":
        st.warning("Choose one of the supported campuses in Change Campus to search nearby places.")
        return

    centre = CAMPUS_MAP_CENTRES.get(S.college, CAMPUS_MAP_CENTRES["NMIMS MPSTME (Vile Parle)"])
    f1, f2 = st.columns([1, 1])
    radius = f1.selectbox("Search radius", [500, 1000, 1500, 2000, 3000], index=3,
                          format_func=lambda x: f"Within {x/1000:g} km", key="map_radius_real",
                          on_change=lambda: S.update(map_show=PLACES_PAGE))
    map_style = f2.selectbox("Map style", ["Light", "Dark"], index=0 if S.theme == "light" else 1,
                             key=f"map_style_real_{S.theme}")
    st.caption("Campus centre is an approximate reference point. Restaurant listings depend on OpenStreetMap coverage and may be incomplete or outdated.")

    with st.spinner("Finding nearby food places…"):
        real_places = fetch_osm_food_places(centre[0], centre[1], radius)

    if not real_places:
        st.warning("Live nearby-place data could not be loaded right now. Check your internet connection and try again. The demo restaurant list is still available below, but its pins are illustrative—not real addresses.")
    else:
        st.markdown(f"<span class='chip g'>LIVE OSM RESULTS</span> <span class='sub'>{len(real_places)} named places found · refreshes every 15 minutes</span>", unsafe_allow_html=True)
        # OpenStreetMap tiles need no API key (CARTO tiles now show an "API KEY REQUIRED" watermark).
        # Dark style = the same tiles with a CSS invert filter, like the demo map.
        map_obj = folium.Map(location=centre, zoom_start=16, tiles="OpenStreetMap", control_scale=True)
        if map_style == "Dark":
            map_obj.get_root().header.add_child(folium.Element(
                "<style>.leaflet-tile-pane{filter:invert(1) hue-rotate(180deg) brightness(.85) saturate(.6);}</style>"))
        folium.Circle(location=centre, radius=radius, color="#fc8019", weight=2,
                      fill=True, fill_opacity=.035, tooltip=f"{radius} m search radius").add_to(map_obj)
        folium.Marker(location=centre, tooltip="Selected campus",
                      popup=folium.Popup(html.escape(S.college), max_width=260),
                      icon=folium.Icon(color="orange", icon="graduation-cap", prefix="fa")).add_to(map_obj)
        for place in real_places:
            title = html.escape(place["name"])
            details = html.escape(place["kind"] + (" · " + place["cuisine"] if place["cuisine"] else ""))
            popup = (f"<div style='font-family:Arial;min-width:180px;color:#171717'><b>{title}</b><br>"
                     f"{details}<br><a href='{google_maps_url(place)}' target='_blank'>Directions in Google Maps</a></div>")
            folium.Marker((place["lat"], place["lon"]), tooltip=place["name"],
                          popup=folium.Popup(popup, max_width=280),
                          icon=folium.Icon(color="orange", icon="cutlery", prefix="fa")).add_to(map_obj)
        map_left, list_right = st.columns([1.35, 1], gap="large")
        with map_left:
            st_folium(map_obj, height=520, width=None, key="real_campus_food_map",
                      returned_objects=["last_object_clicked_popup"])
        with list_right:
            st.markdown("### Nearby places")
            name_filter = st.text_input("Search places", placeholder="e.g. pizza, café, dosa", key="map_place_filter",
                                        label_visibility="collapsed")
            for place in real_places:
                place["dist_m"] = distance_m(centre, (place["lat"], place["lon"]))
            listed = sorted(real_places, key=lambda p: p["dist_m"])
            if name_filter.strip():
                q = name_filter.strip().lower()
                listed = [p for p in listed if q in f"{p['name']} {p['kind']} {p['cuisine']}".lower()]
            shown = S.get("map_show", PLACES_PAGE)
            st.caption(f"Closest first · showing {min(shown, len(listed))} of {len(listed)}")
            for i, place in enumerate(listed[:shown]):
                with st.container(border=True):
                    st.markdown(f"**{html.escape(place['name'])}** <span class='small'>· {place['dist_m'] / 1000:.1f} km</span>",
                                unsafe_allow_html=True)
                    st.caption(place["kind"] + (f" · {place['cuisine']}" if place["cuisine"] else "")
                               + (f" · {place['opening_hours']}" if place["opening_hours"] else ""))
                    st.link_button("Directions", google_maps_url(place), width="stretch",
                                   key=f"real_place_directions_{i}")
            if shown < len(listed):
                if st.button(f"Show more ({len(listed) - shown} left)", key="map_show_more"):
                    S.map_show = shown + PLACES_PAGE
                    al.log("map_show_more", str(S.map_show))
                    st.rerun()
        st.caption("Source: OpenStreetMap contributors. Listings are community-maintained; verify hours and availability with the venue.")

    if real_places:
        with st.expander("Sample menus & student prices (demo data)"):
            render_demo_map(centre)
    else:
        render_demo_map(centre)


def page_feedback():
    if S.feedback_done:
        go("thanks")
        st.rerun()
        return
    topbar()
    navbar()
    context_strip()
    page_intro("Feedback", "Answer each question to submit; you can leave the comment blank.")
    if S.feedback_required:
        st.info("Please submit this full form before continuing. Other navigation returns you here.")
    scale = [1, 2, 3, 4, 5]
    with st.form("fb", border=False):
        use = st.radio("How likely are you to use Swiggy Campus mode?", scale, index=None, horizontal=True,
                       key="fb_use", format_func=lambda v: {1: "1 · Never", 2: "2", 3: "3 · Maybe",
                                                            4: "4", 5: "5 · Definitely"}[v],
                       help="Choose one rating from 1 (never) to 5 (definitely).")
        fav = st.selectbox("Favourite feature", FEATURES, index=None, placeholder="Choose a feature", key="fb_fav",
                           help="Choose the feature you like most.")
        liked = st.multiselect("What did you like? (pick as many as you want)", FEATURES, key="fb_liked",
                               placeholder="Choose everything you liked")
        st.markdown("**Rate each part** (1 = not useful, 5 = very useful)")
        set_limit_rating = st.radio("Set your limit (budgets, all-in prices)", scale, index=None, horizontal=True,
                                    key="fb_set_limit", help="Rate the budget and clear-pricing features.")
        r2 = st.radio("Pick with confidence (student ratings, hangout tables)", scale, index=None, horizontal=True,
                      key="fb_pick", help="Rate student reviews and nearby table information.")
        r3 = st.radio("Cheapest way (pickup, dine in, Campus Drop)", scale, index=None, horizontal=True,
                      key="fb_cheapest", help="Rate the ways to get food.")
        r4 = st.radio("Better together (group orders, split bill)", scale, index=None, horizontal=True,
                      key="fb_group", help="Rate group ordering and bill splitting.")
        rec = st.radio("Would you recommend it to friends?", ["Yes", "Maybe", "No"], index=None, horizontal=True,
                       key="fb_recommend", help="Choose whether you would recommend the app.")
        comment = st.text_area("What's missing or what would you change? (optional)", max_chars=1000,
                               help="Share any extra comments. This is optional.")
        sent = st.form_submit_button("Submit feedback", type="primary",
                                     help="Submit once every rating and choice has an answer.")
    if sent:
        missing = [label for label, answer in [
            ("How likely you are to use it", use),
            ("Favourite feature", fav),
            ("What did you like", liked or None),
            ("Set your limit rating", set_limit_rating),
            ("Pick with confidence rating", r2),
            ("Cheapest way rating", r3),
            ("Better together rating", r4),
            ("Recommendation", rec),
        ] if answer is None]
        if missing:
            st.error("Please answer: " + ", ".join(missing) + ".")
            return
        al.log("submit_feedback", f"use={use}, fav={fav}",
               fb_would_use_1to5=use, fb_favourite_feature=fav, fb_rate_set_limit=set_limit_rating, fb_rate_pick_confidence=r2,
               fb_rate_cheapest_way=r3, fb_rate_better_together=r4, fb_would_recommend=rec,
               fb_missing_or_comment=comment.strip(),
               feedback_submitted_ist=al._now().strftime("%Y-%m-%d %H:%M:%S"), fb_source="full form",
               fb_liked_features="; ".join(liked))
        S.feedback_done = True
        S.feedback_required = False
        S.feedback_form_open = False
        go("dish_reviews" if S.get("last_order") else "thanks")
        st.rerun()


def page_thanks():
    topbar()
    page_intro("Thank you!", "Your feedback is saved. You can continue exploring the app.")
    st.button("Go to Home", type="primary", key="th_home", on_click=go, args=("home",))


def page_admin():
    page_intro("Admin activity log", "Enter the admin password to view and download activity data.")
    pw = st.text_input("Admin password", type="password", help="Enter the password configured in Streamlit secrets.")
    try:
        expected = st.secrets["admin_password"]
    except Exception:
        expected = "admin"
    if pw != expected:
        st.caption("Set `admin_password` in Streamlit secrets. (Locally the default is `admin`.)")
        return
    store = al.get_store()
    st.markdown(f"Storage: **{{store.mode}}**" + (f" · {{store.error}}" if store.error else ""))
    df = store.read_all()
    st.metric("Users", len(df))
    if len(df):
        fb = df[df["fb_would_use_1to5"].astype(str).str.len() > 0]
        st.metric("Feedback submitted", len(fb))
    else:
        st.info("No activity has been recorded yet.")
    st.dataframe(df, width="stretch", hide_index=True)
    st.download_button("Download as Excel", al.excel_bytes(df), "swiggy_campus_user_activity.xlsx", type="primary")


# ------------------------------------------------------------------ feedback nudges
def feedback_nudges():
    if S.feedback_done or S.feedback_required or S.page in ("login", "order_done", "feedback", "dish_reviews"):
        return
    with st.container(key="fbbar"):
        st.button("Rate this idea · takes 30 sec", key="fbbar_btn", icon=nav_icon("feedback"), on_click=go, args=("feedback",))


# ------------------------------------------------------------------ router
try:
    admin = st.query_params.get("admin")
except Exception:
    admin = None
if admin:
    if S.feedback_required and not S.feedback_done:
        if S.feedback_form_open:
            S.page = "feedback"
            page_feedback()
        else:
            S.page = "order_done"
            page_order_done()
        feedback_nudges()
    else:
        page_admin()
else:
    al.get_store()  # start the background writer
    if not S.nickname and S.page != "login":
        S.page = "login"
    if S.feedback_required and not S.feedback_done:
        S.page = "feedback" if S.feedback_form_open else "order_done"
    if S.feedback_done and S.page == "feedback":
        S.page = "thanks"
    {"login": page_login, "verify": page_verify, "walkthrough": page_walkthrough, "home": page_home,
     "results": page_results, "dish": page_dish,
     "cart": page_cart, "order_done": page_order_done, "group": page_group, "budget": page_budget,
     "hangout": page_group,      "drop": page_drop,
     "plan": page_plan, "feedback": page_feedback,
     "dish_reviews": page_dish_reviews, "thanks": page_thanks, "map": page_map,
     }.get(S.page, page_home)()
    feedback_nudges()
