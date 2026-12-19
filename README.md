# Swiggy Campus mode: concept prototype

A polished, mobile-first Streamlit prototype of **Swiggy Campus mode**, a student mode for Swiggy, built for the
**Swiggy Food For Thought 2.0** challenge. It's meant to be shared in class groups to test whether students like the idea.
Every tap and the feedback form are logged to a **Google Sheet, one row per user**. Dish reviews are public and
saved separately, one review per row in the Sheet's `reviews` tab.

> Student-made concept prototype, **not an official Swiggy product**. Restaurants, prices and reviews are fictional,
> and no real orders or payments happen. The app shows this notice on the first screen.

## What's inside

| Layer | In the prototype |
|---|---|
| First visit | After login and optional simulated student verification, a short walkthrough tour explains search, group and dine-out options, monthly budgets and Campus Drop. Reopen it from Help. A checklist on Home invites you to try each headline feature. |
| Home | Feature tiles open Campus Drop, Find food, Eat with friends, Food map and Weekly lunches. Start with Just me or With friends, see the monthly budget left, then search by budget and time. Demo-time controls are at the bottom. |
| Search | Set a per-person budget, time window, distance and vegetarian filter; choose **With friends** to search for a group. The per-person amount applies only to that search. |
| Campus Drop | Pick a fixed time slot and a campus drop point, then add food for that slot. Many orders share one rider and one delivery fee, so it costs less than regular delivery. Orders close 30 minutes before each slot, and you can order ahead for tomorrow. |
| 1. Set your limit | Monthly food budget, optional amount already spent, all-in prices (fees included), and clear over-budget amounts |
| 2. Pick with confidence | Student ratings and reviews, half or full portions, hangout tables with café slow-hour student prices |
| 3. Cheapest way | For every dish: regular delivery vs **Campus Drop** (batched slot to a campus drop point) vs **pick up** vs **dine in**, with the cheapest highlighted and the savings shown |
| 4. Better together | First choose **Dine out together** (one restaurant and table time, no delivery/platform/packaging fees) or **Order separately** (pickup with no slot, or Campus Drop with one shared slot and a required campus drop point). Only dishes available in the chosen time window are listed; fees are split fairly, and only your share counts toward your monthly budget. |
| Light / dark mode | A **Dark mode** switch at the top of every screen (and on the sign-in page) swaps the whole app between dark and light themes. The Food Map's tile style follows the chosen theme by default. |
| Navigation and help | A sticky navigation bar shows Home, Campus Drop, Friends, Map and Cart, with a More menu for Budget, Weekly plan, Feedback and How it works. A context strip shows your drop point, the next Campus Drop slot and budget left. Each screen opens with a title and a plain-language instruction, and inputs carry help tooltips. |
| Feedback | After the first order, **Continue** opens the full required feedback form and other navigation returns to it until submission. Ratings and choices are required; the comment is optional. Optional per-dish reviews follow; the review form explains that the nickname and review are public. Reviews are shared across users and cached on dish pages for about 30 seconds. The sticky **"Rate this idea"** bar stays until feedback is submitted. Feedback is requested at most once per session. |

## UI changes

- **Type sizes:** every label is at least 12px and body or subtext is at least 13px, so nothing is hard to read on a phone.
- **Focus rings:** buttons and inputs show a visible outline when reached by keyboard or tap.
- **No colour alone:** every coloured chip and tag carries readable text, so meaning is not conveyed by colour only.
- **Contrast:** muted and navigation-ink text meet WCAG AA against the background in both light and dark themes.
- **Fonts:** one display font (Playfair Display) for headings and one body font (Manrope); no other type families are mixed in.
- **Spacing:** sections use consistent spacing, each screen opens with a title and plain-language instruction, and there is one main heading style per page.
- **Responsive:** checked at 390px, 768px and 1280px widths in light and dark themes so the nav bar, context strip and feedback bar do not stack awkwardly.

"Campus Drop" means many orders, one rider, delivered at a fixed time to a campus point. **All-in** prices include all fees
and taxes; a **half portion** is a smaller serving, and a **slow-hour price** is a lower price offered during quieter café hours.
"Demo controls" at the bottom of Home let testers pretend it's 8 AM, 1 PM, 4 PM, 9 PM or 1 AM, to see Campus Drop slots,
café slow hours and late-night options.

## Files

```
app.py                  # all screens
logic.py                # pricing, routes, group availability and bills, monthly budget, weekly plan
data.py                 # fictional restaurants, dishes, reviews, slots
activity_log.py         # user activity and shared reviews to Google Sheet (or local files)
theme.py                # light and dark theme colours + all app CSS
requirements.txt
.streamlit/config.toml  # Swiggy-orange theme
.streamlit/secrets.toml.example
```

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

Without Google credentials, activity logs go to `logs/user_activity.xlsx` and reviews go to `logs/reviews.csv`.
Open `http://localhost:8501/?admin=1`
(password `admin` locally) to see and download them.

Run the pricing, monthly-budget, calendar and review-storage tests with `python -m unittest test_logic.py test_reviews.py`.

