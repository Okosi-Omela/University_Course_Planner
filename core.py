"""The Core logic of University Course Planner python application."""

from __future__ import annotations
import json
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class Module:
   """ 
   attributes:  
   module_code: A unique code to represent each module for example "CSC44102".
   module_title: The title of the module for example "Foundations of Programming".
   module_credit: The number of credits for the module.
   semester: The semester in which the module is offered.
   """
    
   module_code: str
   module_title: str
   module_credit: int
   semester: str

   def to_dict(self) -> dict[str, Any]:
        """Returns a JSON-ready dict representation of this module"""
        
        return {
            "module_code": self.module_code,
            "module_title": self.module_title,
            "module_credit": self.module_credit,
            "semester": self.semester
        } 
   
   @classmethod
   def from_dict(cls, data: dict[str, Any]) -> "Module":
        """This will build a Module from a dictionary."""
        
        return cls(
            module_code=data["module_code"],
            module_title=data["module_title"],
            module_credit=data["module_credit"],
            semester=data["semester"]
        )
        

@dataclass
class Student:
   """
   attributes:
   student_id: This is a unique ID for each student.
   student_name: This is the full name of a student.
   completed_modules: Shows modules the student passed.
   """
   student_id: str
   student_name: str
   completed_modules: list[str] = field(default_factory=list)
   schedule: dict[str, list[str]] = field(default_factory=dict)   

   def to_dict(self) -> dict[str, Any]:
        """Return a JSON-ready dict representation of this student"""
        
        return {
            "student_id": self.student_id,
            "student_name": self.student_name,
            "completed_modules": self.completed_modules,
            "schedule": self.schedule
        } 

   @classmethod
   def from_dict(cls, data: dict[str, Any]) -> "Student":
              
        return cls(
            student_id=data["student_id"],
            student_name=data["student_name"],
            completed_modules=data.get("completed_modules", []),
            schedule=data.get("schedule", {})
        )
        
class Repository:
    """This block loads and saves the whole planner state on a JSON file."""
    
    def __init__(self, path: str = "data.json") -> None:
        self.path = Path(path)
        
    def load(self) -> dict[str, Any]:
        if not self.path.exists():
            return {"modules": [], "students": []}
        text = self.path.read_text(encoding="utf-8")
        if not text.strip():
            return {"modules": [], "students": []}
        return json.loads(text)
    
    def save(self, data: dict[str, Any]) -> None:
        """Saves the state of the application to a JSON file"""
        
        text = json.dumps(data, indent=2)
        self.path.write_text(text, encoding="utf-8")
        
        
class PrerequisiteGraph:
    """stores prerequisites rulesfor a module"""
    
    def __init__(self) -> None:
        """This will create an empty graph."""
        self.dependents: dict[str, list[str]] = {}
        
    def add_module(self,code: str) -> None:
        """This will ensure the module exists as a node, even with no edges yet."""
        self.dependents.setdefault(code, [])  
       
    def add_prerequisite(self, prerequisite: str, dependent: str) -> None:
        """This will record that prerequisite must be taken before dependent."""
        self.add_module(prerequisite)
        self.add_module(dependent)
        if dependent not in self.dependents[prerequisite]:
            self.dependents[prerequisite].append(dependent)
        
    def dependents_of(self, code: str) -> list[str]:
        """This will return the modules that list 'code' as a prerequisite."""
        return self.dependents.get(code, [])
       
    def prerequisites_of(self, code: str) -> list[str]:
        """Return the modules that must be completed before 'code'."""
        return [pre for pre, deps in self.dependents.items() if code in deps]
    
    def edges(self) -> list[list[str]]:
        """Return every rule as a [prerequisite, dependent] pair (for saving)."""
        return [[pre, dep] for pre, deps in self.dependents.items() for dep in deps]
   
    def remove_module(self, code: str) -> None:
        """Remove a module node and every rule that mentions it."""
        self.dependents.pop(code, None)
        for deps in self.dependents.values():
            if code in deps:
                deps.remove(code)
    

