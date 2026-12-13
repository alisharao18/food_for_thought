"""Fictional campus restaurants, dishes and student reviews for the Swiggy Campus concept prototype.
All names, prices and reviews are made up for demonstration."""

# type: restaurant | cafe
# open/close in 24h hours; close > 24 means open past midnight (e.g. 27 = 3 AM)
# partner = "Campus Price partner": student tab shows the in-store price
RESTAURANTS = {
    "r2": dict(name="Bombay Tiffin Co.", cuisine="Thali, home-style", type="restaurant", dist=0.8,
               open=10, close=23, partner=True, dine_in=False, pickup=True, campus_drop=True),
    "r3": dict(name="Kathi Roll Corner", cuisine="Rolls, wraps", type="restaurant", dist=0.6,
               open=11, close=24.5, partner=True, dine_in=False, pickup=True, campus_drop=True),
    "r4": dict(name="Midnight Maggi Hub", cuisine="Maggi, late-night snacks", type="restaurant", dist=1.0,
               open=18, close=27, partner=True, dine_in=False, pickup=True, campus_drop=True),
    "r5": dict(name="Dosa Junction", cuisine="South Indian", type="restaurant", dist=1.2,
               open=7, close=22, partner=False, dine_in=True, pickup=True, campus_drop=True),
    "r6": dict(name="Biryani Baithak", cuisine="Biryani", type="restaurant", dist=1.8,
               open=12, close=24, partner=False, dine_in=False, pickup=True, campus_drop=True),
    "r7": dict(name="Pav Bhaji Point", cuisine="Street food", type="restaurant", dist=0.5,
               open=16, close=24, partner=True, dine_in=True, pickup=True, campus_drop=True),
    "r8": dict(name="Green Bowl Kitchen", cuisine="Healthy bowls, salads", type="restaurant", dist=1.5,
               open=9, close=22, partner=False, dine_in=False, pickup=True, campus_drop=True),
    "r9": dict(name="Brew & Lecture Café", cuisine="Café, sandwiches", type="cafe", dist=0.4,
               open=9, close=23, partner=True, dine_in=True, pickup=True, campus_drop=False,
               tables=8, slow_hours=[(15, 18)]),
    "r10": dict(name="Pizza Pitstop", cuisine="Pizza", type="restaurant", dist=2.0,
                open=11, close=26, partner=False, dine_in=False, pickup=True, campus_drop=True),
    "r11": dict(name="The Study Room Café", cuisine="Café, waffles, shakes", type="cafe", dist=0.9,
                open=10, close=23, partner=True, dine_in=True, pickup=True, campus_drop=False,
                tables=12, slow_hours=[(11, 13), (15, 18)]),
}

