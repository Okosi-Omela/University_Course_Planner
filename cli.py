# VsCode auto completed my code while I typed
# Claude AI was used to debug and review the codes
"""This is the command line front end of the application, It asks the user for input
Working mechanism
1. Add module to catalogue
2. Delete module
3. Add prerequisite
4. Add student
5. View all students
6. Assign modules to a student
7. Mark a module as completed for a student
8. Save data
9. Suggest a study plan for a student
10. Remove from a plan
11. Quit
The cli.py collects input from the user, calls the core functions, prints results.
"""

from core import (
    SEMESTER_NAMES,
    Repository,
    assign_module,
    build_state,
    complete_module,
    create_module,
    create_prerequisite,
    create_student,
    delete_module,
    export_state,
    semester_credits,
    students_using,
    modules_for_semester,
    suggest_plan,
    apply_year_plan,
    describe_plan,
    remove_from_plan,
    clear_plan
)   
    
def show_menu() -> None:
    """Display the main menu to the user."""
    print("\n--- University Course Planner ---")
    print("1. Add Module to Catalogue")
    print("2. Delete Module")
    print("3. Add Prerequisite")
    print("4. Add Student")
    print("5. View All Students")
    print("6. Assign Modules to a Student")
    print("7. Mark a Module as Completed")
    print("8. Save Data")
    print("9. Suggest a Study Plan")
    print("10. Remove from a Plan")
    print("11. Quit")

    
def pick_from_list(name: str, items: list[str]) -> int | None:
    """Show a numbered list and return the chosen index or None if cancelled."""
    if not items:
        print(f"No {name} available yet.")
        return None
    for number, text in enumerate(items, start=1):
        print(f"  {number}. {text}")
    choice = input("Type a number and press Enter (or press Enter to cancel): ").strip()
    if choice.isdigit() and 1 <= int(choice) <= len(items):
        return int(choice) - 1
    print("Nothing selected.")
    return None

def pick_student(students):
    """Let the user choose a student should returns a Student or None."""
    student_list = list(students.values())
    labels = [f"{s.student_id} - {s.student_name}" for s in student_list]
    index = pick_from_list("students", labels)
    return None if index is None else student_list[index]


def pick_module(catalogue, codes=None):
    """Let the user choose a module. Returns a module code or None."""
    if codes is None:
        codes = list(catalogue)
    labels = [
        f"{c} - {catalogue[c].module_title} ({catalogue[c].module_credit} credits)"
        for c in codes
    ]
    index = pick_from_list("modules", labels)
    return None if index is None else codes[index]


def pick_semester():
    """Let the user choose a semester from the fixed list. Returns a name or None."""
    index = pick_from_list("semesters", SEMESTER_NAMES)
    return None if index is None else SEMESTER_NAMES[index]

def save_all(repo, data, catalogue, graph, students) -> None:
    """Save data to data.json."""
    export_state(data, catalogue, graph, students)
    repo.save(data)
    print("Success: data saved to data.json.")

def show_student(student, catalogue) -> None:
    """Print what a student has completed and planned."""
    print(f"\n{student.student_name} ({student.student_id})")
    print("  Completed:", ", ".join(student.completed_modules) or "none")
    lines = describe_plan(student.schedule, catalogue)
    for line in lines:
        print(f"  {line}")
    if not lines:
        print("  Planned: none")


