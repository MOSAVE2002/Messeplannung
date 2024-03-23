import gurobipy as gp
from gurobipy import GRB
import pandas as pd
import matplotlib.pyplot as plt
import sys
import random 
import os
import csv
import time
from collections import namedtuple
import math


class Settings:
    def __init__(self, 
                 data_path: str = "data/halls/hall_2.xlsx",
                 hall_width: int = 150,
                 hall_height: int = 100,
                 percentage_dist: float = 0.005,
                 percentage_close: float = 0.01,
                 number_of_configs: int = 1,
                 output_info: bool = True,
                 plot_solution: bool = True,
                 p_com: tuple[int] = (0, 0),
                 time_limit: int = None,
                 mip_gap: float = 1e-4,
                 of_type: str = "relation_matrix",
                 fixed_structs: dict = {}) -> None:
        '''
        This class is used to define the settings of the model.

        Parameters
        ----------
        data_path : str
            Path to the excel file
        hall_width : int
            Width of the hall
        hall_height : int
            Height of the hall
        percentage_close : float
            Percentage of the relationship matrix that should be set to 1
        percentage_dist : float
            Percentage of the relationship matrix that should be set to -1
        number_of_configs : int
            The number of configurations to derive per class (maximum is 8)
        output_info : bool
            Whether to print output information
        time_limit : int
            Time limit for the model
        mip_gap : float
            MIP gap
        plot_solution : bool
            Whether to plot the solution
        of_type : str
            Output format
        fixed_structs : dict
            Dictionary of fixed objects
        '''
        # Basic settings
        self.data_path = data_path
        self.hall_width = hall_width
        self.hall_height = hall_height
        self.percentage_dist = percentage_dist
        self.percentage_close = percentage_close
        self.number_of_configs = number_of_configs
        self.output_info = output_info
        self.plot_solution = plot_solution
        self.p_com = p_com
        self.time_limit = time_limit
        self.mip_gap = mip_gap
        self.of_type = of_type
        self.fixed_structs = fixed_structs


def check_inequality(i: str, j: str, fixed: dict):
    '''
    Helper function to check for inequality between object i and object j. Mostly
    the objects are stands but they can be fixed objects which either
    want to be checked for overlap or not.

    Parameters
    ----------
    i : str
        First object
    j : str
        Second object
    fixed : dict
        Dictionary of fixed objects

    Returns
    -------
    bool
        True if i and j are not equal respectively if they should be checked
        False if i and j are equal or in other words shouldn't be checked
    '''
    try:
        return int(i.split("_")[0]) != int(j.split("_")[0])
    
    except ValueError:
        if i in fixed and j in fixed:
            return False
        return True
    

