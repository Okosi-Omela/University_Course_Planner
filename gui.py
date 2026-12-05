"""Working on the Tkinter graphical front end."""

import tkinter as tk
from tkinter import messagebox, ttk

from core import (
    SEMESTER_NAMES,
    Repository,
    Student,
    assign_module,
    build_state,
    complete_module,
    create_module,
    create_student,
    delete_module,
    export_state,
    semester_credits,
    students_using,
    modules_for_semester,
    suggest_plan,
    apply_year_plan,
    describe_plan,
    semester_year,
    clear_plan,
    remove_from_plan
)

class CoursePlannerApp:
    """The main GUI application interface"""
    
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("University Course Planner")
        self.root.geometry("1100x720")
        
        # The core state.
        self.repo = Repository("data.json")
        self.data = self.repo.load()
        self.catalogue, self.graph, self.students = build_state(self.data)
                
        self.student_list: list[Student] = []
        self.planner_codes: list[str] = []
        self.catalogue_codes: list[str] = []
        self.assigned_codes: list[str] = []
        
       # should be True when there are changes that have not been written to data.json yet.
        self.unsaved = False
                
        # Building the UI
        self.build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        
    def build_ui(self) -> None:
        """Creating the tabs and widgets."""
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)
               
        # Tab 1 Catalogue
        self.tab_catalogue = tk.Frame(self.notebook)
        self.notebook.add(self.tab_catalogue, text="Catalogue")
        self.build_catalogue_tab()
        
        # Tab 2 Planner
        self.tab_planner = tk.Frame(self.notebook)
        self.notebook.add(self.tab_planner, text="Planner")
        self.build_planner_tab()
       
        # Tab 3 Students
        self.tab_students = tk.Frame(self.notebook)
        self.notebook.add(self.tab_students, text="Students")
        self.build_students_tab()
    
        #  Tab 4 Save
        self.tab_save = tk.Frame(self.notebook)
        self.notebook.add(self.tab_save, text="Save")
        self.build_save_tab()
        
          
    def build_catalogue_tab(self) -> None:
        """Building widgets for adding or deleting modules."""
        tab = self.tab_catalogue
        tk.Label(tab, text="Add a New Module", font=("Arial",12, "bold")).grid(row=0, column=0, columnspan=2, pady=15)
        
        tk.Label(tab, text="Module Code:").grid(row=1, column=0, sticky="e", padx=10, pady=5)
        self.entry_code = tk.Entry(tab)
        self.entry_code.grid(row=1, column=1, sticky="w", padx=10, pady=5)
        
        tk.Label(tab, text="Module Title:").grid(row=2, column=0, sticky="e", padx=10, pady=5)
        self.entry_title = tk.Entry(tab, width=30)
        self.entry_title.grid(row=2, column=1, sticky="w", padx=10, pady=5)
        
        tk.Label(tab, text="Credits:").grid(row=3, column=0, sticky="e", padx=10, pady=5)
        self.entry_credits = tk.Entry(tab)
        self.entry_credits.grid(row=3, column=1, sticky="w", padx=10, pady=5)
        
        tk.Label(tab, text="Semester:").grid(row=4, column=0, sticky="e", padx=10, pady=5)
        self.entry_semester = tk.Entry(tab)
        self.entry_semester.grid(row=4, column=1, sticky="w", padx=10, pady=5)
        
        tk.Button(tab, text="Add Module", command=self.add_module).grid(row=5, column=0, columnspan=2, pady=15)
        
        # Listbox to display catalogue
        self.listbox_catalogue = tk.Listbox(tab, width=70, height=10, exportselection=False)
        self.listbox_catalogue.grid(row=6, column=0, columnspan=2, padx=20, pady=5)
       
        tk.Button(tab, text="Delete Selected Module", command=self.delete_selected_module).grid(
        row=7, column=0, columnspan=2, pady=5
        )
        self.refresh_catalogue_list()
        
        
    def build_planner_tab(self) -> None:
        """Building the widgets for chosing a student and assigning modules to them"""
        tab = self.tab_planner 
        tk.Label(tab, text="Assign Modules to a Student", font=("Arial", 12, "bold")).grid(row=0, column=0, columnspan=3, pady=10)
        
        tk.Label(tab, text="Student:").grid(row=1, column=0, sticky="e", padx=10, pady=5)
        self.combo_student = ttk.Combobox(tab, state="readonly", width=35)
        self.combo_student.grid(row=1, column=1, sticky="w", pady=5)
        self.combo_student.bind("<<ComboboxSelected>>", lambda event: self.refresh_assigned_list())
        
        
        tk.Label(tab, text="New student name:").grid(row=2, column=0, sticky="e", padx=10, pady=5)
        self.entry_student = tk.Entry(tab, width=30)
        self.entry_student.grid(row=2, column=1, sticky="w", padx=10, pady=5)
        tk.Button(tab, text="Add Student", command=self.add_student).grid(row=2, column=2, padx=5)
        
        
        tk.Label(tab, text="Semester").grid(row=3, column=0, sticky="e", padx=10, pady=5)
        self.combo_semester = ttk.Combobox(tab, state="readonly", width=35, values=SEMESTER_NAMES)
        self.combo_semester.current(0)
        self.combo_semester.grid(row=3, column=1, sticky="w", padx=10, pady=5)
        self.combo_semester.bind("<<ComboboxSelected>>", lambda event: self.refresh_planner_list())

        tk.Label(tab, text="Select a module:", font=("Arial", 10, "bold")).grid(
            row=4, column=0, columnspan=3, pady=(10, 0)
       )
        self.listbox_planner = tk.Listbox(tab, width=70, height=7, exportselection=False)
        self.listbox_planner.grid(row=5, column=0, columnspan=3, padx=20, pady=5)
       
        buttons = tk.Frame(tab)
        buttons.grid(row=6, column=0, columnspan=3, pady=5)
        tk.Button(buttons, text="Assign to Student", command=self.add_to_plan).pack(
            side="left", padx=5
        )
        tk.Button(buttons, text="Mark as Completed", command=self.mark_completed).pack(
           side="left", padx=5
        )
        tk.Button(buttons, text="Suggest a Plan for Year", command=self.suggest_student_plan).pack(
            side="left", padx=5
        )   

        self.label_plan_status = tk.Label(tab, text="No student selected", fg="blue")
        self.label_plan_status.grid(row=7, column=0, columnspan=3, pady=5)
        
        tk.Label(tab, text="This student's completed and planned modules:").grid(
            row=8, column=0, columnspan=3
        )
        self.listbox_assigned = tk.Listbox(tab, width=70, height=7, exportselection=False)
        self.listbox_assigned.grid(row=9, column=0, columnspan=3, padx=20, pady=5)
        plan_buttons = tk.Frame(tab)
        plan_buttons.grid(row=10, column=0, columnspan=3, pady=5)
        tk.Button(plan_buttons, text="Remove Selected", command=self.remove_selected_from_plan).pack(side="left", padx=5)
        tk.Button(plan_buttons, text="Clear Year Plan", command=lambda:self.clear_student_plan(False)).pack(side="left", padx=5)
        tk.Button(plan_buttons, text="Clear All Plans", command=lambda:self.clear_student_plan(True)).pack(side="left", padx=5) 
  
      
        self.refresh_students()
        self.refresh_planner_list()      
   
    def build_students_tab(self) -> None:
        """A read-only table of every student and modules assigned to them"""
        tab = self.tab_students
        tk.Label(tab, text="All Students", font=("Arial", 12, "bold")).pack(pady=10)
        self.label_student_count = tk.Label(tab, text="", fg="grey")
        self.label_student_count.pack()

        frame = tk.Frame(tab)
        frame.pack(fill="both", expand=True, padx=10, pady=10)

        columns = {
            "id": ("ID", 45),
            "name": ("Name", 120),
            "completed": ("Completed modules", 200),
            "planned": ("Planned modules", 720),
        }
        self.tree_students = ttk.Treeview(frame, columns=list(columns), show="headings")
        for key, (heading, width) in columns.items():
            self.tree_students.heading(key, text=heading)
            self.tree_students.column(key, width=width, anchor="w", stretch=(key == "planned"))

        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=self.tree_students.yview)
        self.tree_students.configure(yscrollcommand=scrollbar.set)
        self.tree_students.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.refresh_overview()     
    
    def build_save_tab(self) -> None:
        """Building widgets for saving data."""
       
        save_btn = tk.Button(
            self.tab_save,
            text="SAVE ALL DATA",
            command=self.save_data,
            font=("Arial",14, "bold"),
            bg="lightgreen",
            activebackground="green"
        )
        save_btn.pack(fill="both", expand=False, padx=10, pady=10)
    
    def module_label(self, code: str) -> str:
        """Readable text for a module code."""
        mod = self.catalogue.get(code)
        if mod is None:
            return code
        return f"{code} - {mod.module_title} ({mod.module_credit} credits)"

    def selected_student(self) -> Student | None:
        """The student chosen in the Combobox, or None."""
        index = self.combo_student.current()  # -1 when nothing is selected
        return self.student_list[index] if index >= 0 else None

    def selected_module_code(self) -> str | None:
        """The module code chosen in the planner Listbox, or None."""
        selection = self.listbox_planner.curselection()
        return self.planner_codes[selection[0]] if selection else None
 
   
    def refresh_catalogue_list(self) -> None:
        """Updating the Listbox to show all the current modules."""
        self.listbox_catalogue.delete(0, tk.END)
        self.catalogue_codes = list(self.catalogue)
        for code in self.catalogue_codes:
            self.listbox_catalogue.insert(tk.END, self.module_label(code)) 
            
    def refresh_planner_list(self) -> None:
        """Update the planner's module Listbox (called whenever the catalogue changes)."""
        self.listbox_planner.delete(0, tk.END)
        self.planner_codes = modules_for_semester(self.catalogue, self.combo_semester.get())
        for code in self.planner_codes:
            self.listbox_planner.insert(tk.END, self.module_label(code))

    def refresh_students(self) -> None:
        """Update the student Combobox."""
        self.student_list = list(self.students.values())
        self.combo_student["values"] = [
            f"{s.student_id} - {s.student_name}" for s in self.student_list
        ]

    def refresh_assigned_list(self) -> None:
        """Show a selected student's completed and planned modules."""
        self.listbox_assigned.delete(0, tk.END)
        self.assigned_codes = []
        student = self.selected_student()
        if student is None:
            return
        for code in student.completed_modules:
            self.listbox_assigned.insert(tk.END, f"Completed: {self.module_label(code)}")
            self.assigned_codes.append((code))
        for semester, codes in student.schedule.items():
            for code in codes:
                self.listbox_assigned.insert(tk.END, f"{semester}: {self.module_label(code)}")
                self.assigned_codes.append(( code))

    def refresh_overview(self) -> None:
        """Rebuild the Students table from the current data."""
        self.tree_students.delete(*self.tree_students.get_children())
        for student in self.students.values():
            completed = ", ".join(student.completed_modules) or "-"
            planned = (
                "; ".join(
                    f"{semester}: {', '.join(codes)}"
                    for semester, codes in student.schedule.items()
                    if codes
                )
                or "-"
            )
            self.tree_students.insert(
                "", tk.END, values=(student.student_id, student.student_name, completed, planned)
            )
        self.label_student_count.config(text=f"{len(self.students)} student(s)")

    
    def add_module(self) -> None:
        """Add a module to the catalogue from the entry boxes."""
        error = create_module(
            self.catalogue,
            self.graph,
            self.entry_code.get(),
            self.entry_title.get(),
            self.entry_credits.get(),
            self.entry_semester.get(),
        )
        if error:
            messagebox.showerror("Cannot add module", error)
            return

        code = self.entry_code.get().strip().upper()
        for entry in (self.entry_code, self.entry_title, self.entry_credits, self.entry_semester):
            entry.delete(0, tk.END)
        self.unsaved = True
        self.refresh_catalogue_list()
        self.refresh_planner_list()  # so the new module appears on the Planner tab
        messagebox.showinfo("Success", f"Added {code} to catalogue.")

    def delete_selected_module(self) -> None:
        """Delete the module selected in the catalogue list (after confirming)."""
        selection = self.listbox_catalogue.curselection()
        if not selection:
            messagebox.showwarning("No module", "Select a module to delete.")
            return
        code = self.catalogue_codes[selection[0]]

        message = (
            f"Delete {self.module_label(code)}?\n\n"
            "Its prerequisite rules will be removed too."
        )
        affected = students_using(self.students, code)
        if affected:
            names = ", ".join(s.student_name for s in affected)
            message += f"\n\nIt will also be removed from the plans of: {names}."
        if not messagebox.askyesno("Confirm delete", message):
            return

        error = delete_module(self.catalogue, self.graph, self.students, code)
        if error:
            messagebox.showerror("Cannot delete module", error)
            return
        self.unsaved = True
        self.refresh_catalogue_list()
        self.refresh_planner_list()
        self.refresh_assigned_list()

    def add_student(self) -> None:
        """Add a new student and select them."""
        student, error = create_student(self.students, self.entry_student.get())
        if error:
            messagebox.showerror("Cannot add student", error)
            return
        self.unsaved = True
        self.entry_student.delete(0, tk.END)
        self.refresh_students()
        self.combo_student.current(len(self.student_list) - 1)
        self.refresh_assigned_list()
        self.label_plan_status.config(text=f"Selected {student.student_name}")

       
    def add_to_plan(self) -> None:
        """Assign the selected module to the selected student."""
        student = self.selected_student()
        if student is None:
            messagebox.showwarning("No student", "Choose or add a student first.")
            return
        code = self.selected_module_code()
        if code is None:
           messagebox.showwarning("No module", "Select a module from the list.")
           return
    
        semester = self.combo_semester.get()
        error = assign_module(student, self.catalogue, self.graph, semester, code)
        if error:
           messagebox.showerror("Validation Error", error)
           return
    
        self.unsaved = True
        total = semester_credits(student, self.catalogue, semester)
        self.label_plan_status.config(
            text=f"Added {code} to {semester} for {student.student_name} ({total} credits)"
        )
        self.refresh_assigned_list()

    def suggest_student_plan(self) -> None:
        """Show a suggested plan for the selected student and apply it if the advisor agrees."""
        student = self.selected_student()
        if student is None:
            messagebox.showwarning("No student", "Choose or add a student first.")
            return
        year = semester_year(self.combo_semester.get())

        plan, left_over = suggest_plan(student, self.catalogue, self.graph)
        lines = describe_plan(plan, self.catalogue)
        if not lines:
            messagebox.showinfo("Nothing to suggest", f"No Year {year}modules can be planned for this student."
                                "check that the earlier years are planned or completed.",)
            return

        message = "\n".join(lines)
        if left_over:
            message += "\n\nDid not fit: "+", ".join(left_over)
            message += f"\n\nReplace this student's Year {year} plan with it? "

        if not messagebox.askyesno("Suggested Year {year} plan", message):
            return
        apply_year_plan(student, plan, year)
        self.unsaved = True
        self.label_plan_status.config(text=f"Year {year} plan applied for {student.student_name}")
        self.refresh_assigned_list()
       
    def remove_selected_from_plan(self) -> None:
        """Remove the selected module from the selected student's plan."""
        student = self.selected_student()
        selection = self.listbox_assigned.curselection()
        if not student or not selection:
            return
        error = remove_from_plan(student, self.assigned_codes[selection[0]])
        if error: 
            messagebox.showwarning("Cannot remove", error)
            return
        self.unsaved = True
        self.refresh_assigned_list()

    def clear_student_plan(self, whole_plan: bool) -> None:
        student = self.selected_student()
        selection = self.listbox_assigned.curselection()
        year = None if whole_plan else semester_year(self.combo_semester.get())
        if student and messagebox.askyesno("Confirm", f"Clear this plan for {student.student_name}?"):
            clear_plan(student, year)
        self.unsaved = True
        self.refresh_assigned_list()
    
    def mark_completed(self) -> None:
        """Mark the selected module as completed for the selected student."""
        student = self.selected_student()
        if student is None:
            messagebox.showwarning("No student", "Choose or add a student first.")
            return
        code = self.selected_module_code()
        if code is None:
            messagebox.showwarning("No module", "Select a module from the list.")
            return

        error = complete_module(student, self.catalogue, code)
        if error:
            messagebox.showerror("Cannot mark completed", error)
            return
        self.unsaved = True
        self.label_plan_status.config(text=f"{code} marked completed for {student.student_name}")
        self.refresh_assigned_list()
      
    def save_data(self) -> None:
        """Saves the module, prerequisites and students to JSON"""
        export_state(self.data, self.catalogue, self.graph, self.students)
        self.repo.save(self.data)
        self.unsaved = False
        messagebox.showinfo("Saved!","Successful! Data is saved")
    
    def on_close(self) -> None:
        """Offer to save before the window closes if there are unsaved changes."""
        if self.unsaved:
            answer = messagebox.askyesnocancel("Unsaved changes", "Save changes before closing?")
            if answer is None:  # Cancel: stay open
                return
            if answer:
                self.save_data()
        self.root.destroy()
        
        
if __name__ == "__main__":
    root =  tk.Tk()
    app = CoursePlannerApp(root)
    root.mainloop()
    
    