def main() -> None:
    """Runs the main CLI loop."""
    repo = Repository("data.json")
    data = repo.load()
    catalogue, graph, students = build_state(data)
    unsaved = False
            
    while True:
        show_menu()
        choice = input("Select an option (1 - 11): ")
        
        if choice == "1":
            code = input("Enter module code (e.g., CSC10087): ")
            title = input("Enter module title: ")
            credits = input("Enter credits (e.g., 30): ")
            semester = input("Enter semester (e.g., Semester 1): ")
            error = create_module(catalogue, graph, code, title, credits, semester)
            if error:
                print(f"Error: {error}")
            else:
                unsaved = True
                print(f"Success: Added {code.strip().upper()}.")
           
        elif choice == "2":
            print("Which module do you want to delete?")
            code = pick_module(catalogue)
            if code is None:
                continue
            affected = students_using(students, code)
            if affected:
                names = ", ".join(s.student_name for s in affected)
                print(f"Warning: it will also be removed from the plans of: {names}.")
            confirm = input(
                f"Delete {code}? Its prerequisite rules are removed too. (y/n): "
            ).strip().lower()
            if confirm == "y":
                error = delete_module(catalogue, graph, students, code)
                if error:
                    print(f"Error: {error}")
                else:
                    unsaved = True
                    print(f"Success: {code} deleted.")
            else:
                print("Cancelled.")
                
        elif choice == "3":
            prereq = input("Enter the Prerequisite module code: ")
            dependent = input("Enter the Dependent module code (unlocked by prerequisite): ")
            error = create_prerequisite(catalogue, graph, prereq, dependent)
            if error:
                print(f"Error: {error}")
            else:
                unsaved = True
                print("Success: prerequisite added.")
       
        elif choice == "4":
            student, error = create_student(students, input("Enter student name: "))
            if error:
                print(f"Error: {error}")
            else:
                unsaved = True
                print(f"Success: Added {student.student_name} as {student.student_id}.")
       
        elif choice == "5":
            if not students:
                print("No students yet.")
            for student in students.values():
                show_student(student, catalogue)

        elif choice == "6":
            student = pick_student(students)
            if student is None:
               continue
            print("Which semester?")
            semester = pick_semester()
            if semester is None:
               continue
            while True:
                print(f"\nPick a module for {student.student_name} in {semester}:")
                code = pick_module(catalogue, modules_for_semester(catalogue, semester))
                if code is None:
                    break
                error = assign_module(student, catalogue, graph, semester, code)
                if error:
                    print(error)
                else:
                    unsaved = True
                    total = semester_credits(student, catalogue, semester)
                    print(f"Success: Added {code} to {semester}. Current credits: {total}")
                show_student(student, catalogue)
        
        elif choice == "7":
            student = pick_student(students)
            if student is None:
                continue
            print("Which module has the student completed?")
            code = pick_module(catalogue)
            if code is None:
                continue
            error = complete_module(student, catalogue, code)
            if error:
              print(f"Error: {error}")
            else:
               unsaved = True
               print(f"Success: {code} marked as completed.")
         
        elif choice == "8":
            save_all(repo, data, catalogue, graph, students)
            unsaved = False

        elif choice == "9":
            student = pick_student(students)
            if student is None:
                continue
            print("Which year?")
            index = pick_from_list("years", ["Year 1", "Year 2", "Year 3"])
            if index is None:
                continue
            year = index + 1
            plan, left_over = suggest_plan(student, catalogue, graph, year)
            lines = describe_plan(plan, catalogue)
            if not lines:
                print(f"No Year {year} modules can be planned yet. Plan or complete the earlier years first.")
                continue
            print(f"\nSuggested Year {year} plan for {student.student_name}:")
            for line in lines:
                print(f"  {line}")
            if left_over:
                print("  Did not fit:", ", ".join(left_over))
            confirm = input(f"Replace this student's Year {year} plan with it? (y/n): ").strip().lower()
            if confirm == "y":
                apply_year_plan(student, plan, year)
                unsaved = True
                print("Success: plan updated. Use option 8 to save to file.")
            else:
                print("Cancelled. The student's plan has not changed.")

        elif choice == "10":
            student = pick_student(students)
            if student is None:
                continue
            planned = [code for codes in student.schedule.values() for code in codes]
            print("What do you want to remove")
            index = pick_from_list("planned modules", planned + ["Clear the plan"])
            if index is None:
                continue
            if index == len(planned):
                clear_plan(student)
            else:
                remove_from_plan(student, planned[index])
            unsaved = True
            show_student(student, catalogue)
            
        elif choice == "11":
            if unsaved and input("You have unsaved changes. Save first? (y/n): ").strip().lower() == "y":
                save_all(repo, data, catalogue, graph, students)
            print("Goodbye!")
            break
       
        else:
            print("Invalid choice. Please select 1-10.")
            
if __name__ == "__main__":
    main()
    