def derive_params(stand_data: pd.DataFrame, 
                  pref_mat: dict = None,
                  priority: dict = None,
                  stand_types: str = None,
                  number_of_configs: int = 1,
                  percentage_dist: float = 0.005,
                  percentage_close: float = 0.02,
                  print_pref_and_priority: bool = False) -> tuple[dict, pd.DataFrame]:
    '''
    Function used to derive the data in the form the models needs from the input data.

    Parameters
    ----------
    stand_data : pd.DataFrame
        Input data
    pref_mat : dict
        Preference matrix for every pair of stands
        -1: stand j is not preferred to stand i
        0: stand j is indifferent to stand i
        1: stand j is preferred to stand i
    priority : dict
        priority rating for every stand
    number_of_configs : int
        The number of configurations to derive per class (maximum is 8)
    percentage_dist : float
        Percentage of the relationship matrix that should be set to -1
    percentage_close : float
        Percentage of the relationship matrix that should be set to 1

    Returns
    -------
    tuple
        wr, hr, colors, pref_mat, priority
    '''
    # Setting a seed
    random.seed(1337)

    types = ["r", "e", "k", "b"]
    if stand_types is None:
        stand_types = {idx: random.choice(types) 
                       for idx in stand_data.index}

    colors = {}

    # {"Rot": "Reihenstand", 
    # "Orange": "Eckstand", 
    # "Grün": "Kopfstand", 
    # "Blau": "Blockstand"}

    # Change colors to represent the stand type
    for key, value in stand_types.items():
        if value == "r":
            colors[str(key)] = "tab:red" # Reihenstand 
        
        elif value == "e":
            colors[str(key)] = "tab:orange" # Eckstand
        
        elif value == "k":
            colors[str(key)] = "tab:green" # Kopfstand
        
        elif value == "b":
            colors[str(key)] = "tab:blue" # Blockstand
    
    width, height = {}, {}
    for stand_index in stand_data.index:
        for i in range(1, number_of_configs + 1):
            if stand_types[stand_index] == "b" and i > 2:
                continue

            elif i <= 4:
                width[f"{stand_index}_{stand_types[stand_index]}{i}"] = stand_data["width"][stand_index]
                height[f"{stand_index}_{stand_types[stand_index]}{i}"] = stand_data["height"][stand_index]

            else:
                width[f"{stand_index}_{stand_types[stand_index]}{i}"] = stand_data["height"][stand_index]
                height[f"{stand_index}_{stand_types[stand_index]}{i}"] = stand_data["width"][stand_index]

    open_sides = {}
    for stand_type in types:
        for number in range(1, number_of_configs + 1):
            if stand_type == "r":
                if number // 5 == 0:
                    open_sides[f"{stand_type}{number}"] = [number]

                else:
                    open_sides[f"{stand_type}{number}"] = [number % 4 + 1]

            elif stand_type == "e":
                dict_e = {1: [1, 2], 2: [2, 3], 3: [3, 4], 4: [1, 4],
                          5: [1, 4], 6: [1, 2], 7: [2, 3], 8: [3, 4]}

                open_sides[f"{stand_type}{number}"] = dict_e[number]

            elif stand_type == "k":
                if number // 5 == 0:
                    ret = [i for i in range(1, 5)]
                    ret.remove(number)

                    open_sides[f"{stand_type}{number}"] = ret

                else:
                    ret = [i for i in range(1, 5)]
                    ret.remove(number % 4 + 1)

                    open_sides[f"{stand_type}{number}"] = ret

            elif stand_type == "b":
                if number > 2:
                    break
                
                # All sides are open
                open_sides[f"{stand_type}{number}"] = [i for i in range(1, 5)]

    # Randomly generate the preference matrix
    if pref_mat is None:
        pref_mat = dict()

        for i in stand_data.index:
            for j in stand_data.index:
                if i != j:
                    random_int = random.randint(1, 1000)

                    if random_int > 1000 * (1 - percentage_dist):
                        pref_mat[(str(i), str(j))] = -1

                    elif random_int > 980 * (1 - percentage_dist - percentage_close):
                        pref_mat[(str(i), str(j))] = 1

    # Randomly generate the priority matrix
    priority_set = [1, 2, 3, 4, 5]
    median = stand_data["area"].median()
    
    if priority is None:
        priority = {str(key): max(priority_set) if stand_data["area"][key] > median 
                        else random.choice(priority_set[:-1]) for key in stand_data.index}

    if print_pref_and_priority:
        print("Preference Matrix: ", 
            pref_mat, 
            "Priority Matrix: ", 
            priority, sep="\n")
    
    return width, height, colors, pref_mat, priority, open_sides