# price = full portion (in-store price, ₹). half = half / single-serve portion price (None if not offered)
# rating = average student rating; n = number of student ratings; prep = minutes
# meal tags help the smart search ("breakfast", "lunch", "dinner", "snack", "late")
DISHES = {
    "d5": dict(rest="r2", name="Maharashtrian Thali", veg=True, price=140, half=90, rating=4.5, n=367, prep=12,
               meal=["lunch", "dinner"], tags=["Like home food", "Filling"]),
    "d6": dict(rest="r2", name="Dal Khichdi + Papad", veg=True, price=110, half=70, rating=4.3, n=198, prep=10,
               meal=["lunch", "dinner"], tags=["Light", "Comfort food"]),
    "d7": dict(rest="r2", name="Chicken Thali", veg=False, price=190, half=120, rating=4.4, n=254, prep=14,
               meal=["lunch", "dinner"], tags=["Filling", "Spicy"]),
    "d8": dict(rest="r3", name="Paneer Tikka Roll", veg=True, price=110, half=None, rating=4.4, n=301, prep=8,
               meal=["lunch", "dinner", "snack", "late"], tags=["Spicy", "Easy to eat"]),
    "d9": dict(rest="r3", name="Chicken Kathi Roll", veg=False, price=130, half=None, rating=4.6, n=455, prep=8,
               meal=["lunch", "dinner", "snack", "late"], tags=["Best seller", "Spicy"]),
    "d10": dict(rest="r3", name="Egg Roll", veg=False, price=80, half=None, rating=4.2, n=210, prep=6,
                meal=["snack", "late", "dinner"], tags=["Cheap", "Quick"]),
    "d11": dict(rest="r4", name="Cheese Maggi", veg=True, price=70, half=None, rating=4.5, n=622, prep=6,
                meal=["late", "snack", "dinner"], tags=["Late-night hero", "Comfort food"]),
    "d12": dict(rest="r4", name="Egg Bhurji Pav", veg=False, price=90, half=None, rating=4.3, n=280, prep=8,
                meal=["late", "dinner", "breakfast"], tags=["Filling", "Spicy"]),
    "d13": dict(rest="r4", name="Masala Chai + Bun Maska", veg=True, price=45, half=None, rating=4.4, n=390, prep=4,
                meal=["late", "snack", "breakfast"], tags=["Cheap", "Study fuel"]),
    "d14": dict(rest="r5", name="Mysore Masala Dosa", veg=True, price=120, half=None, rating=4.4, n=240, prep=10,
                meal=["breakfast", "lunch", "dinner"], tags=["Crispy", "Spicy chutney"]),
    "d15": dict(rest="r5", name="Idli Vada Combo", veg=True, price=90, half=None, rating=4.2, n=190, prep=7,
                meal=["breakfast", "snack"], tags=["Light", "Quick"]),
    "d16": dict(rest="r5", name="Mini Meals (South Indian)", veg=True, price=150, half=100, rating=4.3, n=120, prep=10,
                meal=["lunch", "dinner"], tags=["Filling"]),
    "d17": dict(rest="r6", name="Chicken Dum Biryani", veg=False, price=240, half=160, rating=4.5, n=512, prep=15,
                meal=["lunch", "dinner", "late"], tags=["Best seller", "Big portion"]),
    "d18": dict(rest="r6", name="Veg Biryani", veg=True, price=180, half=120, rating=4.0, n=176, prep=15,
                meal=["lunch", "dinner"], tags=["Big portion"]),
    "d19": dict(rest="r7", name="Pav Bhaji", veg=True, price=100, half=65, rating=4.6, n=488, prep=7,
                meal=["dinner", "snack", "late"], tags=["Butter loaded", "Best seller"]),
    "d20": dict(rest="r7", name="Vada Pav (2 pcs)", veg=True, price=40, half=None, rating=4.3, n=356, prep=4,
                meal=["snack", "late", "breakfast"], tags=["Cheap", "Quick"]),
    "d21": dict(rest="r7", name="Cheese Masala Pav", veg=True, price=90, half=None, rating=4.2, n=145, prep=6,
                meal=["snack", "dinner"], tags=["Cheesy"]),
    "d22": dict(rest="r8", name="Paneer Protein Bowl", veg=True, price=190, half=130, rating=4.3, n=150, prep=10,
                meal=["lunch", "dinner"], tags=["High protein", "Healthy"]),
    "d23": dict(rest="r8", name="Chicken Quinoa Bowl", veg=False, price=230, half=150, rating=4.4, n=132, prep=10,
                meal=["lunch", "dinner"], tags=["High protein", "Healthy"]),
    "d24": dict(rest="r9", name="Grilled Veg Sandwich", veg=True, price=110, half=None, rating=4.1, n=210, prep=8,
                meal=["breakfast", "snack", "lunch"], tags=["Quick"]),
    "d25": dict(rest="r9", name="Cold Coffee", veg=True, price=120, half=None, rating=4.5, n=430, prep=5,
                meal=["snack", "breakfast"], tags=["Study fuel", "Best seller"]),
    "d26": dict(rest="r9", name="Peri Peri Fries", veg=True, price=130, half=80, rating=4.2, n=260, prep=7,
                meal=["snack", "late"], tags=["Shareable"]),
    "d27": dict(rest="r10", name="Margherita Pizza (7\")", veg=True, price=180, half=None, rating=4.0, n=330, prep=15,
                meal=["dinner", "late", "lunch"], tags=["Shareable"]),
    "d28": dict(rest="r10", name="Chicken Tikka Pizza (7\")", veg=False, price=260, half=None, rating=4.3, n=290, prep=15,
                meal=["dinner", "late"], tags=["Shareable", "Spicy"]),
    "d29": dict(rest="r11", name="Belgian Waffle", veg=True, price=150, half=None, rating=4.6, n=310, prep=8,
                meal=["snack", "late"], tags=["Dessert", "Best seller"]),
    "d30": dict(rest="r11", name="Oreo Shake", veg=True, price=140, half=None, rating=4.4, n=280, prep=5,
                meal=["snack"], tags=["Dessert"]),
    "d31": dict(rest="r11", name="Pasta in Red Sauce", veg=True, price=170, half=None, rating=4.0, n=140, prep=12,
                meal=["lunch", "dinner"], tags=["Filling"]),
}

