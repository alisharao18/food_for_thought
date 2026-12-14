"""Activity logging: one row per user, saved to a Google Sheet (or a local Excel file as a fallback).

How it works
- Every tap is recorded into the user's row (counts, lists of what they did, a time-stamped activity trail).
- Rows are buffered in memory and written in ONE batch every few seconds by a background thread,
  so many students using the app at once stay well inside Google Sheets' API limits.
- If no Google credentials are configured (e.g. running locally), rows go to logs/user_activity.xlsx.
"""
import io
import csv
import os
import re
import threading
import time
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

IST = ZoneInfo("Asia/Kolkata")
SHEET_TAB = "users"
LOCAL_FILE = os.path.join(os.path.dirname(__file__), "logs", "user_activity.xlsx")
REVIEWS_TAB = "reviews"
REVIEW_COLUMNS = ["time", "nickname", "dish_id", "stars", "text", "verified"]
LOCAL_REVIEWS_FILE = os.path.join(os.path.dirname(__file__), "logs", "reviews.csv")
FLUSH_EVERY_SEC = 5
REVIEWS_CACHE_SEC = 30

COLUMNS = [
    "user_id", "nickname", "student_verified", "first_seen_ist", "last_active_ist", "minutes_in_app",
    "total_taps", "screens_visited", "searches_count", "search_queries", "example_chips_tapped",
    "dishes_viewed", "portions_chosen", "items_added", "routes_chosen", "campus_drop_slots", "drop_point",
    "legacy_budget_per_meal", "budget_per_month", "budget_warnings_seen", "weekly_plan_used",
    "hangout_searches", "tables_reserved", "group_created", "group_size", "group_items",
    "split_requests_sent", "orders_placed", "order_total_rs", "money_saved_vs_regular_rs",
    "fb_would_use_1to5", "fb_favourite_feature", "fb_rate_set_limit", "fb_rate_pick_confidence",
    "fb_rate_cheapest_way", "fb_rate_better_together", "fb_would_recommend", "fb_missing_or_comment",
    "feedback_submitted_ist", "activity_trail", "fb_source", "fb_prompts_shown", "legacy_fb_prompts_dismissed",
    "college", "dish_reviews", "fb_liked_features",
]
LIST_FIELDS = {"screens_visited", "search_queries", "example_chips_tapped", "dishes_viewed", "portions_chosen",
               "items_added", "routes_chosen", "campus_drop_slots", "group_items"}
COUNT_FIELDS = {"total_taps", "searches_count", "budget_warnings_seen", "hangout_searches", "tables_reserved",
                "split_requests_sent", "orders_placed",
                "fb_prompts_shown"}


def _now():
    return datetime.now(IST)


def _fit(row):
    """Pad/trim a row to the current columns (rows queued by an older version of the app may differ)."""
    row = ["" if v is None else v for v in list(row)]
    return (row + [""] * len(COLUMNS))[:len(COLUMNS)]


def _col_letter(n):
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