def solve_model(fixed_structs: dict,
                stand_data: pd.DataFrame,
                settings: Settings,
                placed_stand_coordinates: namedtuple = None,
                colors: dict = None,
                pref_mat: pd.DataFrame = None,
                stand_types: dict = None,
                priority: dict = None) -> namedtuple:
    '''
    Function used to solve the bin packing problem.

    Parameters
    ----------
    fixed_structs : dict
        Fixed structures
    stand_data : pd.DataFrame
        Input data
    colors : dict
        Colors of the stands
    pref_mat : pd.DataFrame
        Preference matrix for every pair of stands
        -1: stand j is not preferred to stand i
        0: stand j is indifferent to stand i
        1: stand j is preferred to stand i
    stand_types : dict
        Dictionary of stand types
    stand_types : dict
        Types of stands
    priority : dict
        Priority matrix

    Returns
    -------
    namedtuple
        Struct with information about the solution
    '''
    # Derive Params from stand_data
    # preference dict and significance rating per stand needed
    # s_i and p_ij
    width, height, update_colors, preference, priority, open_sides = derive_params(stand_data=stand_data,
                                                                                   pref_mat=pref_mat,
                                                                                   priority=priority,
                                                                                   stand_types=stand_types,
                                                                                   number_of_configs=settings.number_of_configs,
                                                                                   percentage_dist=settings.percentage_dist,
                                                                                   percentage_close=settings.percentage_close)
    
    if colors is not None:
        colors.update(update_colors)
    
    else:
        colors = update_colors

    # Parameters
    alpha = 1
    g = 3
    distance_of_types = ["relation_matrix", "relation_matrix_big_m", "com_z_dist"]
    I = list(width.keys())

    # If ground truth not defined add it to the fixed structs
    if "fixed_ground_truth" not in fixed_structs.keys():
        fixed_structs["fixed_ground_truth"] = {
            "x": settings.p_com[0],
            "y": settings.p_com[1],
            "width": 0,
            "height": 0,
            "check": False, # Whether it has to be checked for open sides
            "open_sides": [] # Which sides should be open 
        }

    # Add the stands from the previous iteration
    # to the fixed structs as so called fixed stands
    if placed_stand_coordinates is not None:
        fixed_structs.update({
            f"fixed_stand_{stand}": {
                "x": placed_stand_coordinates.x[stand],
                "y": placed_stand_coordinates.y[stand],
                "width": placed_stand_coordinates.w[stand],
                "height": placed_stand_coordinates.h[stand],
                "check": True,
                "open_sides": open_sides[stand.split("_")[1]],
            } for stand in placed_stand_coordinates.x.keys()
        })

    # Extend I, the set of all objects with the fixed structs
    I.extend([key for key in fixed_structs.keys()])

    unique_stand_ids = [i.split("_")[0] for i in I if not i.startswith("fixed")]

    # Define I_smaller_J and I_bigger_J for distance calculation
    I_smaller_J = [(i, j) for i in I for j in I if 
                   not (i.startswith("fixed") or j.startswith("fixed")) 
                   and int(i.split("_")[0]) < int(j.split("_")[0])]
    
    I_bigger_J = [(i, j) for i in I for j in I if 
                  not (i.startswith("fixed") or j.startswith("fixed")) 
                  and int(i.split("_")[0]) > int(j.split("_")[0])]
    
    # Log the computing time
    starting_time = time.perf_counter()

    # Create the Gurobi model
    model = gp.Model()

    # Set parameters
    model.setParam('OutputFlag', 1 if settings.output_info else 0)
    model.setParam('MIPGap', settings.mip_gap)

    if settings.time_limit is not None:
        model.setParam('TimeLimit', settings.time_limit)

   # DECISION VARIABLES
    U = model.addVars(I, vtype=gp.GRB.BINARY, name="U") # Binary variable to indicate whether item i is used
    X = model.addVars(I, lb=0, ub=settings.hall_width, vtype=GRB.CONTINUOUS, name="X") # X location of item i
    Y = model.addVars(I, lb=0, ub=settings.hall_height, vtype=GRB.CONTINUOUS, name="Y") # Y location of item i

    # Adding fixed objects
    for key, value in fixed_structs.items():
        x, y, w, h = value["x"], value["y"], value["width"], value["height"]

        U[key].lb = 1; U[key].ub = 1
        X[key].lb = x; X[key].ub = x
        Y[key].lb = y; Y[key].ub = y
        width[key] = w; height[key] = h

    # VARIABLES
    xw = model.addVars(I, lb=0, ub=max(width.values()), vtype=GRB.CONTINUOUS, name="xw") # width of item i based on orientation i chosen 
    yh = model.addVars(I, lb=0, ub=max(height.values()), vtype=GRB.CONTINUOUS, name="yh") # height of item i based on orientation i chosen
    
    for key, value in fixed_structs.items():
        w = value["width"]
        h = value["height"]

        xw[key].lb = w; xw[key].ub = w 
        yh[key].lb = h; yh[key].ub = h

    # Define the binary variables to indicate whether two items overlap
    l = model.addVars(I, I, vtype=GRB.BINARY, name="l") # lij = 1 if i is left of j, 0 otherwise 
    b = model.addVars(I, I, vtype=GRB.BINARY, name="b") # bij = 1 if i is below j, 0 otherwise

    # For distance
    if settings.of_type in distance_of_types:
        d_x = model.addVars(I, I, lb=0, ub=settings.hall_width, vtype=GRB.CONTINUOUS, name="d_x")
        d_y = model.addVars(I, I, lb=0, ub=settings.hall_height, vtype=GRB.CONTINUOUS, name="d_y")
        selected = model.addVars(I, I, vtype=GRB.BINARY, name="selected") # 1 if i and j are selected else 0
        z_dist = model.addVars(I, I, lb=0, ub=settings.hall_width+settings.hall_height, vtype=GRB.CONTINUOUS, name="z_dist")
            
    # OBJECTIVE FUNCTION
    if settings.of_type in ["relation_matrix", "relation_matrix_max_stands"]:
        if settings.number_of_configs == 1:
            model.setObjective((gp.quicksum((priority[i.split("_")[0]] ** alpha * preference[i.split("_")[0], j.split("_")[0]] * z_dist[i, j]) 
                                            for (i, j) in I_smaller_J if (i.split("_")[0], 
                                                                        j.split("_")[0]) in preference.keys()) + 
                                gp.quicksum((priority[i.split("_")[0]] ** alpha * preference[i.split("_")[0], j.split("_")[0]] * z_dist[j, i]) 
                                            for (i, j) in I_bigger_J if (i.split("_")[0], 
                                                                        j.split("_")[0]) in preference.keys())), 
                                        gp.GRB.MINIMIZE)
        
        else:
            model.setObjective((gp.quicksum((priority[i.split("_")[0]] ** alpha * preference[i.split("_")[0], j.split("_")[0]] * (settings.hall_width + settings.hall_height - z_dist[i, j])) 
                                        for (i, j) in I_smaller_J if (i.split("_")[0], 
                                                                      j.split("_")[0]) in preference.keys()) + 
                            gp.quicksum((priority[i.split("_")[0]] ** alpha * preference[i.split("_")[0], j.split("_")[0]] * (settings.hall_width + settings.hall_height - z_dist[j, i])) 
                                        for (i, j) in I_bigger_J if (i.split("_")[0], 
                                                                      j.split("_")[0]) in preference.keys())), 
                                    gp.GRB.MAXIMIZE)
        
    elif settings.of_type == "relation_matrix_big_m":
        M_0 = 100000
        number_of_stands = len(list(colors.keys()))
        model.setObjective((gp.quicksum((priority[i.split("_")[0]] ** alpha * preference[i.split("_")[0], j.split("_")[0]] * z_dist[i, j]) 
                                        for (i, j) in I_smaller_J if (i.split("_")[0], 
                                                                      j.split("_")[0]) in preference.keys()) + 
                            gp.quicksum((priority[i.split("_")[0]] ** alpha * preference[i.split("_")[0], j.split("_")[0]] * z_dist[j, i]) 
                                        for (i, j) in I_bigger_J if (i.split("_")[0], 
                                                                      j.split("_")[0]) in preference.keys())
                            + M_0 * (number_of_stands - gp.quicksum(U[i] for i in I))), 
                                    gp.GRB.MINIMIZE)
        
    elif settings.of_type == "max_number_of_stands":
        model.setObjective(gp.quicksum(U[i] for i in I), gp.GRB.MAXIMIZE)
        
    elif settings.of_type == "com_z_dist":
        model.setObjective(gp.quicksum(z_dist[i, "fixed_ground_truth"] for i in I
                                    if not i.startswith("fixed")), gp.GRB.MINIMIZE)

    elif settings.of_type == "com_sum_x_y":
        model.setObjective(gp.quicksum((X[i] - settings.p_com[0]) + (Y[i] - settings.p_com[1]) for i in I
                                    if not i.startswith("fixed")), gp.GRB.MINIMIZE)  
    else:
        raise ValueError("Invalid objective function type")

    # CONSTRAINTS 
    if settings.of_type in ["max_number_of_stands", "relation_matrix_max_stands"]:
        model.addConstrs(gp.quicksum(U[i] for i in I if i.split("_")[0] == str(u)) <= 1 
                                            for u in unique_stand_ids)
        
    else:
        model.addConstrs(gp.quicksum(U[i] for i in I if i.split("_")[0] == str(u)) == 1 
                                        for u in unique_stand_ids)
            
    # Ensures that two items do not overlap
    # If item i and item j overlap, then the overlap[i,j] binary variable must be equal to 1
    for i in I:
        configI = i.split("_")[1]
        openSidesI = (open_sides[configI] 
                  if configI in open_sides.keys()
                  else fixed_structs[i]["open_sides"])
        
        if not i.startswith("fixed"):
            if 1 in openSidesI:
                X[i].lb = g

            if 2 in openSidesI:
                Y[i].lb = g

            model.addConstr(xw[i] == width[i] * U[i])
            model.addConstr(yh[i] == height[i] * U[i])

            if settings.number_of_configs > 1:
                if 3 in openSidesI:
                    model.addConstr(X[i] + xw[i] <= (settings.hall_width - g))
                    
                else:
                    model.addConstr(X[i] + xw[i] <= settings.hall_width)

                if 4 in openSidesI:
                    model.addConstr(Y[i] + yh[i] <= (settings.hall_height - g))
                    
                else:
                    model.addConstr(Y[i] + yh[i] <= settings.hall_height)

            else:
                if 3 in openSidesI:
                    model.addConstr(X[i] + xw[i] <= (settings.hall_width - g) * U[i])
                
                else:
                    model.addConstr(X[i] + xw[i] <= settings.hall_width * U[i])

                if 4 in openSidesI:
                    model.addConstr(Y[i] + yh[i] <= (settings.hall_height - g) * U[i])
                    
                else:
                    model.addConstr(Y[i] + yh[i] <= settings.hall_height * U[i])

        for j in I:
            configJ = j.split("_")[1]
            openSidesJ = (open_sides[configJ] 
                if configJ in open_sides.keys() 
                else fixed_structs[j]["open_sides"])
            
            if check_inequality(i, j, fixed_structs):
                if 3 in openSidesI or 1 in openSidesJ:
                    model.addConstr(X[i] + xw[i] - X[j] + g * l[i, j] <= settings.hall_width * (1 - l[i, j]))

                else:
                    model.addConstr(X[i] + xw[i] - X[j] <= settings.hall_width * (1 - l[i, j])) 
                    
                if 4 in openSidesI or 2 in openSidesJ:
                    model.addConstr(Y[i] + yh[i] - Y[j] + g * b[i, j] <= settings.hall_height * (1 - b[i, j]))

                else:
                    model.addConstr(Y[i] + yh[i] - Y[j] <= settings.hall_height * (1 - b[i, j])) 
                
                model.addConstr(l[i,j] + l[j,i] + b[i,j] + b[j,i] >= 1)

                if ((i,j) in I_smaller_J 
                    and settings.of_type in distance_of_types): 
                        model.addConstr(d_x[i,j] >= X[i] - X[j] + (xw[i] - xw[j])/2)
                        model.addConstr(d_x[i,j] >= X[j] - X[i] + (xw[j] - xw[i])/2) 
                        
                        model.addConstr(d_y[i,j] >= Y[i] - Y[j] + (yh[i] - yh[j])/2)
                        model.addConstr(d_y[i,j] >= Y[j] - Y[i] + (yh[j] - yh[i])/2)

    # Use selected binary to pull down z_dist
    # If selected = 0, z_dist = 0
    # If selected = 1, z_dist = d_x + d_y 
    # Use selected binary to pull down z_dist
    # If selected = 0, z_dist = 0
    # If selected = 1, z_dist = d_x + d_y 
    if settings.of_type in distance_of_types:
        model.addConstrs(selected[i, j] + 1 >= U[i] + U[j] 
                        for (i, j) in I_smaller_J)
        
        model.addConstrs(selected[i, j] <= U[i] 
                        for (i, j) in I_smaller_J)
        
        model.addConstrs(selected[i, j] <= U[j] 
                        for (i, j) in I_smaller_J)

        model.addConstrs(z_dist[i, j] >= (settings.hall_width + settings.hall_height) * (1 - selected[i, j])
                        for (i, j) in I_smaller_J)

        model.addConstrs(z_dist[i, j] >= d_x[i, j] + d_y[i, j]
                        for (i, j) in I_smaller_J)

    # OPTIMIZE
    model.optimize()

    # COMPUTE COMPUTING TIME
    computing_time = time.perf_counter() - starting_time

    # Status checking
    status = model.Status
    if status in (GRB.OPTIMAL, GRB.TIME_LIMIT):
        print(f"Optimization was successful. The optimal objective is {model.ObjVal:.2f}.")
        save_results(mip_gap=model.MIPGap, 
                     obj_val=model.ObjVal, 
                     computing_time=computing_time, 
                     time_limit=settings.time_limit)
        
    elif status in (GRB.INF_OR_UNBD, GRB.INFEASIBLE, GRB.UNBOUNDED):
        print("The model cannot be solved because it is infeasible or "
              "unbounded")
        sys.exit(1)

    else:
        print(f"Optimization was stopped with status {status}.")
        sys.exit(1)

    # GET VARIABLES AND SOLUTION
    used_objects = [i for i in I if U[i].X == 1]
    used_stands = [stand for stand in used_objects 
                   if not stand.startswith('fixed')
                   or stand.startswith("fixed_stand")]
    
    ofv = model.ObjVal

    if settings.of_type == "relation_matrix_big_m" or settings.of_type == "max_number_of_stands":
        used_stand_ids = [stand.split('_')[0] for stand in used_objects 
                          if not stand.startswith('fixed')]
        print(f"Unused stands: {set(used_stand_ids) - set(unique_stand_ids)}")

    # positions and dimensions
    x_values = {(stand if not stand.startswith('fixed') 
                 else stand.removeprefix('fixed_stand_')): X[stand].X 
                for stand in used_stands}
    
    y_values = {(stand if not stand.startswith('fixed') 
                 else stand.removeprefix('fixed_stand_')): Y[stand].X 
                for stand in used_stands}

    w_values = {(stand if not stand.startswith('fixed') 
                 else stand.removeprefix('fixed_stand_')): width[stand] 
                for stand in used_stands}
    
    h_values = {(stand if not stand.startswith('fixed') 
                 else stand.removeprefix('fixed_stand_')): height[stand] 
                for stand in used_stands}
    
    placedStandCoordinates = namedtuple("placedStandCoordinates", ["x", "y", "w", "h"])
    placed_stand_coordinates = placedStandCoordinates(x=x_values, 
                                                      y=y_values, 
                                                      w=w_values, 
                                                      h=h_values)

    if settings.plot_solution:
        plot_items(placed_stand_coordinates=placed_stand_coordinates,
                colors=colors,
                hall_width=settings.hall_width,
                hall_height=settings.hall_height)

    # Remove stands from fixed_structs
    fixed_structs = {key: value for key, value in fixed_structs.items() 
                     if key not in used_stands}

    ReturnValues = namedtuple('SolveModel', ['ofv', 
                                            'placed_stand_coordinates', 
                                            'colors', 
                                            'hw', 
                                            'hh', 
                                            'fixed_structs', 
                                            'model','X','Y','yh','xw','U','l','b'])

    solve_model_return = ReturnValues(ofv, 
                                      placed_stand_coordinates, 
                                      colors, 
                                      settings.hall_width, 
                                      settings.hall_height, 
                                      fixed_structs, 
                                      model, X, Y, yh, xw, U, l, b)
    
    return solve_model_return


