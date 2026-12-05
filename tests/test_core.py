"""test for core.py
This should call the core module directly to verify the if the logic behaves as it should
"""

from core import (
    Module, 
    Student, 
    Repository, 
    PrerequisiteGraph, 
    kahn_topological_sort, 
    Plan, 
    modules_for_semester,
    create_module,
    create_student,
    assign_module,
    complete_module,
    delete_module,
    suggest_plan,
    remove_from_plan,
    clear_plan
)


def test_module_equality_uses_field_values():
    a = Module("CSC44102", "Foundations of Programming", 15, "Fall")
    b = Module("CSC44102", "Foundations of Programming", 15, "Fall")
    assert a == b
    
    
def test_module_to_dict_and_back():
    original = Module("CSC44102", "Foundations of Programming", 15, "Fall")
    rebuilt = Module.from_dict(original.to_dict())
    assert rebuilt == original
    
    
def test_students_have_independent_completed_list():
    a = Student("S001", "Ommy Oma")
    b = Student("S002", "Nancy Nanny")
    a.completed_modules.append("CSC44102")
    assert a.completed_modules == ["CSC44102"]
    assert b.completed_modules == []
    

def test_student_to_dict_and_back():
    original = Student("S001", "Ommy Oma", ["CSC44102", "CSC44103"])
    rebuilt = Student.from_dict(original.to_dict())
    assert rebuilt == original
    

def test_repository_save_then_load_roundtrip(tmp_path):
    repo =  Repository(tmp_path / "does_not_exist.json")
    assert repo.load() == {"modules": [], "students":[]}
    

def test_repository_load_returns_empty_when_file_missing(tmp_path):
    repo = Repository(tmp_path / "does_not_exist.json")


def test_repository_save_then_load_roundtrip(tmp_path):
    repo = Repository(tmp_path / "data.json")
    payload = {
        "modules": [Module("CSC44102", "Foundations of Programming", 15, "Fall").to_dict()],
        "students": [Student("S001", "Ommy Oma", ["CSC44102"]).to_dict()]
    } 
    repo.save(payload)
    loaded = repo.load()
    assert loaded == payload



#Prerequisite graph and topological sort
# it is used by the course planner to determine which module a student can take and in what order. 
from core import Module, Student, Repository, PrerequisiteGraph, kahn_topological_sort

def test_topological_sort_produces_valid_order():
    graph = PrerequisiteGraph()
    graph.add_prerequisite("CSC44101", "CSC44102")
    graph.add_prerequisite("CSC44101", "CSC44103")
    graph.add_prerequisite("CSC44102", "CSC44104") 
    graph.add_prerequisite("CSC44102", "CSC44105")
    graph.add_prerequisite("CSC44103", "CSC44105")
    graph.add_prerequisite("CSC44104", "CSC44201")
    
    order = kahn_topological_sort(graph)
    
    assert order is not None
    # Prerequite should appear before it's dependent
    position = {code: index for index, code in enumerate(order)}
    for prerequisite, dependents in graph.dependents.items():
        for prerequisite, dependents in graph.dependents.items():
            for dependent in dependents:
                assert position[prerequisite] < position[dependent]
                
def test_topological_sort_includes_every_module():
    graph = PrerequisiteGraph()
    graph.add_prerequisite("CSC44101", "CSC44102")
    graph.add_prerequisite("CSC44102", "CSC44103")
    graph.add_module("CSC44201")
    
    
    order = kahn_topological_sort(graph)
    
    
    assert order is not None
    assert len(order) == 4
    assert set(order) == {"CSC44101", "CSC44102", "CSC44103", "CSC44201"}
    
    
def test_topological_sort_detects_cycles():
    graph = PrerequisiteGraph()
    graph.add_prerequisite("CSC44101", "CSC44102")  # Create a cycle: B requires A, A requires B
    graph.add_prerequisite("CSC44102", "CSC44103")   # C requires B
    graph.add_prerequisite("CSC44103", "CSC44101")   # A requires C, completing the cycle

    order = kahn_topological_sort(graph)

    assert order is None  # Should return None when a cycle is detected