class _Store:
    """Process-wide buffer + background writer shared by all user sessions."""

    def __init__(self):
        self.lock = threading.Lock()
        self.dirty = {}          # user_id -> row values (list)
        self.row_of = {}         # user_id -> sheet row number
        self.mode, self.ws, self.error = "local", None, ""
        self.started = time.time()
        self._connect()
        self._adopt_old_stores()
        if self.mode == "google_sheet":
            self._import_local_file()
        threading.Thread(target=self._loop, daemon=True).start()

    # ---------- carry rows over from an older running version ----------
    def _adopt_old_stores(self):
        """After a code update the old logger object can still be alive in memory holding rows it
        failed to write. Take those rows over so nothing is lost."""
        import gc
        for obj in gc.get_objects():
            try:
                if type(obj).__name__ != "_Store" or type(obj) is type(self) or not hasattr(obj, "dirty"):
                    continue
                with obj.lock:
                    old, obj.dirty = dict(obj.dirty), {}
                with self.lock:
                    for uid, row in old.items():
                        self.dirty.setdefault(uid, _fit(row))
            except Exception:
                pass

    def _import_local_file(self):
        """When the Google Sheet is connected, copy any rows saved locally before that into the sheet."""
        try:
            if not os.path.exists(LOCAL_FILE):
                return
            df = pd.read_excel(LOCAL_FILE, dtype=object).fillna("").reindex(columns=COLUMNS).fillna("")
            with self.lock:
                for _, r in df.iterrows():
                    uid = str(r["user_id"])
                    if uid and uid not in self.row_of:
                        self.dirty.setdefault(uid, _fit([str(v) for v in r.tolist()]))
        except Exception as e:
            self.error = f"Could not copy local rows to the sheet: {e}"

    # ---------- backends ----------
    def _connect(self):
        try:
            creds = dict(st.secrets["gcp_service_account"])
            sheet_url = st.secrets["sheet"]["url"]
        except Exception:
            self.mode = "local"
            return
        try:
            import gspread
            gc = gspread.service_account_from_dict(creds)
            sh = gc.open_by_url(sheet_url)
            try:
                ws = sh.worksheet(SHEET_TAB)
            except gspread.WorksheetNotFound:
                ws = sh.add_worksheet(SHEET_TAB, rows=2000, cols=len(COLUMNS))
            if ws.row_values(1) != COLUMNS:
                ws.update(range_name=f"A1:{_col_letter(len(COLUMNS))}1", values=[COLUMNS])
            ids = ws.col_values(1)[1:]
            self.row_of = {uid: i + 2 for i, uid in enumerate(ids) if uid}
            self.ws, self.mode = ws, "google_sheet"
        except Exception as e:  # fall back but remember why
            self.mode, self.error = "local", f"Google Sheet connection failed: {e}"

    def _flush_sheet(self, batch):
        new = [(uid, row) for uid, row in batch.items() if uid not in self.row_of]
        if new:
            resp = self.ws.append_rows([row for _, row in new], value_input_option="RAW")
            rng = resp.get("updates", {}).get("updatedRange", "")
            m = re.search(r"![A-Z]+(\d+)", rng)
            start = int(m.group(1)) if m else None
            for i, (uid, _) in enumerate(new):
                if start:
                    self.row_of[uid] = start + i
        updates = [{"range": f"A{self.row_of[uid]}:{_col_letter(len(COLUMNS))}{self.row_of[uid]}", "values": [row]}
                   for uid, row in batch.items() if uid in self.row_of and uid not in dict(new)]
        if updates:
            self.ws.batch_update(updates, value_input_option="RAW")

    def _flush_local(self, batch):
        os.makedirs(os.path.dirname(LOCAL_FILE), exist_ok=True)
        df = pd.read_excel(LOCAL_FILE, dtype=object) if os.path.exists(LOCAL_FILE) else pd.DataFrame(columns=COLUMNS)
        if "budget_per_meal" in df.columns and "legacy_budget_per_meal" not in df.columns:
            df = df.rename(columns={"budget_per_meal": "legacy_budget_per_meal"})
        if "fb_prompts_dismissed" in df.columns and "legacy_fb_prompts_dismissed" not in df.columns:
            df = df.rename(columns={"fb_prompts_dismissed": "legacy_fb_prompts_dismissed"})
        df = df.reindex(columns=COLUMNS).astype(object)
        for uid, row in batch.items():
            row = [str(v) for v in _fit(row)]
            if (df["user_id"] == uid).any():
                df.loc[df["user_id"] == uid, COLUMNS] = row
            else:
                df.loc[len(df)] = row
        df.to_excel(LOCAL_FILE, index=False)

    def flush(self):
        with self.lock:
            batch, self.dirty = self.dirty, {}
        if not batch:
            return
        try:
            self._flush_sheet(batch) if self.mode == "google_sheet" else self._flush_local(batch)
            self.error = "" if self.mode == "google_sheet" else self.error
        except Exception as e:
            self.error = f"Write failed, will retry: {e}"
            with self.lock:                       # put rows back (newer edits win)
                for uid, row in batch.items():
                    self.dirty.setdefault(uid, row)

    def _loop(self):
        last_try = time.time()
        while True:
            time.sleep(FLUSH_EVERY_SEC)
            if time.time() - self.started < 600:   # first 10 min after an update: keep collecting stuck rows
                self._adopt_old_stores()
            if self.mode == "local" and time.time() - last_try > 60:  # Sheet added in Secrets later? connect then
                last_try = time.time()
                self._connect()
                if self.mode == "google_sheet":
                    self.error = ""
                    self._import_local_file()
            self.flush()

    def queue(self, uid, row):
        with self.lock:
            self.dirty[uid] = _fit(row)

    def read_all(self) -> pd.DataFrame:
        self.flush()
        if self.mode == "google_sheet":
            df = pd.DataFrame(self.ws.get_all_records(expected_headers=COLUMNS))
        elif os.path.exists(LOCAL_FILE):
            df = pd.read_excel(LOCAL_FILE, dtype=object).fillna("")
        else:
            df = pd.DataFrame(columns=COLUMNS)
        df = df.reindex(columns=COLUMNS)
        with self.lock:   # include rows not written yet, so the download never misses anyone
            pending = {uid: _fit(row) for uid, row in self.dirty.items()}
        if pending:
            df = df[~df["user_id"].astype(str).isin(pending.keys())]
            df = pd.concat([df, pd.DataFrame([[str(v) for v in r] for r in pending.values()], columns=COLUMNS)],
                           ignore_index=True)
        return df