def two_phase_opt(settings: Settings,
                stand_types: dict = None,
                pref_mat: dict = None,
                priority: dict = None) -> namedtuple:
    # Load data
    stand_data = pd.read_excel(settings.data_path)

    # Calculate area
    stand_data["area"] = stand_data["width"] * stand_data["height"]

    # Drop unnecessary columns
    if "Continuous_w" in stand_data.columns:
        stand_data.drop(columns=['Continuous_w', 'Continuous_h'], inplace=True)

    # Filter big stands
    big_stands = stand_data[stand_data["area"] > 50]
    small_stands = stand_data[stand_data["area"] <= 50]

    # Initialize variables
    # PHASE 1
    phase1_return = solve_model(stand_data=big_stands,
                                settings=settings,
                                stand_types=stand_types,
                                pref_mat=pref_mat,
                                priority=priority,
                                fixed_structs=settings.fixed_structs)

    # PHASE 2
    settings.of_type = "max_number_of_stands"
    phase2_return = solve_model(stand_data=small_stands,
                                placed_stand_coordinates=phase1_return.placed_stand_coordinates,
                                colors=phase1_return.colors,
                                settings=settings,
                                fixed_structs=phase1_return.fixed_structs)
        
    return phase2_return


def iterative_approach():
    '''
    1. initialize variables
    2. two_phase_opt with relation_matrix for both phases (use two_phase_opt for this)
    3. fix stands which fit in
    4. while (ofv gets better OR number of used stands increases):
        1. move_closer() with com objective function (adapt solve_model for this)

        2. try:
            add_smaller_stands() with relation_matrix (use solve_model for this)

         except doesnt work:
             add_smaller_stands() with max_number_of_stands (use solve_model for this)

        3. fix stands which fit in

        goto 4.1
    end
    '''
    pass


