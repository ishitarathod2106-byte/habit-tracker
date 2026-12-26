import datetime as dt
import json
import os

DATA_FILE = "habits.json"


def load_data():
    if not os.path.exists(DATA_FILE):
        return {"habits": []}
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, dict) and isinstance(data.get("habits"), list):
                return data
    except (json.JSONDecodeError, OSError):
        print("Warning: Could not read habits.json; starting with an empty list.")
    return {"habits": []}


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def get_next_id(habits):
    if not habits:
        return 1
    return max(h["id"] for h in habits) + 1


def find_habit(habits, habit_id):
    for h in habits:
        if h["id"] == habit_id:
            return h
    return None


def parse_date(text):
    if not text.strip():
        return dt.date.today()
    try:
        parsed = dt.datetime.strptime(text.strip(), "%Y-%m-%d").date()
        if parsed > dt.date.today():
            raise ValueError("Cannot log a future date.")
        return parsed
    except ValueError as err:
        if "future" in str(err):
            raise
        raise ValueError("Invalid date. Use YYYY-MM-DD (e.g., 2026-12-26).")


def calculate_streaks(completions):
    if not completions:
        return 0, 0

    dates = sorted({dt.date.fromisoformat(d) for d in completions})
    date_set = set(dates)

    # Current streak (ending today or yesterday)
    today = dt.date.today()
    if today in date_set:
        cursor = today
    elif (today - dt.timedelta(days=1)) in date_set:
        cursor = today - dt.timedelta(days=1)
    else:
        cursor = None

    current_streak = 0
    while cursor and cursor in date_set:
        current_streak += 1
        cursor -= dt.timedelta(days=1)

    # Longest streak overall
    longest_streak = 0
    run = 0
    prev = None
    for d in dates:
        if prev and d == prev + dt.timedelta(days=1):
            run += 1
        else:
            run = 1
        longest_streak = max(longest_streak, run)
        prev = d

    return current_streak, longest_streak


def weekly_stats(habit):
    today = dt.date.today()
    last_7_days = [(today - dt.timedelta(days=i)).isoformat() for i in range(6, -1, -1)]
    done_set = set(habit["completions"])
    completed_count = sum(1 for d in last_7_days if d in done_set)
    percentage = (completed_count / 7) * 100
    marks = " ".join("✓" if d in done_set else "·" for d in last_7_days)
    return completed_count, percentage, marks


def list_habits(habits):
    if not habits:
        print("\nNo habits yet. Use option 1 to add one.")
        return
    today_iso = dt.date.today().isoformat()
    print("\n--- Your Habits ---")
    for h in habits:
        done_today = "DONE" if today_iso in h["completions"] else "PENDING"
        print(f"[{h['id']}] {h['name']} ({h['category']}) — Today: {done_today}")


def add_habit(data):
    name = input("Habit name (e.g., Read 20 pages): ").strip()
    if not name:
        print("Habit name cannot be empty.")
        return
    category = input("Category (Health / Study / Productivity / Other) [Other]: ").strip() or "Other"
    habit = {
        "id": get_next_id(data["habits"]),
        "name": name,
        "category": category,
        "created_at": dt.date.today().isoformat(),
        "completions": [],
    }
    data["habits"].append(habit)
    save_data(data)
    print(f"Added habit [{habit['id']}]: {name}")


def update_habit(data):
    list_habits(data["habits"])
    if not data["habits"]:
        return
    raw_id = input("Enter habit ID to update: ").strip()
    if not raw_id.isdigit():
        print("Invalid ID.")
        return
    habit = find_habit(data["habits"], int(raw_id))
    if not habit:
        print("Habit not found.")
        return

    new_name = input(f"New name [{habit['name']}]: ").strip()
    new_cat = input(f"New category [{habit['category']}]: ").strip()
    if new_name:
        habit["name"] = new_name
    if new_cat:
        habit["category"] = new_cat
    save_data(data)
    print(f"Updated habit [{habit['id']}]: {habit['name']} ({habit['category']})")


def mark_complete(data):
    list_habits(data["habits"])
    if not data["habits"]:
        return
    raw_id = input("Enter habit ID to mark complete: ").strip()
    if not raw_id.isdigit():
        print("Invalid ID.")
        return
    habit = find_habit(data["habits"], int(raw_id))
    if not habit:
        print("Habit not found.")
        return

    date_input = input("Date (YYYY-MM-DD) [Enter for today]: ").strip()
    try:
        target_date = parse_date(date_input).isoformat()
    except ValueError as err:
        print(f"Error: {err}")
        return

    if target_date in habit["completions"]:
        print(f"Already marked complete for {target_date}.")
        return

    habit["completions"].append(target_date)
    habit["completions"].sort()
    save_data(data)
    current, longest = calculate_streaks(habit["completions"])
    print(f"Marked '{habit['name']}' complete for {target_date}. Streak: {current} day(s) (Best: {longest})")


def delete_habit(data):
    list_habits(data["habits"])
    if not data["habits"]:
        return
    raw_id = input("Enter habit ID to delete: ").strip()
    if not raw_id.isdigit():
        print("Invalid ID.")
        return
    habit_id = int(raw_id)
    habit = find_habit(data["habits"], habit_id)
    if not habit:
        print("Habit not found.")
        return

    confirm = input(f"Delete '{habit['name']}' and all its history? (y/n): ").strip().lower()
    if confirm == "y":
        data["habits"] = [h for h in data["habits"] if h["id"] != habit_id]
        save_data(data)
        print("Habit deleted.")


def show_weekly_report(habits):
    if not habits:
        print("\nNo habits to report yet.")
        return

    today = dt.date.today()
    day_labels = " ".join((today - dt.timedelta(days=i)).strftime("%a")[0] for i in range(6, -1, -1))
    print(f"\n=== Weekly Habit Report (Last 7 Days) ===")
    print(f"Days: {day_labels}\n")

    total_possible = len(habits) * 7
    total_done = 0

    for h in habits:
        done_count, pct, marks = weekly_stats(h)
        total_done += done_count
        current, longest = calculate_streaks(h["completions"])
        print(f"[{h['id']}] {h['name']} ({h['category']})")
        print(f"    7-Day Grid : {marks}  ({done_count}/7 — {pct:.1f}%)")
        print(f"    Streaks    : Current {current}d | Best {longest}d\n")

    overall_pct = (total_done / total_possible) * 100
    print(f"Overall Weekly Completion: {total_done}/{total_possible} ({overall_pct:.1f}%)")


def main():
    data = load_data()
    print("=== Daily Habit Tracker ===")

    while True:
        print("\nMenu:")
        print("  1. Add habit")
        print("  2. View habits (today's status)")
        print("  3. Mark habit complete")
        print("  4. Update habit")
        print("  5. Delete habit")
        print("  6. Weekly statistics & streaks")
        print("  7. Exit")
        choice = input("Choose option (1-7): ").strip()

        if choice == "1":
            add_habit(data)
        elif choice == "2":
            list_habits(data["habits"])
        elif choice == "3":
            mark_complete(data)
        elif choice == "4":
            update_habit(data)
        elif choice == "5":
            delete_habit(data)
        elif choice == "6":
            show_weekly_report(data["habits"])
        elif choice == "7":
            print("Goodbye! Keep up the streak.")
            break
        else:
            print("Please enter a number from 1 to 7.")


if __name__ == "__main__":
    main()