@st.cache_resource
def _store_v3():
    # Versioned name so a code update always creates a fresh logger (the old one's rows are adopted).
    return _Store()


def get_store():
    return _store_v3()


class _ReviewStore:
    """Shared review rows stored in the reviews worksheet or a local CSV fallback."""

    def __init__(self, local_file=LOCAL_REVIEWS_FILE, connect=True):
        self.local_file = local_file
        self.lock = threading.RLock()
        self.mode, self.ws, self.error = "local", None, ""
        self._cached_reviews = None
        self._cached_at = 0.0
        if connect:
            self._connect()

    def _connect(self):
        try:
            creds = dict(st.secrets["gcp_service_account"])
            sheet_url = st.secrets["sheet"]["url"]
        except Exception:
            return
        try:
            import gspread
            gc = gspread.service_account_from_dict(creds)
            sh = gc.open_by_url(sheet_url)
            try:
                ws = sh.worksheet(REVIEWS_TAB)
            except gspread.WorksheetNotFound:
                ws = sh.add_worksheet(REVIEWS_TAB, rows=2000, cols=len(REVIEW_COLUMNS))
            if ws.row_values(1) != REVIEW_COLUMNS:
                ws.update(range_name=f"A1:{_col_letter(len(REVIEW_COLUMNS))}1",
                          values=[REVIEW_COLUMNS])
            self.ws, self.mode = ws, "google_sheet"
        except Exception as e:
            self.mode, self.error = "local", f"Google Sheet review connection failed: {e}"

    @staticmethod
    def _normalise(row):
        stars = row.get("stars", "")
        try:
            stars = int(stars) if stars not in ("", None) else None
        except (TypeError, ValueError):
            stars = None
        if stars is not None and not 1 <= stars <= 5:
            stars = None
        return {
            "time": str(row.get("time", "") or ""),
            "nickname": str(row.get("nickname", "") or ""),
            "dish_id": str(row.get("dish_id", "") or ""),
            "stars": stars,
            "text": str(row.get("text", "") or ""),
            "verified": str(row.get("verified", "") or "").strip().lower() in ("yes", "true", "1"),
        }

    def _read_local(self):
        if not os.path.exists(self.local_file):
            return []
        with open(self.local_file, newline="", encoding="utf-8-sig") as file:
            return [self._normalise(row) for row in csv.DictReader(file)]

    def _append_local(self, review):
        os.makedirs(os.path.dirname(self.local_file), exist_ok=True)
        needs_header = not os.path.exists(self.local_file) or os.path.getsize(self.local_file) == 0
        if not needs_header:  # upgrade an older file that lacks newer columns (e.g. "verified")
            with open(self.local_file, newline="", encoding="utf-8-sig") as file:
                reader = csv.DictReader(file)
                if reader.fieldnames != REVIEW_COLUMNS:
                    old_rows = list(reader)
                    with open(self.local_file, "w", newline="", encoding="utf-8") as out:
                        writer = csv.DictWriter(out, fieldnames=REVIEW_COLUMNS, extrasaction="ignore")
                        writer.writeheader()
                        writer.writerows(old_rows)
        try:
            with open(self.local_file, "a", newline="", encoding="utf-8") as file:
                writer = csv.DictWriter(file, fieldnames=REVIEW_COLUMNS)
                if needs_header:
                    writer.writeheader()
                writer.writerow(review)
        except (OSError, csv.Error) as e:
            raise OSError(f"Could not save the review locally: {e}") from e

    def save(self, nickname, dish_id, stars, text, verified=False):
        nickname = str(nickname).strip()
        dish_id = str(dish_id).strip()
        text = str(text or "").strip()
        if not nickname or not dish_id:
            raise ValueError("A nickname and dish ID are required to save a review.")
        if stars is not None:
            stars = int(stars)
            if not 1 <= stars <= 5:
                raise ValueError("Review stars must be between 1 and 5.")
        if stars is None and not text:
            raise ValueError("A review must include a rating or written text.")
        review = {
            "time": _now().strftime("%Y-%m-%d %H:%M:%S"),
            "nickname": nickname,
            "dish_id": dish_id,
            "stars": stars if stars is not None else "",
            "text": text,
            "verified": "yes" if verified else "no",
        }
        with self.lock:
            if self.mode == "google_sheet":
                try:
                    self.ws.append_row([review[column] for column in REVIEW_COLUMNS],
                                       value_input_option="RAW")
                except Exception as e:
                    self.error = f"Google Sheet review write failed; saved locally: {e}"
                    self._append_local(review)
                else:
                    self.error = ""
            else:
                self._append_local(review)
            self._cached_reviews = None
        return review

    def read_all(self):
        with self.lock:
            now = time.monotonic()
            if (self._cached_reviews is not None
                    and now - self._cached_at < REVIEWS_CACHE_SEC):
                return [dict(review) for review in self._cached_reviews]

            reviews = []
            if self.mode == "google_sheet":
                try:
                    records = self.ws.get_all_records(expected_headers=REVIEW_COLUMNS)
                    reviews.extend(self._normalise(record) for record in records)
                    self.error = ""
                except Exception as e:
                    self.error = f"Google Sheet review read failed; using local reviews: {e}"
            reviews.extend(self._read_local())
            self._cached_reviews = reviews
            self._cached_at = now
            return [dict(review) for review in reviews]