def move_closer():
    '''
    -> Fix yh, xw, U[i] (those variables don't need to be restricted); l and b (those restrictions gotta be kept)
    -> Don't fix x and y coordinates of stands (such that they can move closer to each other)
    -> Don't put in any new stands
    -> Use com objective function either using the pom or distances between stands
    -> Adjuste solve_model to fit the problem
    '''
    pass


def all_in_one(stand_data: pd.DataFrame,
              hw: int, 
              hh: int,
              output_info: bool = False,
              multiple_solutions: int = None,
              time_limit: int = None,
              plot_solution: bool = True,
              mip_gap: float = 1e-4,
              p_com: tuple[int] = (0, 0),
              of_type: str = "relation_matrix",
              percentage_dist: float = 0.005,
              percentage_close: float = 0.01,
              number_of_configs: int = 1,
              fixed_structs: dict = {}) -> tuple[list] | tuple[list[list]]:
    '''
    Solves the model using only one phase, meaning it takes the whole data 
    and then optimizes the given problem.

    Parameters
    ----------
    stand_data : pd.DataFrame
        Input data
    hall_width : int
        Width of the hall
    hall_height : int
        Height of the hall
    output_info : bool
        Output information
    multiple_solutions : int
        Number of multiple solutions
    time_limit : int
        Time limit in seconds
    mip_gap : float
        MIP gap
    plot_solution : bool
        Plot solution
    of_type : str
        Type of output format

    Returns
    -------
    If multiple_solutions is None:
        ofv, x_values, y_values, w_values, h_values, colors, hall_width, hall_height

    If multiple_solutions is not None:
    tuple[list]
        ofv, x_values, y_values, w_values, h_values, colors, hall_width, hall_height
    '''
    stand_data["area"] = stand_data["width"] * stand_data["height"]

    return solve_model(stand_data=stand_data,
                       hw=hw,
                       hh=hh,
                       output_info=output_info,
                       multiple_solutions=multiple_solutions,
                       time_limit=time_limit,
                       mip_gap=mip_gap,
                       plot_solution=plot_solution,
                       of_type=of_type,
                       p_com=p_com,
                       percentage_dist=percentage_dist,
                       percentage_close=percentage_close,
                       number_of_configs=number_of_configs,
                       fixed_structs=fixed_structs)