def kahn_topological_sort(graph: PrerequisiteGraph) -> list[str] | None:
    """" Using Kahn's algorithm, this will repeatedly take a module whose 
    prerequisite have all been taken, then release it's dependents. Altenaticely,if all modules is done then
    the ordering is valid.
    """
    
    in_degree: dict[str, int] = {code: 0 for code in graph.dependents}            
    for dependents in graph.dependents.values():
        for dependent in dependents:
            in_degree[dependent] += 1
            
   # modules with no prerequisites will be taken.
    ready = deque(code for code in in_degree if in_degree[code] == 0) 
            
    order: list[str] = []                  
    while ready:
        current = ready.popleft()
        order.append(current)
        for dependent in graph.dependents_of(current):
            in_degree[dependent] -= 1
            if in_degree[dependent] == 0:
                ready.append(dependent)
                
    if len(order) != len(in_degree):
        return None
    
    return order

class Plan:
    """This class acts as the rule engine.
    It prevents overloading credits and ensuring prerequisites are repected.
    """
   
    def __init__(
    self, 
    catalogue: dict[str, Module],
    graph: PrerequisiteGraph,
    completed_modules: list[str] | None = None,
    credit_cap: int = 120
    ) -> None:
        
     """ This will set up the plan with the module catalogue, prerequisite rules,
     the student's past completed modules, and the maximun credits allowed.
     """
    
     self.catalogue = catalogue
     self.graph = graph
     self.credit_cap = credit_cap
    
    
    # A dictionary mapping a semester name to a list of module codes scheduled in it.
     self.schedule: dict[str, list[str]] = {}
    
    # We need to track what the student has passed to check prerequisites, It will be empty for a new plan
     self.completed_modules = set(completed_modules) if completed_modules else set()

    @classmethod
    def for_student(
        cls,
        student: Student,
        catalogue: dict[str, Module],
        graph: PrerequisiteGraph,
    ) -> "Plan":
        plan = cls(catalogue, graph, student.completed_modules)
        plan.schedule = student.schedule
        return plan
   
    def add_semester(self, semester_name: str) -> None:
        """ This creates an empty semester in the schedule."""
   
        if semester_name not in self.schedule:
            self.schedule[semester_name] = []
        
    def get_year_credits(self, semester_name: str) -> int:
        """Calculate the total credits currently assigned to a year."""
        year = semester_year(semester_name)
        total = 0
        for name, codes in self.schedule.items():
            if semester_year(name) == year:
                total += sum(self.catalogue[code].module_credit for code in codes)
        return total

    def check_add_module(self, semester_name: str, module_code: str) -> str | None:
        """Check whether a module can be added to a semester."""
       
        if module_code not in self.catalogue:
            return f"Error: Module {module_code} not found in catalogue"
        if semester_name not in self.schedule:
            return f"Error: Semester {semester_name} does not exist."

        module = self.catalogue[module_code]

        if module_code in self.completed_modules:
            return f"Error: {module_code} is already completed." 

        for codes in self.schedule.values():
            if module_code in codes:
                return f"Error: {module_code} is already in this student's plan"
       
        if self.get_year_credits(semester_name) + module.module_credit > self.credit_cap:
            year = semester_year(semester_name)
            return (
                 f"Error: Adding {module_code} exceeds the {self.credit_cap} "
                 f"credit cap for Year {year}."
            )
       
        # A prerequisite counts if it is completed.
        done = set(self.completed_modules)
        this_year = semester_year(semester_name)
        for name, codes in self.schedule.items():
            other_year = semester_year(name)
            if this_year is not None and other_year is not None and other_year < this_year:
                done.update(codes)
        for prereq_code in self.graph.prerequisites_of(module_code):
            if prereq_code not in done:
                return (
                    f"Error: {module_code} requires {prereq_code}, "
                    "which is not completed or planned in an earlier year."
                )

        self.schedule[semester_name].append(module_code)
        return None
       
    
# The semesters a student can be planned into (used by the GUI dropdown and the CLI list).
SEMESTER_NAMES = [f"Year {y} Semester {s}" for y in (1, 2, 3) for s in (1, 2)]
    
LEVEL_4 = ["CSC10083", "CSC10084", "CSC10085", "CSC10086", "CSC10087"]
LEVEL_5 = ["CSC20109", "CSC20097", "CSC20101", "CSC20099", "CSC20079"]
LEVEL_6 = ["CSC30091", "CSC30105", "CSC30099", "CSC30103", "CSC30095", "CSC30101"]