def test_plan_blocks_module_without_prerequisites():
    m1 = Module("CSC10087", "Computational Foundations", 30, "Semester 1")
    m2 = Module("CSC20109", "Web Technologies and Databases", 30, "Semester 1")
    catalogue = {"CSC10087": m1, "CSC20109": m2}
    
    
    graph = PrerequisiteGraph()
    #To take Web Technologies and Databases, the student must have passed level 4 Computational foundations
    graph.add_prerequisite("CSC10087", "CSC20109")
    
    #A new plan with no completed module
    plan = Plan(catalogue, graph)
    plan.add_semester("Year 1")
    
    #Attemplting to add a module 5 without the level 4 prerequisite
    error = plan.check_add_module("Year 1", "CSC20109")
    
    #It should block it and return an error message
    assert error is not None
    assert "requires CSC10087" in error
    

def test_plan_allow_module_when_prerequisite_is_completed():
    m1 = Module("CSC10087", "Computational Foundations", 30, " Semester 1")
    m2 = Module("CSC20109", "Web Technologies and Databases", 30, "Semester 1")
    catalogue = {"CSC10087": m1, "CSC20109": m2}
    
    graph = PrerequisiteGraph()
    graph.add_prerequisite("CSC10087", "CSC20109")

    # This student has already passed CSC10087 in level 4
    plan = Plan(catalogue, graph, completed_modules=["CSC10087"])
    plan.add_semester("Year 2")
    
    #Adding level 5 modules
    error = plan.check_add_module("Year 2", "CSC20109")
    
    #check if it succeed
    assert error is None
    assert plan.get_year_credits("Year 2") == 30   
    
def test_plan_enforces_credit_cap():
    #using real level 4 modules
    m1 = Module("CSC10083", "Agile Minds: Development and the Professional World", 30, "Semester 1")
    m2 = Module("CSC10087", "Computational Foundations", 30, "Semester 1")
    m3 = Module("CSC10084", "Problem Solving and Computer Programming", 30, "Semester 1-2")
    m4 = Module("CSC10085", "Introduction to Cybercrime", 15, "Semester 2")
    m5 = Module("CSC10086", "Fundamentals of Computer Systems", 15, "Semester 2")
    
    catalogue = {
        "CSC10083": m1,
        "CSC10087": m2,
        "CSC10084": m3,
        "CSC10085": m4,
        "CSC10086": m5
    }
    graph = PrerequisiteGraph()
    
    # Maximum credit unit allowed per year is 120
    plan = Plan(catalogue, graph, credit_cap=120)
    plan.add_semester("Year 1")
    
    #Add the first four modules 
    plan.check_add_module("Year 1", "CSC10083")
    plan.check_add_module("Year 1", "CSC10087")
    plan.check_add_module("Year 1", "CSC10084")
    plan.check_add_module("Year 1", "CSC10085")
    
    #Trying to add another module to make it up tp 120 credit unit
    error_1 = plan.check_add_module("Year 1", "CSC10086")
    assert error_1 is None
    assert plan.get_year_credits("Year 1") == 120

    #Lets try to add another module that will exceed the required unit of 120, the spp should throw an error
    m6 = Module("CSC10099", "Extra Module", 15, "Semester 2")
    plan.catalogue["CSC10099"] = m6
    error_2 = plan.check_add_module("Year 1", "CSC10099")
    assert error_2 is not None
    assert "exceeds the 120 credit cap" in error_2
    
    
def  test_cli_imports_without_crashing():
    # We just wanted to make sure cli.py has no syntax errors
    #cli.py should be imported alongside core.py
    from cli import show_menu, main
    assert show_menu is not None
    assert main is not None
    
    
def test_gui_imports_without_vrashing():
    from gui import CoursePlannerApp
    assert CoursePlannerApp is not None


def test_modules_for_semester_only_shows_that_year():
    catalogue = {
        "CSC10083": Module("CSC10083", "Year one module", 30, "Semester 1"),
         "CSC20109": Module("CSC20109", "Year two module", 30, "Semester 1")

    }
    assert modules_for_semester(catalogue, "Year 1 Semester 1") == ["CSC10083"]
    assert modules_for_semester(catalogue, "Year 2 Semester 2") == ["CSC20109"]

def test_plan_blocks_duplicate_module():
     catalogue = {"CSC10083": Module("CSC10083", "Year one module", 30, "1")}
     plan = Plan(catalogue, PrerequisiteGraph())
     plan.add_semester("Year 1 Semester 1")
     assert plan.check_add_module("Year 1 Semester 1", "CSC10083") is None
     assert plan.check_add_module("Year 1 Semester 1", "CSC10083") is not None