def plot_items(placed_stand_coordinates: namedtuple, 
               colors: list,
               hall_width: int,
               hall_height: int) -> None:
    '''
    Function to plot the solution of the model as a sketch of the map of the hall.

    Parameters
    ----------
    placed_stand_coordinates : namedtuple
        Named tuple containing the coordinates of the stands
    colors : list
        List of colors
    hall_width : int
        Width of the hall
    hall_height : int
        Height of the hall

    Returns
    -------
    None
    '''
    # Initiate the figure and subplot
    fig = plt.figure()
    ax = fig.add_subplot(111)

    # Plot the items
    for i in placed_stand_coordinates.x.keys():
        stand_number = i.split("_")[0] # <number>_<type> -> 0

        rect = plt.Rectangle((placed_stand_coordinates.x[i], placed_stand_coordinates.y[i]), 
                            placed_stand_coordinates.w[i], 
                            placed_stand_coordinates.h[i], 
                            edgecolor='black', 
                            facecolor=colors[stand_number])
        ax.add_patch(rect)
        
        # Add text inside the rectangle
        ax.text(placed_stand_coordinates.x[i] + placed_stand_coordinates.w[i] / 2, 
                placed_stand_coordinates.y[i] + placed_stand_coordinates.h[i] / 2, 
                stand_number, color='white', 
                fontsize=8, ha='center', 
                va='center',
                fontweight='bold')

    # Set the limits of the plot as the size of the hall
    plt.xlim([0, hall_width])
    plt.ylim([0, hall_height])
    fig.canvas.manager.set_window_title("Standanordnung")

    # Set the aspect ratio
    plt.gca().set_aspect('equal', adjustable='box')

    print('Rot: Reihenstand (1 freie Seite)', 
           'Orange: Eckstand (2 freie Seite)', 
           'Grün: Kopfstand (3 freie Seite)', 
           'Blau: Blockstand (4 freie Seite)', sep="\n")
    
    # Show the plot
    plt.show()