def year_of_module(module_code: str) -> int | None:
   """ determins the year from the module code."""
   digit = module_code[3:4]
   if digit in ("1", "2", "3"):
       return int(digit)     
   return None

def modules_for_semester(catalogue: dict[str, Module], semester: str) -> list[str]:
    """Show only modules names that belong to the same year / semester"""
    year = semester_year(semester)
    return [ code for code in catalogue if year_of_module(code) == year]

def semester_year(semester: str) -> int | None:
    """Get year fromsemester name,  "Year 2 Semester 1" gives 2."""
    parts = semester.split()
    if len(parts) >= 2 and parts[1].isdigit():
        return int(parts[1])
    return None

def suggest_plan(
    student: Student,
    catalogue: dict[str, Module],
    graph: PrerequisiteGraph,
    year: int | None = None,
    credit_cap: int = 120,
) -> tuple[dict[str, list[str]], list[str]]:
    """Suggest modules in a valid prerequisite order."""

    plan: dict[str, list[str]] = {name: [] for name in SEMESTER_NAMES}
    order = kahn_topological_sort(graph)
    if order is None:
        return plan, []

    done = set(student.completed_modules)
    planned_elsewhere = set()
    if year is not None:
        for semester, codes in student.schedule.items():
            other_year = semester_year(semester)
            if other_year is not None and other_year < year:
                done.update(codes)
            if other_year != year:
                planned_elsewhere.update(codes)

    waiting = [code for code in order if code in catalogue and code not in done and code not in planned_elsewhere]
    if year is not None:
        waiting = [code for code in waiting if year_of_module(code) == year]
    semester_limit = credit_cap // 2  # 60 per semester keeps each year at 120

    for semester in SEMESTER_NAMES:
        this_year = semester_year(semester)
        if year is not None and this_year != year:
            continue
        credits = 0
        for code in list(waiting):
            if year_of_module(code) != this_year:
                continue
            prereqs_ready = all(pre in done for pre in graph.prerequisites_of(code))
            module_credit = catalogue[code].module_credit
            if prereqs_ready and credits + module_credit <= semester_limit:
                plan[semester].append(code)
                credits += module_credit
                waiting.remove(code)
        done.update(plan[semester])

    return plan, waiting



def apply_year_plan(student: Student, plan: dict[str, list[str]], year: int) -> None:
    """Swap in the suggested modules for one year, leaving other years alone."""
    for semester in list(student.schedule):
        if semester_year(semester) == year:
            del student.schedule[semester]
    for semester, codes in plan.items():
        if codes and semester_year(semester) == year:
            student.schedule[semester] = codes


def describe_plan(plan: dict[str, list[str]], catalogue: dict[str, Module]) -> list[str]:
    """Turn a plan into readable lines, one per semester, with credit totals."""
    lines = []
    for semester, codes in plan.items():
        if codes:
            total = sum(catalogue[code].module_credit for code in codes)
            lines.append(f"{semester} ({total} credits): {', '.join(codes)}")
    return lines

def default_prerequisites() -> list[list[str]]:
    """Starting rules: every Level 4 module unlocks every Level 5 module,
    and every Level 5 module unlocks every Level 6 module."""
 
    pairs = [[a, b] for a in LEVEL_4 for b in LEVEL_5]
    pairs += [[a, b] for a in LEVEL_5 for b in LEVEL_6]
    return pairs
    
def build_state(
    data: dict[str, Any],
) -> tuple[dict[str, Module], PrerequisiteGraph, dict[str, Student]]:
    """Turn the loaded JSON into (catalogue, graph, students)."""
    if "prerequisites" not in data:
        data["prerequisites"] = default_prerequisites()

    catalogue: dict[str, Module] = {}
    graph = PrerequisiteGraph()
    for mod_dict in data.get("modules", []):
        module = Module.from_dict(mod_dict)
        catalogue[module.module_code] = module
        graph.add_module(module.module_code)
    for prereq, dependent in data["prerequisites"]:
        graph.add_prerequisite(prereq, dependent)

    students: dict[str, Student] = {}
    for stu_dict in data.get("students", []):
        student = Student.from_dict(stu_dict)
        students[student.student_id] = student

    return catalogue, graph, students