@st.cache_resource
def _review_store_v2():
    # Versioned name: a running app keeps cached objects across code updates, so a new name
    # guarantees the updated review store (with the "verified" column) is created after a redeploy.
    return _ReviewStore()


def get_review_store():
    return _review_store_v2()


def save_review(nickname, dish_id, stars, text, verified=False):
    return get_review_store().save(nickname, dish_id, stars, text, verified=verified)


def reviews_for_dish(dish_id):
    return [review for review in get_review_store().read_all() if review["dish_id"] == dish_id]


# ---------- per-session API ----------
def _rec():
    if "activity" not in st.session_state:
        now = _now()
        r = {c: "" for c in COLUMNS}
        r.update(user_id=uuid.uuid4().hex[:10], first_seen_ist=now.strftime("%Y-%m-%d %H:%M:%S"))
        for c in COUNT_FIELDS:
            r[c] = 0
        for c in LIST_FIELDS:
            r[c] = []
        r["_trail"], r["_start"] = [], now
        st.session_state.activity = r
    return st.session_state.activity


def set_field(field, value, flush=True):
    r = _rec()
    r[field] = value
    if flush:
        _queue()


def add_to_list(field, value):
    r = _rec()
    if value and (not r[field] or r[field][-1] != value):
        r[field].append(str(value))


def log(event: str, detail: str = "", **fields):
    """Record one tap. `fields` can update list/count/plain columns."""
    r = _rec()
    now = _now()
    r["total_taps"] += 1
    r["_trail"].append(f"{now.strftime('%H:%M:%S')} {event}" + (f": {detail}" if detail else ""))
    for k, v in fields.items():
        if k in LIST_FIELDS:
            add_to_list(k, v)
        elif k in COUNT_FIELDS:
            r[k] += int(v)
        else:
            r[k] = v
    _queue()


def _queue():
    r = _rec()
    if not r.get("nickname"):
        return  # only start writing once the user has signed in
    now = _now()
    r["last_active_ist"] = now.strftime("%Y-%m-%d %H:%M:%S")
    r["minutes_in_app"] = round((now - r["_start"]).total_seconds() / 60, 1)
    row = []
    for c in COLUMNS:
        v = r.get(c, "")
        if c == "activity_trail":
            v = " | ".join(r["_trail"])[-45000:]
        elif c in LIST_FIELDS:
            v = "; ".join(v)
        row.append(v if isinstance(v, (int, float)) else str(v))
    get_store().queue(r["user_id"], row)


def excel_bytes(df: pd.DataFrame) -> bytes:
    buf = io.BytesIO()
    df.to_excel(buf, index=False)
    return buf.getvalue()