def test_credit_cap_counts_the_whole_year():
    catalogue = {
        "CSC10001": Module("CSC10001", "Year one module", 60, "1"),
        "CSC10002": Module("CSC10002", "Year one module", 60, "2"),
        "CSC10003": Module("CSC10003", "Year one module", 15, "2")
    }
    plan = Plan(catalogue, PrerequisiteGraph())
    plan.add_semester("Year 1 Semester 1")
    plan.add_semester("Year 1 Semester 2")
    
    assert plan.check_add_module("Year 1 Semester 1", "CSC10001") is None
    assert plan.check_add_module("Year 1 Semester 2", "CSC10002") is None
    assert plan.check_add_module("Year 1 Semester 2", "CSC10003") is not None


def test_create_module_rejects_credits_that_are_not_a_number():
    catalogue = {}
    error = create_module(catalogue, PrerequisiteGraph(), "CSC10001", "Test Module", "abc", "1")
    assert error is not None
    assert catalogue == {}

def test_creat_module_adds_a_valid_module():
    catalogue = {}
    error = create_module(catalogue, PrerequisiteGraph(), "csc10001", "Test ", "30", "1")
    assert error is None
    assert "CSC10001" in catalogue

def test_assign_module_puts_in_the_student_plan():
    catalogue = {"CSC10001": Module("CSC10001", "Test", 30, "1")}
    student = Student("S001", "Test Student")
    error = assign_module(student, catalogue, PrerequisiteGraph(), "Year 1 Semester 1", "CSC10001")
    assert error is None
    assert student.schedule["Year 1 Semester 1"] == ["CSC10001"]

def test_delete_module_removes_it_from_students_too():
    catalogue = {"CSC10001": Module("CSC10001", "Test", 30, "1")}
    graph = PrerequisiteGraph()
    student = Student("S0001", "Test Student")
    students = {"S0001": student}
    complete_module(student, catalogue, "CSC10001")
    assert student.completed_modules == ["CSC10001"]

    delete_module(catalogue, graph, students, "CSC10001")
    assert "CSC10001" not in catalogue
    assert student.completed_modules == []

def test_suggest_plan_puts_prerequisites_first():
    catalogue = {
        "CSC10001": Module("CSC10001", "Year one A", 30, "1"),
        "CSC10002": Module("CSC10002", "Year one B", 30, "1"),
        "CSC20001": Module("CSC20001", "Year two A", 30, "1"),
    }
    graph = PrerequisiteGraph()
    for code in catalogue:
        graph.add_module(code)
    graph.add_prerequisite("CSC10001", "CSC20001")
    student = Student("S0001", "Test Student")

    plan, left_over = suggest_plan(student, catalogue, graph)

    assert plan["Year 1 Semester 1"] == ["CSC10001", "CSC10002"]
    assert plan["Year 2 Semester 1"] == ["CSC20001"]
    assert left_over == []


def test_suggest_plan_skips_completed_modules():
    catalogue = {
        "CSC10001": Module("CSC10001", "Year one A", 30, "1"),
        "CSC10002": Module("CSC10002", "Year one B", 30, "1"),
    }
    graph = PrerequisiteGraph()
    for code in catalogue:
        graph.add_module(code)
    student = Student("S0001", "Test Student", completed_modules=["CSC10001"])

    plan, left_over = suggest_plan(student, catalogue, graph)

    assert plan["Year 1 Semester 1"] == ["CSC10002"]

def test_remove_from_plan_takes_the_module_out():
    student = Student("S0001", "Ama Mensah")
    student.schedule = {"Year 1 Semester 1": ["CSC10001", "CSC10002"]}
    assert remove_from_plan(student, "CSC10001") is None
    assert student.schedule == {"Year 1 Semester 1": ["CSC10002"]}
    # Removing something that is not planned gives an error message
    assert remove_from_plan(student, "CSC99999") is not None

def test_clear_plan_for_one_year_keeps_the_others():
    student = Student("S0001", "Ama Mensah")
    student.schedule = {
        "Year 1 Semester 1": ["CSC10001"],
        "Year 2 Semester 1": ["CSC20001"],
    }
    clear_plan(student, 1)
    assert student.schedule == {"Year 2 Semester 1": ["CSC20001"]}
    clear_plan(student)
    assert student.schedule == {}

def test_completing_a_module_removes_it_from_the_plan():
    catalogue = {"CSC10001": Module("CSC10001", "Test", 30, "1")}
    student = Student("S0001", "Ama Mensah")
    student.schedule = {"Year 1 Semester 1": ["CSC10001"]}
    complete_module(student, catalogue, "CSC10001")
    assert student.completed_modules == ["CSC10001"]
    assert student.schedule == {}