def export_state(
    data: dict[str, Any],
    catalogue: dict[str, Module],
    graph: PrerequisiteGraph,
    students: dict[str, Student]
) -> None:
    """Copy the in-memory state back into the data dict, ready for Repository.save."""
    data["modules"] = [mod.to_dict() for mod in catalogue.values()]
    data["prerequisites"] = graph.edges()
    data["students"] = [stu.to_dict() for stu in students.values()]

def create_module(
    catalogue: dict[str, Module],
    graph: PrerequisiteGraph,
    code: str,
    title: str,
    credits_text: str,
    semester: str
) -> str | None:
    """Validate the raw text from a form or prompt and add the module."""
    code = code.strip().upper()
    title = title.strip()
    if not code or not title:
        return "Code and title cannot be empty."
    if code in catalogue:
        return f"{code} already exists in the catalogue."
    try:
        credits = int(credits_text.strip())
    except ValueError:
        return "Credits must be a whole number."
    if credits <= 0:
        return "Credits must be greater than zero."

    catalogue[code] = Module(code, title, credits, semester.strip() or "Not Specified")
    graph.add_module(code)
    return None


def create_prerequisite(
    catalogue: dict[str, Module],
    graph: PrerequisiteGraph,
    prerequisite: str,
    dependent: str,
) -> str | None:
    """Add a prerequisite rule, refusing anything that would create a cycle."""
    prerequisite = prerequisite.strip().upper()
    dependent = dependent.strip().upper()
    if prerequisite not in catalogue or dependent not in catalogue:
        return "Both module codes must exist in the catalogue."
    if prerequisite == dependent:
        return "A module cannot be its own prerequisite."
    if dependent in graph.dependents_of(prerequisite):
        return "That prerequisite already exists."

    graph.add_prerequisite(prerequisite, dependent)
    if kahn_topological_sort(graph) is None:  # a cycle: undo the change
        graph.dependents[prerequisite].remove(dependent)
        return "That would create a circular prerequisite."
    return None


def create_student(
    students: dict[str, Student], name: str
) -> tuple[Student | None, str | None]:
    """Add a student."""
    name = " ".join(name.split())  # trims and collapses extra spaces
    if not name:
        return None, "Student name cannot be empty."
    for existing in students.values():
        if existing.student_name.lower() == name.lower():
            return None, f"{existing.student_name} already exists ({existing.student_id})."
    student_id = f"S{len(students) + 1:04d}"
    student = Student(student_id, name)
    students[student_id] = student
    return student, None


def assign_module(
    student: Student,
    catalogue: dict[str, Module],
    graph: PrerequisiteGraph,
    semester: str,
    module_code: str,
) -> str | None:
    """Assign a module to a student's semester."""
    semester = semester.strip()
    if semester not in SEMESTER_NAMES:
        return "Please choose a semester from the list."
    plan = Plan.for_student(student, catalogue, graph)
    plan.add_semester(semester)
    return plan.check_add_module(semester, module_code)


def complete_module(
    student: Student, catalogue: dict[str, Module], module_code: str
) -> str | None:
    """Mark a module as completed, which can unlock modules that depend on it."""
    if module_code not in catalogue:
        return f"Module {module_code} not found in catalogue."
    if module_code in student.completed_modules:
        return f"{module_code} is already marked as completed."
    student.completed_modules.append(module_code)
    return None


def semester_credits(
    student: Student, catalogue: dict[str, Module], semester: str
) -> int:
    """Total credits a student has planned in one semester."""
    return sum(
        catalogue[code].module_credit for code in student.schedule.get(semester.strip(), [])
    )


def students_using(students: dict[str, Student], module_code: str) -> list[Student]:
    """Students who have this module planned or completed."""
    return [
        s
        for s in students.values()
        if module_code in s.completed_modules
        or any(module_code in codes for codes in s.schedule.values())
    ]


def delete_module(
    catalogue: dict[str, Module],
    graph: PrerequisiteGraph,
    students: dict[str, Student],
    module_code: str,
) -> str | None:
    """Delete a module everywhere."""
    if module_code not in catalogue:
        return f"Module {module_code} not found in catalogue."
    del catalogue[module_code]
    graph.remove_module(module_code)
    for student in students.values():
        if module_code in student.completed_modules:
            student.completed_modules.remove(module_code)
        for codes in student.schedule.values():
            if module_code in codes:
                codes.remove(module_code)
    return None