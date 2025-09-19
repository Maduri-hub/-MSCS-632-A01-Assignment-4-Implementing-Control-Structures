import java.util.*;
import java.io.*;

public class EmployeeScheduler {

    static final String[] DAYS = {"Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"};
    static final String[] SHIFTS = {"morning","afternoon","evening"};
    static Random rand = new Random(42); // deterministic randomness like Python version

    // Employee class
    static class Employee {
        String name;
        Map<String, List<String>> prefs = new HashMap<>();
        Map<String, String> assigned = new HashMap<>();
        int daysWorked = 0;

        Employee(String name) {
            this.name = name;
        }
    }

    // Schedule container
    static class Schedule {
        Map<String, Map<String, List<String>>> data = new HashMap<>();

        Schedule() {
            for (String day : DAYS) {
                Map<String, List<String>> shifts = new HashMap<>();
                for (String shift : SHIFTS) {
                    shifts.put(shift, new ArrayList<>());
                }
                data.put(day, shifts);
            }
        }
    }

    // Parse ranked prefs string like "morning>evening>afternoon"
    static List<String> parseRankedPrefs(String input) {
        List<String> prefs = new ArrayList<>();
        String[] parts = input.toLowerCase().split(">");
        for (String p : parts) {
            p = p.trim();
            if (Arrays.asList(SHIFTS).contains(p) && !prefs.contains(p)) {
                prefs.add(p);
            }
        }
        // add missing shifts
        for (String s : SHIFTS) {
            if (!prefs.contains(s)) prefs.add(s);
        }
        return prefs;
    }

    // Assign preferred shifts
    static List<String[]> assignPreferredShifts(Map<String, Employee> employees, Schedule schedule, Map<String, Map<String, Integer>> shiftCapacity) {
        List<String[]> conflicts = new ArrayList<>();
        for (String day : DAYS) {
            List<String> names = new ArrayList<>(employees.keySet());
            Collections.shuffle(names, rand);

            for (String name : names) {
                Employee emp = employees.get(name);
                if (emp.daysWorked >= 5) continue;
                if (emp.assigned.containsKey(day)) continue;

                List<String> prefs = emp.prefs.getOrDefault(day, Arrays.asList(SHIFTS));
                String top = prefs.get(0);

                Integer cap = shiftCapacity.get(day).get(top);
                if (cap == null || schedule.data.get(day).get(top).size() < cap) {
                    schedule.data.get(day).get(top).add(name);
                    emp.assigned.put(day, top);
                    emp.daysWorked++;
                } else {
                    conflicts.add(new String[]{name, day, top});
                }
            }
        }
        return conflicts;
    }

    // Resolve conflicts
    static void resolveConflicts(List<String[]> conflicts, Map<String, Employee> employees, Schedule schedule, Map<String, Map<String, Integer>> shiftCapacity) {
        for (String[] conflict : conflicts) {
            String name = conflict[0], day = conflict[1], desired = conflict[2];
            Employee emp = employees.get(name);
            if (emp.daysWorked >= 5 || emp.assigned.containsKey(day)) continue;

            List<String> prefs = emp.prefs.getOrDefault(day, Arrays.asList(SHIFTS));
            boolean assigned = false;

            // Try alternate prefs same day
            for (String alt : prefs) {
                if (alt.equals(desired)) continue;
                Integer cap = shiftCapacity.get(day).get(alt);
                if (cap == null || schedule.data.get(day).get(alt).size() < cap) {
                    schedule.data.get(day).get(alt).add(name);
                    emp.assigned.put(day, alt);
                    emp.daysWorked++;
                    assigned = true;
                    break;
                }
            }
            if (assigned) continue;

            // Try next days
            int dayIndex = Arrays.asList(DAYS).indexOf(day);
            for (int offset = 1; offset < 7 && !assigned; offset++) {
                String nextDay = DAYS[(dayIndex + offset) % 7];
                if (emp.assigned.containsKey(nextDay) || emp.daysWorked >= 5) continue;
                List<String> prefsNext = emp.prefs.getOrDefault(nextDay, Arrays.asList(SHIFTS));
                for (String alt : prefsNext) {
                    Integer cap = shiftCapacity.get(nextDay).get(alt);
                    if (cap == null || schedule.data.get(nextDay).get(alt).size() < cap) {
                        schedule.data.get(nextDay).get(alt).add(name);
                        emp.assigned.put(nextDay, alt);
                        emp.daysWorked++;
                        assigned = true;
                        break;
                    }
                }
            }
        }
    }

    // Ensure minimum 2 employees per shift
    static void ensureMinimumStaff(Map<String, Employee> employees, Schedule schedule, int minPerShift) {
        for (String day : DAYS) {
            for (String shift : SHIFTS) {
                while (schedule.data.get(day).get(shift).size() < minPerShift) {
                    List<String> eligible = new ArrayList<>();
                    for (Employee emp : employees.values()) {
                        if (!emp.assigned.containsKey(day) && emp.daysWorked < 5) {
                            eligible.add(emp.name);
                        }
                    }
                    if (eligible.isEmpty()) break;
                    String chosen = eligible.get(rand.nextInt(eligible.size()));
                    schedule.data.get(day).get(shift).add(chosen);
                    employees.get(chosen).assigned.put(day, shift);
                    employees.get(chosen).daysWorked++;
                }
            }
        }
    }

