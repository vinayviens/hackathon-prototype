#!/usr/bin/env python3
"""
Classroom Timetable Generator using OR-Tools CP-SAT Solver
Usage: python solver.py '<json_input>'
"""

import sys
import json
from ortools.sat.python import cp_model


def solve_timetable(input_data):
    """
    Solve classroom timetable problem using CP-SAT solver.
    
    Args:
        input_data: Dictionary containing courses, teachers, rooms, and slots
    
    Returns:
        Dictionary with status and timetable solution
    """
    # Parse input data
    courses = input_data.get('courses', [])
    teachers = input_data.get('teachers', [])
    rooms = input_data.get('rooms', [])
    slots = input_data.get('slots', [])
    
    # Validate input
    if not courses or not teachers or not rooms or not slots:
        return {
            "status": "failed",
            "reason": "No feasible timetable"
        }
    
    # Create the model
    model = cp_model.CpModel()
    
    # Create decision variables
    # x[c][t][r][s] = 1 if course c is taught by teacher t in room r at slot s
    x = {}
    for c, course in enumerate(courses):
        for t, teacher in enumerate(teachers):
            for r, room in enumerate(rooms):
                for s, slot in enumerate(slots):
                    x[c, t, r, s] = model.NewBoolVar(f'x_{c}_{t}_{r}_{s}')
    
    # Constraint 1: Every course must be assigned exactly one teacher, room, and slot
    for c in range(len(courses)):
        model.Add(sum(x[c, t, r, s] 
                     for t in range(len(teachers))
                     for r in range(len(rooms))
                     for s in range(len(slots))) == 1)
    
    # Constraint 2: No two courses in the same room at the same time
    for r in range(len(rooms)):
        for s in range(len(slots)):
            model.Add(sum(x[c, t, r, s]
                         for c in range(len(courses))
                         for t in range(len(teachers))) <= 1)
    
    # Constraint 3: No teacher should handle two courses at the same time
    for t in range(len(teachers)):
        for s in range(len(slots)):
            model.Add(sum(x[c, t, r, s]
                         for c in range(len(courses))
                         for r in range(len(rooms))) <= 1)
    
    # Constraint 4: Respect teacher availability
    for c in range(len(courses)):
        for t, teacher in enumerate(teachers):
            available_slots = teacher.get('available', [])
            for s, slot in enumerate(slots):
                if slot not in available_slots:
                    # Teacher t is not available at slot s
                    for r in range(len(rooms)):
                        model.Add(x[c, t, r, s] == 0)
    
    # Create solver and solve
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 10.0  # Set timeout
    status = solver.Solve(model)
    
    # Process results
    if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:
        timetable = []
        for c, course in enumerate(courses):
            for t, teacher in enumerate(teachers):
                for r, room in enumerate(rooms):
                    for s, slot in enumerate(slots):
                        if solver.Value(x[c, t, r, s]) == 1:
                            timetable.append({
                                "course": course,
                                "teacher": teacher['name'],
                                "room": room,
                                "slot": slot
                            })
        
        return {
            "status": "success",
            "timetable": timetable
        }
    else:
        return {
            "status": "failed",
            "reason": "No feasible timetable"
        }


def main():
    """Main function to parse input and run solver."""
    # Check if argument is provided
    if len(sys.argv) != 2:
        print(json.dumps({
            "status": "failed",
            "reason": "No input provided"
        }))
        sys.exit(1)
    
    try:
        # Parse JSON input from command line
        input_json = sys.argv[1]
        input_data = json.loads(input_json)
        
        # Solve the timetable problem
        result = solve_timetable(input_data)
        
        # Print result as JSON
        print(json.dumps(result, indent=2))
        
    except json.JSONDecodeError as e:
        print(json.dumps({
            "status": "failed",
            "reason": f"Invalid JSON input: {str(e)}"
        }))
        sys.exit(1)
    except Exception as e:
        print(json.dumps({
            "status": "failed",
            "reason": f"Error: {str(e)}"
        }))
        sys.exit(1)


if __name__ == "__main__":
    main()