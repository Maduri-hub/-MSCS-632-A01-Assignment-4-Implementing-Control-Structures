"""
employee_scheduler.py

Interactive scheduler for 7-day employee shifts (morning/afternoon/evening).

Usage:
- Run in PyCharm or any Python 3.12 environment.
- Follow prompts to enter employees and preferences.
- May use the sample dataset for quick testing.
"""

import random
from collections import defaultdict, Counter

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
SHIFTS = ["morning", "afternoon", "evening"]


def parse_ranked_prefs(input_str):
    """
    Parse a preference string like:
      - "morning" -> ["morning"]
      - "morning>evening>afternoon" -> ["morning","evening","afternoon"]
    Validation included: unknown shifts are ignored.
    """
    parts = [p.strip().lower() for p in input_str.split(">")]
    prefs = [p for p in parts if p in SHIFTS]
    # If user omitted some shifts, append remaining shifts as lower priority
    for s in SHIFTS:
        if s not in prefs:
            prefs.append(s)
    return prefs


def get_sample_employees():
    """Return a sample employees dict for quick testing."""
    sample = {
        "Alice": {},
        "Bob": {},
        "Charlie": {},
        "Diana": {},
        "Evan": {},
        "Fiona": {},
        "George": {},
        "Hannah": {},
        "Ibrahim": {},
    }
    # Random-ish preferences, but deterministic-like sample
    sample_prefs = [
        ["morning", "afternoon", "evening"],
        ["afternoon", "morning", "evening"],
        ["evening", "afternoon", "morning"],
    ]
    i = 0
    for name in sample:
        # Provide same ranked preferences for all days for sample simplicity
        daily = {day: sample_prefs[i % len(sample_prefs)] for day in DAYS}
        sample[name] = {"prefs": daily, "assigned": {}, "days_worked": 0}
        i += 1
    return sample


def collect_input():
    print("Employee Shift Scheduler\n")
    use_sample = input("Use a sample dataset? (y/N): ").strip().lower() == "y"
    employees = {}
    if use_sample:
        employees = get_sample_employees()
        print(f"Loaded sample employees: {', '.join(employees.keys())}\n")
        return employees

    n = input("How many employees will you enter? (press Enter for 0): ").strip()
    try:
        n = int(n) if n else 0
    except ValueError:
        n = 0

    for i in range(max(0, n)):
        name = input(f"Employee #{i+1} name: ").strip()
        if not name:
            print("Empty name — skipping.")
            continue
        daily_prefs = {}
        print("Enter preferences for each day. Use single shift (morning) or ranked e.g. morning>evening>afternoon")
        for day in DAYS:
            p = input(f"  {day} preference (default 'morning>afternoon>evening'): ").strip()
            if not p:
                p = "morning>afternoon>evening"
            prefs = parse_ranked_prefs(p)
            daily_prefs[day] = prefs
        employees[name] = {"prefs": daily_prefs, "assigned": {}, "days_worked": 0}
    return employees


def initialize_schedule():
    # schedule[day][shift] = list of employee names assigned
    schedule = {day: {shift: [] for shift in SHIFTS} for day in DAYS}
    return schedule


def assign_preferred_shifts(employees, schedule, shift_capacity):
    """
    First pass: try to assign each employee to their highest-ranked preference for each day,
    respecting per-day one-shift rule and weekly 5-day maximum and shift_capacity if set.
    We'll track employees who couldn't get preferred shift (conflicts).
    """
    conflicts = []  # list of tuples (employee, day, desired_shift)
    # We'll iterate day by day, shift by shift to fill based on preferences.
    for day in DAYS:
        # Shuffle order to avoid bias in assignment when more than capacity
        names = list(employees.keys())
        random.shuffle(names)
        # For each employee try to assign highest-ranked available shift for this day
        for name in names:
            emp = employees[name]
            # Skip if already assigned this day (shouldn't happen yet)
            if day in emp["assigned"]:
                continue
            if emp["days_worked"] >= 5:
                continue  # cannot work more than 5 days
            prefs = emp["prefs"].get(day, SHIFTS[:])  # fallback to default order
            # Try top preference (first in list)
            top = prefs[0]
            # Check capacity and whether employee can be assigned (not assigned another shift this day)
            cap = shift_capacity.get(day, {}).get(top) if shift_capacity else None
            current_assigned = schedule[day][top]
            if (cap is None) or (len(current_assigned) < cap):
                # Assign top preference
                schedule[day][top].append(name)
                emp["assigned"][day] = top
                emp["days_worked"] += 1
            else:
                # top preference is full => conflict; keep record for second-phase resolution
                conflicts.append((name, day, top))
    return conflicts


def resolve_conflicts(conflicts, employees, schedule, shift_capacity):
    """
    For employees who couldn't get their top preference, try to assign them:
      - to their next-ranked preference on the same day (if available),
      - otherwise to another day (next day in week) to any available shift based on their rankings,
      - respecting per-day one shift and ≤5 days/week and capacity constraints.
    """
    unresolved = []
    for name, day, desired in conflicts:
        emp = employees[name]
        # Employee might have been assigned already by another step or reached 5 days
        if day in emp["assigned"] or emp["days_worked"] >= 5:
            continue
        prefs = emp["prefs"].get(day, SHIFTS[:])
        assigned = False
        # Try other preferences same day (in ranked order excluding the already-full desired)
        for alt in prefs:
            if alt == desired:
                continue
            cap = shift_capacity.get(day, {}).get(alt) if shift_capacity else None
            if (cap is None) or (len(schedule[day][alt]) < cap):
                schedule[day][alt].append(name)
                emp["assigned"][day] = alt
                emp["days_worked"] += 1
                assigned = True
                break
        if assigned:
            continue
        # If not assigned same day, try next days (wrap around) respecting ranked preferences for those days
        day_index = DAYS.index(day)
        for offset in range(1, 7):  # try next 6 days
            next_day = DAYS[(day_index + offset) % 7]
            if emp["days_worked"] >= 5:
                break
            if next_day in emp["assigned"]:
                continue
            prefs_next = emp["prefs"].get(next_day, SHIFTS[:])
            for alt in prefs_next:
                cap = shift_capacity.get(next_day, {}).get(alt) if shift_capacity else None
                if (cap is None) or (len(schedule[next_day][alt]) < cap):
                    schedule[next_day][alt].append(name)
                    emp["assigned"][next_day] = alt
                    emp["days_worked"] += 1
                    assigned = True
                    break
            if assigned:
                break
        if not assigned:
            # couldn't assign now; leave unresolved for potential random fill later
            unresolved.append((name, day, desired))
    return unresolved