The per-person amount on the search form filters only that search. Monthly budget tracking starts at ₹0 unless
you enter an optional amount already spent. Cart delivery is charged once per restaurant, the platform fee once
per order, packaging per item, and tax on food; shared Campus Drop fees are divided into whole-rupee shares.
Going over budget never blocks search or ordering: results are sorted cheapest first and show their monthly-budget
impact, while checkout requires a **Yes, order anyway** confirmation when your order or group share exceeds the budget.
Use **Update monthly budget** to change the limit at any time.

## Set up the Google Sheet log (about 10 minutes, one time)

1. Go to <https://console.cloud.google.com/>, create a project (for example `swiggy-campus`).
2. **APIs & Services > Library**: enable **Google Sheets API** and **Google Drive API**.
3. **APIs & Services > Credentials > Create credentials > Service account**. Give it a name and click Done.
4. Open the service account, go to **Keys > Add key > Create new key > JSON**. A `.json` file downloads.
5. Create a new Google Sheet (any name). Click **Share** and add the service account's `client_email`
   (from the JSON) as an **Editor**.
6. Keep the JSON file private and **never commit it to GitHub**.

The app creates a `users` tab for activity and a `reviews` tab with `time, nickname, dish_id, stars, text`
the first time each store connects.

## Deploy on Streamlit Community Cloud

1. Push this folder to a GitHub repo. `.gitignore` already keeps secrets and local logs out.
2. Go to <https://share.streamlit.io> > **Create app** > pick the repo, branch, and `app.py`.
3. **Advanced settings > Secrets**: paste the contents of `.streamlit/secrets.toml.example`, filled in:
   - `admin_password`: anything you like
   - `[sheet] url`: your Google Sheet's URL
   - `[gcp_service_account]`: copy every field from the downloaded JSON
     (keep the `\n` line breaks inside `private_key` exactly as they are)
4. Deploy, then share the app link in your class groups.
5. Watch results live in the Google Sheet (**File > Download > Microsoft Excel** for an .xlsx file),
   or open `<your-app-url>/?admin=1` to view and download.

## What the log records (one row per user)

`user_id, nickname, student_verified, first_seen_ist, last_active_ist, minutes_in_app, total_taps, screens_visited,
searches_count, search_queries, example_chips_tapped, dishes_viewed, portions_chosen, items_added, routes_chosen,
campus_drop_slots, drop_point, legacy_budget_per_meal, budget_per_month, budget_warnings_seen, weekly_plan_used,
hangout_searches, tables_reserved, group_created, group_size, group_items, split_requests_sent, orders_placed,
order_total_rs, money_saved_vs_regular_rs, fb_would_use_1to5, fb_favourite_feature, fb_rate_set_limit,
fb_rate_pick_confidence, fb_rate_cheapest_way, fb_rate_better_together, fb_would_recommend, fb_missing_or_comment,
feedback_submitted_ist, activity_trail, fb_source (popup / full form), fb_prompts_shown, legacy_fb_prompts_dismissed`

`activity_trail` is a time-stamped list of every tap, for example `14:02:11 search: ₹200, 90 minutes | 14:02:30 add_to_cart: ...`.

Notes:
- Users only enter a nickname, and the first screen asks for consent before anything is recorded.
- Writes are batched every 5 seconds for all users together, to stay within Google Sheets API limits.
  If a user closes the app within a few seconds of their last tap, that last tap may be missed.
- One row per **visit**: a user who reopens the link later shows up as a new row with the same nickname.

## How Swiggy MCP fits in (for the demo video)

The structured search is a prototype stand-in for an AI assistant. In the real product, the assistant could call
Swiggy's MCP tools (restaurant and menu search, cart, slots, checkout) to turn
"dinner for 4 under ₹150 each before 10 PM" into a ready group cart.


## Campus Food Map (demo)

The app includes a refined dark-theme interface and an interactive map under **Food Map** in the navigation. The landing and home screens use editorial food imagery loaded from Unsplash (an internet connection is required for those remote images). It supports the four sample campuses listed in the college selector and filters by cuisine, campus radius and open-now status. Restaurant pins show sample menu starting prices and a menu snapshot.

**Important demo-data note:** restaurant names, menus, ratings and distances are fictional sample data. Map pins are illustrative placements around the selected campus based on the sample distance values; they are not verified restaurant addresses or live business listings. Replace these with verified restaurant coordinates and current menu data before presenting the map as a real-world locator. Map tiles require an internet connection.

## Updated mobile + live campus map edition

This edition adds phone-focused responsive styling, hover/tap-friendly interactions, a small set of custom orange food illustrations in `assets/icons/`, and a live nearby-food lookup on the Food Map page.

### Real map and Google Maps navigation
- Nearby named food places are queried from OpenStreetMap's Overpass API around the selected supported campus.
- Map markers and the nearby list use coordinates returned by OpenStreetMap; the Directions button opens Google Maps with that destination.
- No Google Maps API key is needed for the external directions link. This is not an embedded Google Maps SDK map.
- OpenStreetMap coverage can be incomplete, hours/venue details may be missing or outdated, and Overpass may occasionally be unavailable or rate-limited.
- The sample Food For Thought restaurant/menu data remains in an expander and is explicitly labelled illustrative. It must not be used for navigation.

### Run locally
```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

For the best mobile check, open the local/network Streamlit URL on your phone while the phone and computer are on the same Wi-Fi. Streamlit's mobile layout is responsive, but this is still a Streamlit web app rather than a native Android/iOS app.
