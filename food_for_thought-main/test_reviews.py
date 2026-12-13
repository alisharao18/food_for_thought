import csv
import os
import tempfile
import unittest
from unittest.mock import patch

from activity_log import REVIEW_COLUMNS, _ReviewStore


class FakeWorksheet:
    def __init__(self):
        self.rows = []
        self.read_count = 0

    def append_row(self, values, value_input_option):
        self.rows.append(dict(zip(REVIEW_COLUMNS, values)))

    def get_all_records(self, expected_headers):
        self.read_count += 1
        return list(self.rows)


class FailingWorksheet(FakeWorksheet):
    def append_row(self, values, value_input_option):
        raise RuntimeError("sheet is unavailable")


class ReviewStoreTests(unittest.TestCase):
    def test_local_fallback_saves_each_review_as_a_row(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "reviews.csv")
            store = _ReviewStore(local_file=path, connect=False)

            store.save("Asha", "d5", 5, "Really good")
            store.save("Ravi", "d5", None, "Worth trying")

            with open(path, newline="", encoding="utf-8") as file:
                reader = csv.DictReader(file)
                self.assertEqual(reader.fieldnames, REVIEW_COLUMNS)
                rows = list(reader)
            self.assertEqual(len(rows), 2)
            self.assertTrue(rows[0]["time"])
            self.assertEqual((rows[0]["nickname"], rows[0]["dish_id"], rows[0]["stars"], rows[0]["text"]),
                             ("Asha", "d5", "5", "Really good"))
            self.assertEqual(rows[1]["stars"], "")

    def test_google_sheet_reviews_are_cached_for_30_seconds_and_invalidated_on_write(self):
        with tempfile.TemporaryDirectory() as directory:
            store = _ReviewStore(local_file=os.path.join(directory, "reviews.csv"), connect=False)
            store.ws = FakeWorksheet()
            store.mode = "google_sheet"
            with patch("activity_log.time.monotonic", side_effect=[100, 105, 106, 137]):
                self.assertEqual(store.read_all(), [])
                self.assertEqual(store.ws.read_count, 1)

                store.save("Asha", "d5", 4, "Tasty")
                self.assertEqual(store.read_all()[0]["nickname"], "Asha")
                self.assertEqual(store.ws.read_count, 2)

                store.read_all()
                self.assertEqual(store.ws.read_count, 2)
                store.read_all()
                self.assertEqual(store.ws.read_count, 3)

    def test_google_sheet_write_failure_falls_back_to_local_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "reviews.csv")
            store = _ReviewStore(local_file=path, connect=False)
            store.ws = FailingWorksheet()
            store.mode = "google_sheet"

            store.save("Asha", "d5", 3, "Fine")
            self.assertIn("saved locally", store.error)
            self.assertEqual(store.read_all()[0]["text"], "Fine")


if __name__ == "__main__":
    unittest.main()