def save_results(mip_gap: float, 
                 obj_val: float, 
                 computing_time: float, 
                 time_limit: int) -> None:
    results_directory = '../results/'
    os.makedirs(results_directory, exist_ok=True)
    # Create a dictionary with all results
    if obj_val == math.inf:
        obj_val = math.inf

    else:
        obj_val = round(obj_val,2)

    if mip_gap == math.inf:
        mip_gap = math.inf
    
    else:
        mip_gap = round(mip_gap)

    results = {
        'time_in_s': round(computing_time, 2),
        'ofv': obj_val,
        'mip_gap': mip_gap,
        'time_limit': time_limit}

    # Use the DictWriter to write the result dict to a csv file
    with open(f'../results/{time.strftime("%Y%m%d-%H%M%S")}.csv', 'w', newline='') as f:
        # Use the ';' as a delimiter and use the keys of the dict as column names
        w = csv.DictWriter(f, fieldnames=results.keys(), delimiter=';')
        w.writeheader()  # Write the header row
        w.writerow(results)  # Write the result row
        f.close() 


def determine_fontsize(x_value: int, 
                       y_value: int) -> int:
    small = 5
    medium = 7
    large = 8
    magnitude = max(abs(x_value), abs(y_value))
    return small if magnitude < 10 else (medium if magnitude < 15 else large)



if __name__ == '__main__':
    # Every fixed_structure has to start with fixed and should also have check False
    fixed_structs = {
        # "fixed_aisle1":{
        #     "x": 0,
        #     "y": hall_height//2,
        #     "width": hw,
        #     "height": 4  # becomes 450 in cm representation
        #     "check": False,
        #     "open_sides": []
        # },
    }

    # Define the settings
    settings = Settings(data_path="data/halls/hall_4.xlsx",
                        time_limit=50,
                        number_of_configs=1,
                        fixed_structs=fixed_structs)

    phase2_return = two_phase_opt(settings=settings)
    
    # print(phase2_return.fixed_structs)
    # print(phase2_return.placed_stand_coordinates)
    