def ensure_minimum_staff(employees, schedule, min_per_shift=2):
    """
    For each day/shift ensure at least min_per_shift employees. If fewer:
    randomly pick from eligible employees who:
      - are not assigned that day,
      - have not reached 5 days/week,
      - will not create >1 shift per day.
    """
    # Will attempt up to some number of random trials to find eligible fill-ins.
    for day in DAYS:
        for shift in SHIFTS:
            while len(schedule[day][shift]) < min_per_shift:
                # pick eligible employees
                eligible = [
                    name for name, emp in employees.items()
                    if (day not in emp["assigned"]) and emp["days_worked"] < 5
                ]
                if not eligible:
                    # no one eligible; cannot fill further
                    break
                candidate = random.choice(eligible)
                schedule[day][shift].append(candidate)
                employees[candidate]["assigned"][day] = shift
                employees[candidate]["days_worked"] += 1


def print_schedule(schedule):
    print("\nFinal Schedule (week):\n" + "="*40)
    for day in DAYS:
        print(f"\n{day}:")
        for shift in SHIFTS:
            assigned = schedule[day][shift]
            if assigned:
                print(f"  {shift.title():9}: {', '.join(assigned)}")
            else:
                print(f"  {shift.title():9}: (none)")
    print("\n")


def print_employee_summary(employees):
    print("\nEmployee Summary:\n" + "-"*40)
    for name, emp in employees.items():
        assigns = [f"{d}:{s}" for d, s in sorted(emp["assigned"].items(), key=lambda x: DAYS.index(x[0]))]
        print(f"{name} — Days worked: {emp['days_worked']} — Assignments: {', '.join(assigns) if assigns else 'None'}")
    print("\n")


def optional_set_shift_capacity():
    """
    Optionally let user set a per-day-per-shift capacity (integer).
    Return a dict: shift_capacity[day][shift] = cap  or None if not set.
    """
    use_capacity = input("Set a maximum capacity per shift? (y/N): ").strip().lower() == "y"
    if not use_capacity:
        return {}
    print("Enter capacities for each day and shift. Leave blank to set unlimited for that cell.")
    caps = {}
    for day in DAYS:
        caps[day] = {}
        for shift in SHIFTS:
            v = input(f"  {day} {shift} max (blank for unlimited, or integer >=2): ").strip()
            if not v:
                caps[day][shift] = None
            else:
                try:
                    caps[day][shift] = int(v)
                    if caps[day][shift] < 0:
                        caps[day][shift] = None
                except ValueError:
                    caps[day][shift] = None
    return caps


def main():
    employees = collect_input()
    if not employees:
        print("No employees provided. Exiting.")
        return

    shift_capacity = optional_set_shift_capacity()
    try:
        min_per_shift = int(input("Minimum employees required per shift per day (default 2): ").strip() or "2")
    except ValueError:
        min_per_shift = 2

    # initialize assigned fields and days_worked if missing (for sample or partial input)
    for name, emp in employees.items():
        emp.setdefault("prefs", {day: SHIFTS[:] for day in DAYS})
        emp.setdefault("assigned", {})
        emp.setdefault("days_worked", 0)

    schedule = initialize_schedule()

    # 1) First pass: assign top preferences where possible
    conflicts = assign_preferred_shifts(employees, schedule, shift_capacity)

    # 2) Resolve conflicts by trying alternative preferences same day or next days
    unresolved = resolve_conflicts(conflicts, employees, schedule, shift_capacity)

    # 3) Ensure at least min_per_shift employees per shift per day by random assignment
    ensure_minimum_staff(employees, schedule, min_per_shift=min_per_shift)

    # 4) Print final schedule and employee summary
    print_schedule(schedule)
    print_employee_summary(employees)

    # Optionally save to a file
    save = input("Save schedule to 'schedule.txt'? (y/N): ").strip().lower() == "y"
    if save:
        with open("schedule.txt", "w", encoding="utf-8") as f:
            f.write("Final Schedule (week):\n" + "="*40 + "\n")
            for day in DAYS:
                f.write(f"\n{day}:\n")
                for shift in SHIFTS:
                    assigned = schedule[day][shift]
                    f.write(f"  {shift.title():9}: {', '.join(assigned) if assigned else '(none)'}\n")
            f.write("\n\nEmployee Summary:\n" + "-"*40 + "\n")
            for name, emp in employees.items():
                assigns = [f"{d}:{s}" for d, s in sorted(emp["assigned"].items(), key=lambda x: DAYS.index(x[0]))]
                f.write(f"{name} — Days worked: {emp['days_worked']} — Assignments: {', '.join(assigns) if assigns else 'None'}\n")
        print("Saved as schedule.txt")


if __name__ == "__main__":
    random.seed(42)  # deterministic randomness for repeatable runs (remove for more randomness)
    main()
