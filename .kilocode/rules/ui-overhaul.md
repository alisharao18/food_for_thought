# Project context
This is "Food For Thought", a Streamlit concept prototype of a Swiggy student mode, built for the
Swiggy Food For Thought 2.0 challenge. Students test it from a link on their phones, so mobile
(390px wide) matters as much as desktop. Evaluators said it is "not user friendly and does not show
all features properly (nav bar, the hostel / scheduled booking system)". Our job is to fix
discoverability and navigation WITHOUT changing the business logic.

# Where things are
- Work ONLY in the outer project folder. IGNORE the nested duplicate folder
  food_for_thought-main/food_for_thought-main/ completely.
- app.py: all screens. A manual router at the bottom of the file maps st.session_state.page to a
  page_* function. Navigation uses go(page) as an on_click callback, which also calls al.log().
- theme.py: THEMES (light/dark colour variables) + BASE_CSS. Streamlit components are styled via
  data-testid selectors and container keys (for example .st-key-navbar, .st-key-fbbar).
- logic.py: pricing, routes, slots (upcoming_slots, slot_text, clock_text, group_available_slots),
  monthly budget, week_plan. DO NOT change pricing or availability logic.
- data.py: DISHES, RESTAURANTS, CAMPUS_SLOTS, COLLEGES, COLLEGE_DROP_POINTS.
- activity_log.py: user-activity logging to Google Sheet / local Excel. Keep every existing
  al.log(...) call. New screens must also log via go() so screens_visited keeps working.
- test_logic.py, test_reviews.py: must still pass with `python -m unittest test_logic.py test_reviews.py`.

# Hard rules
1. Do not change function names that other code calls, existing session_state keys, or existing
   widget keys unless a task says so (widget keys feed the CSS and the logging).
2. Keep Streamlit-only. No new heavy dependencies. Anything newer than Streamlit 1.50 is not allowed
   (requirements.txt says streamlit>=1.50). st.dialog, st.pills, st.segmented_control and
   st.container(key=...) are fine.
3. Every colour must come from the CSS variables in theme.py and must work in BOTH light and dark.
   Add new variables to BOTH theme dicts if you need them.
4. Readability minimums: body text 14px or more, navigation and button labels 13px or more, no
   all-caps monospace for anything a user must read to navigate, touch targets 44px or more tall on
   mobile, contrast at least WCAG AA.
5. Plain, friendly English. Short labels. No jargon without a one-line explanation (for example:
   "Campus Drop: many orders, one rider, one fixed time, delivered to your hostel shelf").
6. Student-made prototype notice and "simulated payment" text must stay visible.
7. After each task: run the tests, run `streamlit run app.py`, and mentally check 390px and 1280px
   widths in both light and dark theme. Report what you changed, file by file.
8. Make the smallest set of changes that fully achieves the task. Do not reformat unrelated code.
# Professional look: NO EMOJIS (overrides anything else in these rules)
9. Never use emoji characters anywhere a user can see them: labels, headings, buttons, toasts,
   captions, chips, tiles, page_icon, README screenshots text. This includes check marks, stars,
   arrows and symbols that render as emoji. Do not use st.balloons() or st.snow().
10. Icons: use Streamlit's built-in Material icons through the icon parameter, for example
    st.button("Home", icon=":material/home:"), st.popover("More", icon=":material/menu:"),
    st.page_link(..., icon=":material/map:"). Inside markdown text, the same shortcode works
    (":material/check_circle:"). In raw HTML strings passed with unsafe_allow_html, use plain text
    or a small inline SVG, never an emoji. Use the SVG files in assets/icons/ if a custom icon is
    needed.
11. Ratings are written as plain text, for example "4.5 / 5 from 120 students". Verified students
    get a small "Verified" chip, not a tick emoji.
12. Tone: calm, clear, product-grade copy. No exclamation marks in headings, no playful slang.
13. Existing logic must keep working when an emoji is removed. Before deleting an emoji from a
    string, search for any code that compares, splits, startswith()s or dict-keys on that string
    (for example radio options like "Just me" or the "who" preference in page_home) and update
    every place together. Session keys and log event names must stay unchanged.
14. After any change, run this check from the project root and make sure it prints nothing:
    python scan_emoji.py
    (Prompt A creates scan_emoji.py.)