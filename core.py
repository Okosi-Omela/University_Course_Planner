"""The Core logic of University Course Planner python application."""
from __future__ import annotations
import json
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
        """Return a JSON-ready dict representation of this module"""
        
        return {
            "module_code": self.module_code,
            "module_title": self.module_title,
            "module_credit": self.module_credit,
            "semester": self.semester
        } 
   
   @classmethod
   def from_dict(cls, data: dict[str, Any]) -> "Module":
        """This will build a Module from a dictionary
        'cls' is the module class itself, and it is passed automatically because this
        is a class method."""
        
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
   student_id: This is a unique  id for example "S0001".
   student_name: This is the full name of a student for example "Ommy Oma".
   completed_modules: Shows codes of modules the student passed.
   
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
        """This will build a Student from a dictionary
        'cls' is the student class itself, and it is passed automatically because this
        is a class method."""
        
        return cls(
            student_id=data["student_id"],
            student_name=data["student_name"],
            completed_modules=data.get("completed_modules", []),
            schedule=data.get("schedule", {})
        )
        
class Repository:
    """This block loads and saves the whole planner state o a JSON file
    This is the only class in the application that touches the filesystem, Everyother parts of the
    code communicates with this class, never directly to files. It is this seperation that will allow
    the CLI nad GUI to share one core logic. """
    
    
    def __init__(self, path: str = "data.json") -> None:
        self.path = Path(path)
        
    def load(self) -> dict[str, Any]:
        """" Returns the saved state as a dictionary.
        The application should start clean upon first run. It should return an empty catalogue"""
        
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
    """This class is responsible for checking if a student 
    has completed the prerequisites for a module:- a directed graph module prerequisites.
    
    here nodes are module codes example CSC44101.
    An edge a -> b means "a is a prerequisite of b".
    """
    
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
    Time complexity: O(V + E) where V is the number of modules and E is the number of prerequisites.
    space complexity: O(V + E) where V is the number of modules and E is the number of prerequisites.
    each module is queued once, each edge followed once
    the in-degree dict and the queue.
    """
    
    from collections import deque
    in_degree: dict[str, int] = {code: 0 for code in graph.dependents}            
    for dependents in graph.dependents.values():
        for dependent in dependents:
            in_degree[dependent] += 1
            
   #modules with no prerequisites are ready to be taken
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
    """ This represents a student's active study plan accross their degree
    The student advisor builds this plan semester by semester. This class acts 
    as the rule engine. It prevents overloading credits and ensuring prerequisites
    are repected.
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
    
        """Build a Plan on top of a student's own data.
        plan.schedule IS student.schedule (the same dict object), so every module
        the plan accepts is stored on the student and saved with them."""
        
        plan = cls(catalogue, graph, student.completed_modules)
        plan.schedule = student.schedule
        return plan
   
    def add_semester(self, semester_name: str) -> None:
        """ This creates an empty semester in the schedule."""
   
        if semester_name not in self.schedule:
        self.schedule[semester_name] = []
        
    def get_credits(self, semester_name: str) -> int:
        """Calculate the total credits currently assigned to a semester."""
        return sum(
            self.catalogue[code].module_credit
            for code in self.schedule.get(semester_name, [])
        )

    def check_add_module(self, semester_name: str, module_code: str) -> str | None:
        """Check whether a module can be added to a semester."""
       
        if module_code not in self.catalogue:
            return f"Error: Module {module_code} not found in catalogue"
        if semester_name not in self.schedule:
            return f"Error: Semester {semester_name} does not exist."

        module = self.catalogue[module_code]

        if module_code in self.completed_modules:
            return f"Error: {module_code} is already completed." 
       
        if self.get_credits(semester_name) + module.module_credit > self.credit_cap:
            return (
                 f"Error: Adding {module_code} exceeds the {self.credit_cap} "
                 f"credit cap for {semester_name}."
            )
       
        # A prerequisite must already be completed before adding this module.
        for prereq_code, in self.graph.prerequisites_of(module_code):
            if prereq_code not in self.completed_modules:
                return (
                    f"Error: {module_code} requires {prereq_code}, "
                    "which has not been completed."
                )

        self.schedule[semester_name].append(module_code)
        return None
       
    
    # The semesters a student can be planned into (used by the GUI dropdown and the CLI list).
SEMESTER_NAMES = [f"Year {y} Semester {s}" for y in (1, 2, 3) for s in (1, 2)]
    
LEVEL_4 = ["CSC10083", "CSC10084", "CSC10085", "CSC10086", "CSC10087"]
LEVEL_5 = ["CSC20109", "CSC20097", "CSC20101", "CSC20099", "CSC20079"]
LEVEL_6 = ["CSC30091", "CSC30105", "CSC30099", "CSC30103", "CSC30095", "CSC30101"]
    
    
def default_prerequisites() -> list[list[str]]:
    """Starting rules: every Level 4 module unlocks every Level 5 module,
    and every Level 5 module unlocks every Level 6 module."""
 
    pairs = [[a, b] for a in LEVEL_4 for b in LEVEL_5]
    pairs += [[a, b] for a in LEVEL_5 for b in LEVEL_6]
    return pairs
    
def build_state(
    data: dict[str, Any],
) -> tuple[dict[str, Module], PrerequisiteGraph, dict[str, Student]]:
    """Turn the loaded JSON into (catalogue, graph, students).
    If the file has no saved prerequisites yet, the default rules are used."""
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