# Verified-student reviews (fictional) per dish: (nickname, year, text, tags)
REVIEWS = {
    "d5": [("pune_vibes", "1st yr", "Tastes like home. Half thali is enough for lunch.", ["Half is enough", "Worth it"]),
           ("caffeine_coder", "4th yr", "Puran poli on Fridays!!", ["Worth it"])],
    "d9": [("roll_with_it", "2nd yr", "Best roll near campus, spicy but not crazy.", ["Medium spicy", "Worth it"]),
           ("night_owl", "3rd yr", "Comes hot even with Campus Drop.", ["Enough for one"])],
    "d11": [("night_owl", "3rd yr", "Saviour during exam weeks at 1 AM.", ["Late-night hero", "Worth it"]),
            ("maggi_maniac", "1st yr", "Ask for extra cheese, trust me.", ["Enough for one"])],
    "d17": [("biryani_bandit", "2nd yr", "Half portion feeds one person easily. Full is for two.", ["Half is enough", "Shareable"]),
            ("budget_bae", "3rd yr", "Pricey but great for birthdays.", ["Worth it for groups"])],
    "d19": [("pav_lover", "1st yr", "Super buttery. Order extra pav.", ["Worth it", "Medium spicy"]),
            ("hostel_hungry", "2nd yr", "Cheaper if you pick up, it's 5 min away.", ["Pick up tip"])],
    "d22": [("gym_rat", "4th yr", "Good protein for the price, a bit bland.", ["Healthy", "Mild"])],
    "d25": [("caffeine_coder", "4th yr", "Student price in the afternoon is a steal.", ["Worth it", "Slow-hour deal"])],
    "d29": [("dessert_first", "2nd yr", "Big enough to share between two.", ["Shareable", "Worth it"])],
    "d14": [("dosa_diaries", "3rd yr", "Chutney is spicy, dosa is huge.", ["Spicy", "Enough for one"])],
}
DEFAULT_REVIEWS = [("campus_foodie", "2nd yr", "Decent for the price. Would order again.", ["Worth it"])]

# Campus Drop slots: (label, hour, minute). Orders close 30 min before the slot.
CAMPUS_SLOTS = [("Breakfast", 8, 30), ("Lunch", 13, 0), ("Snacks", 17, 0), ("Dinner", 20, 0), ("Late night", 22, 30)]

COLLEGES = [
    "NMIMS MPSTME (Vile Parle)",
    "IIT Bombay (Powai)",
    "University of Mumbai (Kalina)",
    "St. Xavier's College (Fort)",
    "Other",
]

COLLEGE_DROP_POINTS = {
    "NMIMS MPSTME (Vile Parle)": [
        "Hostel A – Swiggy shelf",
        "Hostel B – Swiggy shelf",
        "Main gate – Swiggy locker",
        "Library block – pickup desk",
    ],
    "IIT Bombay (Powai)": [
        "Hostel 12 – Swiggy shelf",
        "Main gate – Swiggy locker",
        "Central library – pickup desk",
    ],
    "University of Mumbai (Kalina)": [
        "Hostel – Swiggy shelf",
        "Main gate – Swiggy locker",
        "Library block – pickup desk",
    ],
    "St. Xavier's College (Fort)": [
        "College gate – Swiggy locker",
        "Library block – pickup desk",
    ],
    "Other": [
        "Main gate – Swiggy locker",
        "Library block – pickup desk",
        "Student common room – Swiggy shelf",
    ],
}

FEATURES = ["All-in prices (no surprise fees)", "Budget limits & warnings", "Student ratings & reviews",
            "Smart search (budget + time)", "Cheapest route (pickup / dine-in / Campus Drop)",
            "Campus Drop slots & morning pre-order", "Group orders & split bill", "Hangout tables & slow-hour café prices",
            "Half / student portions"]