    // Print schedule
    static void printSchedule(Schedule schedule) {
        System.out.println("\nFinal Schedule:\n===============================");
        for (String day : DAYS) {
            System.out.println("\n" + day + ":");
            for (String shift : SHIFTS) {
                List<String> assigned = schedule.data.get(day).get(shift);
                System.out.println("  " + shift.substring(0,1).toUpperCase()+shift.substring(1) + ": " +
                        (assigned.isEmpty() ? "(none)" : String.join(", ", assigned)));
            }
        }
    }

    // Print employee summary
    static void printEmployeeSummary(Map<String, Employee> employees) {
        System.out.println("\nEmployee Summary:\n-------------------");
        for (Employee emp : employees.values()) {
            List<String> assigns = new ArrayList<>();
            for (String d : DAYS) {
                if (emp.assigned.containsKey(d)) {
                    assigns.add(d + ":" + emp.assigned.get(d));
                }
            }
            System.out.println(emp.name + " — Days worked: " + emp.daysWorked +
                    " — Assignments: " + (assigns.isEmpty() ? "None" : String.join(", ", assigns)));
        }
    }

    public static void main(String[] args) throws Exception {
        Scanner sc = new Scanner(System.in);
        Map<String, Employee> employees = new HashMap<>();

        System.out.println("Employee Shift Scheduler\n");
        System.out.print("Use sample dataset? (y/N): ");
        String sample = sc.nextLine().trim().toLowerCase();

        if (sample.equals("y")) {
            String[] sampleNames = {"Alice","Bob","Charlie","Diana","Evan","Fiona","George","Hannah","Ibrahim"};
            String[][] samplePrefs = {
                    {"morning>afternoon>evening"},
                    {"afternoon>morning>evening"},
                    {"evening>afternoon>morning"}
            };
            int i = 0;
            for (String name : sampleNames) {
                Employee emp = new Employee(name);
                for (String day : DAYS) {
                    emp.prefs.put(day, parseRankedPrefs(samplePrefs[i % 3][0]));
                }
                employees.put(name, emp);
                i++;
            }
            System.out.println("Loaded sample employees: " + String.join(", ", employees.keySet()));
        } else {
            System.out.print("How many employees will you enter? ");
            int n = Integer.parseInt(sc.nextLine().trim());
            for (int i = 0; i < n; i++) {
                System.out.print("Employee #" + (i+1) + " name: ");
                String name = sc.nextLine().trim();
                Employee emp = new Employee(name);
                System.out.println("Enter preferences for each day. Use 'morning' or ranked e.g. morning>evening>afternoon");
                for (String day : DAYS) {
                    System.out.print("  " + day + " preferences (default 'morning>afternoon>evening'): ");
                    String pref = sc.nextLine().trim();
                    if (pref.isEmpty()) pref = "morning>afternoon>evening";
                    emp.prefs.put(day, parseRankedPrefs(pref));
                }
                employees.put(name, emp);
            }
        }

        // optional shift capacity
        Map<String, Map<String, Integer>> shiftCapacity = new HashMap<>();
        System.out.print("Set a maximum capacity per shift? (y/N): ");
        String capChoice = sc.nextLine().trim().toLowerCase();
        for (String day : DAYS) {
            shiftCapacity.put(day, new HashMap<>());
            for (String shift : SHIFTS) {
                if (capChoice.equals("y")) {
                    System.out.print("  " + day + " " + shift + " max (blank for unlimited): ");
                    String inp = sc.nextLine().trim();
                    if (inp.isEmpty()) {
                        shiftCapacity.get(day).put(shift, null);
                    } else {
                        try {
                            shiftCapacity.get(day).put(shift, Integer.parseInt(inp));
                        } catch (NumberFormatException e) {
                            shiftCapacity.get(day).put(shift, null);
                        }
                    }
                } else {
                    shiftCapacity.get(day).put(shift, null);
                }
            }
        }

        int minPerShift = 2;
        System.out.print("Minimum employees required per shift per day (default 2): ");
        String inpMin = sc.nextLine().trim();
        if (!inpMin.isEmpty()) {
            try { minPerShift = Integer.parseInt(inpMin); } catch (NumberFormatException e) { minPerShift = 2; }
        }

        Schedule schedule = new Schedule();

        // 1
        List<String[]> conflicts = assignPreferredShifts(employees, schedule, shiftCapacity);

        // 2
        resolveConflicts(conflicts, employees, schedule, shiftCapacity);

        // 3
        ensureMinimumStaff(employees, schedule, minPerShift);

        // 4
        printSchedule(schedule);
        printEmployeeSummary(employees);

        // Save to file
        System.out.print("Save schedule to 'schedule.txt'? (y/N): ");
        String save = sc.nextLine().trim().toLowerCase();
        if (save.equals("y")) {
            try (PrintWriter writer = new PrintWriter(new File("schedule.txt"))) {
                writer.println("Final Schedule (week):");
                for (String day : DAYS) {
                    writer.println("\n" + day + ":");
                    for (String shift : SHIFTS) {
                        List<String> assigned = schedule.data.get(day).get(shift);
                        writer.println("  " + shift + ": " + (assigned.isEmpty() ? "(none)" : String.join(", ", assigned)));
                    }
                }
                writer.println("\nEmployee Summary:");
                for (Employee emp : employees.values()) {
                    List<String> assigns = new ArrayList<>();
                    for (String d : DAYS) {
                        if (emp.assigned.containsKey(d)) assigns.add(d + ":" + emp.assigned.get(d));
                    }
                    writer.println(emp.name + " — Days worked: " + emp.daysWorked + " — Assignments: " +
                            (assigns.isEmpty() ? "None" : String.join(", ", assigns)));
                }
            }
            System.out.println("Saved as schedule.txt");
        }
    }
}
