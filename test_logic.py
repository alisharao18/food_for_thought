import unittest
from datetime import datetime

from logic import (cart_totals, clock_text, days_left_in_month, monthly_budget_overage, slot_text,
                   split_shared_fee, group_available_slots, group_eligible_dishes, group_order_totals)


class CartPricingTests(unittest.TestCase):
    def setUp(self):
        self.item = dict(
            dish_id="d5",
            quantity=1,
            food=100,
            delivery=5,
            platform=5,
            packaging=10,
            tax=5,
        )

    def test_two_dishes_from_one_restaurant_charge_shared_fees_once(self):
        second = dict(self.item, dish_id="d6", food=200, tax=10)

        totals = cart_totals([self.item, second])

        self.assertEqual(totals, dict(food=300, delivery=5, platform=5, packaging=20, tax=15, total=345))

    def test_two_restaurants_charge_delivery_once_per_restaurant(self):
        second = dict(self.item, dish_id="d8")

        totals = cart_totals([self.item, second])

        self.assertEqual(totals, dict(food=200, delivery=10, platform=5, packaging=20, tax=10, total=245))

    def test_quantity_multiplies_food_and_packaging_not_shared_fees(self):
        double = dict(self.item, quantity=2)

        totals = cart_totals([double])

        self.assertEqual(totals, dict(food=200, delivery=5, platform=5, packaging=20, tax=10, total=240))

    def test_shared_fee_for_three_people_sums_to_exact_total(self):
        shares = split_shared_fee(10, 3)

        self.assertEqual(shares, [4, 3, 3])
        self.assertEqual(sum(shares), 10)


class DaysLeftTests(unittest.TestCase):
    def test_days_left_includes_today_and_respects_month_length(self):
        self.assertEqual(days_left_in_month(datetime(2025, 1, 1)), 31)
        self.assertEqual(days_left_in_month(datetime(2025, 1, 30)), 2)
        self.assertEqual(days_left_in_month(datetime(2025, 1, 31)), 1)


class MonthlyBudgetTests(unittest.TestCase):
    def test_overage_counts_only_amount_that_crosses_or_exceeds_budget(self):
        self.assertEqual(monthly_budget_overage(900, 1000, 100), 0)
        self.assertEqual(monthly_budget_overage(900, 1000, 150), 50)
        self.assertEqual(monthly_budget_overage(1050, 1000), 50)

    def test_group_overage_can_use_only_the_users_share(self):
        self.assertEqual(monthly_budget_overage(900, 1000, 120), 20)


class SlotTextTests(unittest.TestCase):
    def test_clock_text_formats_without_platform_specific_directives(self):
        self.assertEqual(clock_text(datetime(2025, 1, 1, 9, 30)), "9:30 AM")

    def test_formats_slot_time_without_platform_specific_directives(self):
        now = datetime(2025, 1, 1, 8)
        slot = datetime(2025, 1, 1, 9, 30)

        self.assertEqual(slot_text("Lunch", slot, now), "Lunch · Today 9:30 AM")


class GroupOrderingTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2025, 1, 1, 10)

    def test_pickup_eligibility_uses_arrival_time_without_requiring_a_slot(self):
        start = datetime(2025, 1, 1, 10, 11)
        end = datetime(2025, 1, 1, 10, 13)

        options = group_eligible_dishes(self.now, "pickup", start, end)

        d5 = next(option for option in options if option["dish_id"] == "d5" and option["portion"] == "Full")
        self.assertEqual(d5["ready_at"], datetime(2025, 1, 1, 10, 12))
        self.assertIsNone(d5["route"]["slot"])

    def test_pickup_can_be_scheduled_after_a_restaurant_opens(self):
        closed_now = datetime(2025, 1, 1, 8)
        start = datetime(2025, 1, 1, 10, 11)
        end = datetime(2025, 1, 1, 10, 13)

        options = group_eligible_dishes(closed_now, "pickup", start, end)

        self.assertTrue(any(
            option["dish_id"] == "d5" and option["ready_at"] == datetime(2025, 1, 1, 10, 12)
            for option in options
        ))

    def test_campus_drop_options_match_the_selected_slot_and_window(self):
        slot = datetime(2025, 1, 1, 13)

        options = group_eligible_dishes(
            self.now, "campus_drop", datetime(2025, 1, 1, 12), datetime(2025, 1, 1, 14), slot=slot
        )

        self.assertTrue(any(option["dish_id"] == "d5" for option in options))
        self.assertEqual(group_eligible_dishes(
            self.now, "campus_drop", datetime(2025, 1, 1, 12), datetime(2025, 1, 1, 14),
            slot=datetime(2025, 1, 1, 12, 30),
        ), [])

    def test_dine_out_is_limited_to_one_restaurant_and_has_no_fees(self):
        items = [
            dict(member="You", dish_id="d14", portion="Full"),
            dict(member="Riya", dish_id="d15", portion="Full"),
        ]

        totals = group_order_totals(items, "dine_out", datetime(2025, 1, 1, 15))

        self.assertEqual(
            {fee: totals[fee] for fee in ("delivery", "platform", "packaging")},
            {"delivery": 0, "platform": 0, "packaging": 0},
        )
        self.assertEqual(sum(totals["shares"].values()), totals["total"])
        with self.assertRaisesRegex(ValueError, "one restaurant"):
            group_order_totals(items + [dict(member="Kabir", dish_id="d9", portion="Full")],
                               "dine_out", datetime(2025, 1, 1, 15))

    def test_pickup_charges_platform_once_packaging_per_item_and_splits_share(self):
        items = [
            dict(member="You", dish_id="d5", portion="Full"),
            dict(member="Riya", dish_id="d6", portion="Full"),
        ]

        totals = group_order_totals(items, "pickup", self.now)

        self.assertEqual(totals["delivery"], 0)
        self.assertEqual(totals["platform"], 3)
        self.assertEqual(totals["packaging"], 20)
        self.assertEqual(totals["shares"], {"You": 159, "Riya": 127})
        self.assertEqual(sum(totals["shares"].values()), totals["total"])

    def test_campus_drop_charges_shared_fees_once_and_splits_three_shares_exactly(self):
        items = [
            dict(member="You", dish_id="d5", portion="Full"),
            dict(member="Riya", dish_id="d6", portion="Full"),
            dict(member="Kabir", dish_id="d7", portion="Full"),
        ]

        totals = group_order_totals(items, "campus_drop", self.now, slot=datetime(2025, 1, 1, 13))

        self.assertEqual(totals["delivery"], 5)
        self.assertEqual(totals["platform"], 5)
        self.assertEqual(totals["packaging"], 30)
        self.assertEqual([row["shared_fee"] for row in totals["rows"].values()], [4, 3, 3])
        self.assertEqual(sum(totals["shares"].values()), totals["total"])

    def test_no_campus_slot_in_window_returns_the_next_available_slot(self):
        slots = group_available_slots(
            self.now, datetime(2025, 1, 1, 10, 30), datetime(2025, 1, 1, 11)
        )
        next_slots = group_available_slots(self.now)

        self.assertEqual(slots, [])
        self.assertEqual(next_slots[0], ("Lunch", datetime(2025, 1, 1, 13)))


if __name__ == "__main__":
    unittest.main()


def test_search_future_window_and_veg_filter():
    """A later time window still finds food (orders are scheduled), and Veg only removes non-veg dishes."""
    from data import DISHES
    from logic import now_ist, search
    dt = now_ist(13)
    window = dict(budget=150, people=1, from_dt=dt.replace(hour=19, minute=0), to_dt=dt.replace(hour=21, minute=0),
                  distance=2.0, veg=False)
    results, _, _ = search(window, dt)
    assert results, "an evening window searched at 1 PM should return options"
    assert all(window["from_dt"] <= r["best"]["ready_at"] <= window["to_dt"] for r in results)
    assert any(not DISHES[r["dish_id"]]["veg"] for r in results)
    veg_results, _, _ = search(dict(window, veg=True), dt)
    assert veg_results and all(DISHES[r["dish_id"]]["veg"] for r in veg_results)
