import gurobipy as gp
from gurobipy import GRB
import pandas as pd
import matplotlib.pyplot as plt
import sys
import random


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
        if i.removeprefix("fixed_") in fixed and j.removeprefix("fixed_") in fixed:
            return False
        
        if i.removeprefix("fixed_") in fixed:
            return fixed[i.removeprefix("fixed_")]["check"]
        return fixed[j.removeprefix("fixed_")]["check"]
    

def derive_params(stand_data: pd.DataFrame, 
                  pref_mat: dict = None,
                  priority: dict = None,
                  stand_types: str = None,
                  number_of_configs: int = 1,
                  percentage_dist: float = 0.005,
                  percentage_close: float = 0.02) -> tuple[dict, pd.DataFrame]:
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

    print("Preference Matrix: ", 
          pref_mat, 
          "Priority Matrix: ", 
          priority, sep="\n")
    
    return width, height, colors, pref_mat, priority, open_sides


# To be defined
# Should handle every type of
# model function needed
# I reckon it's the cleanest way but yet has to be implemented
def solve(stand_data: pd.DataFrame, 
                             hw: int, 
                             hh: int,
                             output_info: bool = False,
                             fixed_structs: dict = {},
                             time_limit: int = None,
                             mip_gap: float = 1e-4,
                             plot_solution: bool = True,
                             of_type: str = "relation_matrix",
                             p_com: tuple[int] = (0, 0),
                             percentage_dist: float = 0.005,
                             percentage_close: float = 0.01,
                             number_of_configs: int = 1,
                             stand_types: dict = None,
                             pref_mat: dict = None,
                             priority: dict = None) -> tuple[list] | tuple[list[list]]:
    '''
    Function used to solve the bin packing problem.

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
        Plot the solution
    of_type : str
        Type of objective function to be used
    p_com : tuple[int]
        Coordinates of the center of mass of the hall

    Returns
    -------
    If collect_multiple_solutions is False
    tuple
        ofv, x_values, y_values, w_values, h_values, colors, W, H

    If collect_multiple_solutions is True
    tuple[tuple]
        ofv, x_values, y_values, w_values, h_values, colors, W, H
    
    '''
    # Derive Params from stand_data
    # preference dict and significance rating per stand needed
    # s_i and p_ij
    width, height, colors, preference, priority, open_sides = derive_params(stand_data=stand_data, 
                                                                            percentage_dist=percentage_dist, 
                                                                            percentage_close=percentage_close,
                                                                            number_of_configs=number_of_configs,
                                                                            pref_mat=pref_mat,
                                                                            stand_types=stand_types)

    # Parameters
    alpha = 1
    g = 3
    distance_of_types = ["relation_matrix", "relation_matrix_big_m", "com_z_dist"]

    # Set of all stands; double the size of the stands because it also
    # Contains rotated stands
    unique_stand_ids = list(colors.keys())
    I = list(width.keys())

    # For distance
    I_smaller_J = [(i, j) for i in I for j in I if 
                   not (i.startswith("fixed") or j.startswith("fixed")) 
                   and int(i.split("_")[0]) < int(j.split("_")[0])]
    
    I_bigger_J = [(i, j) for i in I for j in I if 
                  not (i.startswith("fixed") or j.startswith("fixed")) 
                  and int(i.split("_")[0]) > int(j.split("_")[0])]

    if "ground_truth" not in fixed_structs.keys():
        fixed_structs["ground_truth"] = {
            "x": p_com[0],
            "y": p_com[1],
            "width": 0,
            "height": 0,
            "check": False, # Whether it has to be checked for open sides
            "open_sides": [] # Which sides should be open 
        }

    I.extend([f"fixed_{key}" for key in fixed_structs.keys()])

    # Create the Gurobi model
    model = gp.Model()

    # Set parameters
    model.setParam('OutputFlag', 1 if output_info else 0)
    model.setParam('MIPGap', mip_gap)

    if time_limit is not None:
        model.setParam('TimeLimit', time_limit)

    # DECISION VARIABLES
    U = model.addVars(I, vtype=gp.GRB.BINARY, name="U") # Binary variable to indicate whether item i is used
    X = model.addVars(I, lb=0, ub=hw, vtype=GRB.CONTINUOUS, name="X") # X location of item i
    Y = model.addVars(I, lb=0, ub=hh, vtype=GRB.CONTINUOUS, name="Y") # Y location of item i

    # Adding fixed objects
    for key, value in fixed_structs.items():
        x, y, w, h = value["x"], value["y"], value["width"], value["height"]

        U[f"fixed_{key}"].lb = 1; U[f"fixed_{key}"].ub = 1
        X[f"fixed_{key}"].lb = x; X[f"fixed_{key}"].ub = x
        Y[f"fixed_{key}"].lb = y; Y[f"fixed_{key}"].ub = y
        width[f"fixed_{key}"] = w; height[f"fixed_{key}"] = h

    # VARIABLES
    xw = model.addVars(I, lb=0, vtype=GRB.INTEGER, name="xw") # width of item i based on orientation i chosen 
    yh = model.addVars(I, lb=0, vtype=GRB.INTEGER, name="yh") # height of item i based on orientation i chosen
    
    # Define the binary variables to indicate whether two items overlap
    l = model.addVars(I, I, vtype=GRB.BINARY, name="l") # lij = 1 if i is left of j, 0 otherwise 
    b = model.addVars(I, I, vtype=GRB.BINARY, name="b") # bij = 1 if i is below j, 0 otherwise
    
    if of_type in distance_of_types:
        d_x = model.addVars(I_smaller_J, lb=0, ub=hw, vtype=GRB.CONTINUOUS, name="d_x")
        d_y = model.addVars(I_smaller_J, lb=0, ub=hh, vtype=GRB.CONTINUOUS, name="d_y")
        selected = model.addVars(I_smaller_J, vtype=GRB.BINARY, name="selected") # 1 if i and j are selected else 0
        z_dist = model.addVars(I_smaller_J, lb=0, ub=hw+hh, vtype=GRB.CONTINUOUS, name="z_dist")
            
    # OBJECTIVE FUNCTION
    if of_type in ["relation_matrix", "relation_matrix_max_stands"]:
        if number_of_configs == 1:
            model.setObjective((gp.quicksum((priority[i.split("_")[0]] ** alpha * preference[i.split("_")[0], j.split("_")[0]] * z_dist[i, j]) 
                                            for (i, j) in I_smaller_J if (i.split("_")[0], 
                                                                        j.split("_")[0]) in preference.keys()) + 
                                gp.quicksum((priority[i.split("_")[0]] ** alpha * preference[i.split("_")[0], j.split("_")[0]] * z_dist[j, i]) 
                                            for (i, j) in I_bigger_J if (i.split("_")[0], 
                                                                        j.split("_")[0]) in preference.keys())), 
                                        gp.GRB.MINIMIZE)
        
        else:
            model.setObjective((gp.quicksum((priority[i.split("_")[0]] ** alpha * preference[i.split("_")[0], j.split("_")[0]] * (hw + hh - z_dist[i, j])) 
                                        for (i, j) in I_smaller_J if (i.split("_")[0], 
                                                                      j.split("_")[0]) in preference.keys()) + 
                            gp.quicksum((priority[i.split("_")[0]] ** alpha * preference[i.split("_")[0], j.split("_")[0]] * (hw + hh - z_dist[j, i])) 
                                        for (i, j) in I_bigger_J if (i.split("_")[0], 
                                                                      j.split("_")[0]) in preference.keys())), 
                                    gp.GRB.MAXIMIZE)
        
    elif of_type == "relation_matrix_big_m":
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
        
    elif of_type == "max_number_of_stands":
        model.setObjective(gp.quicksum(U[i] for i in I), gp.GRB.MAXIMIZE)
        
    elif of_type == "com_z_dist":
        model.setObjective(gp.quicksum(z_dist[i, "fixed_ground_truth"] for i in I
                                    if not i.startswith("fixed")), gp.GRB.MINIMIZE)

    elif of_type == "com_sum_x_y":
        model.setObjective(gp.quicksum((X[i] - p_com[0]) + (Y[i] - p_com[1]) for i in I
                                    if not i.startswith("fixed")), gp.GRB.MINIMIZE)  
    else:
        raise ValueError("Invalid objective function type")

    # CONSTRAINTS 
    if of_type in ["max_number_of_stands", "relation_matrix_max_stands"]:
        model.addConstrs(gp.quicksum(U[i] for i in I if i.split("_")[0] == str(u)) <= 1 
                                            for u in unique_stand_ids)
        
    else:
        model.addConstrs(gp.quicksum(U[i] for i in I if i.split("_")[0] == str(u)) == 1 
                                        for u in unique_stand_ids)
            
    # Ensures that two items do not overlap
    # If item i and item j overlap, then the overlap[i,j] binary variable must be equal to 1
    for i in I:
        free_I = (open_sides[i.split("_")[1]] 
                  if i.split("_")[1] in open_sides.keys()
                  else fixed_structs[i.removeprefix("fixed_")]["open_sides"])

        if 1 in free_I:
            X[i].lb = g

        if 2 in free_I:
            Y[i].lb = g

        model.addConstr(xw[i] == width[i] * U[i])
        model.addConstr(yh[i] == height[i] * U[i])

        if number_of_configs > 1:
            if 3 in free_I:
                model.addConstr(X[i] + xw[i] <= (hw - g))
                
            else:
                model.addConstr(X[i] + xw[i] <= hw)

            if 4 in free_I:
                model.addConstr(Y[i] + yh[i] <= (hh - g))
                
            else:
                model.addConstr(Y[i] + yh[i] <= hh)

        else:
            if 3 in free_I:
                model.addConstr(X[i] + xw[i] <= (hw - g) * U[i])
            
            else:
                model.addConstr(X[i] + xw[i] <= hw * U[i])

            if 4 in free_I:
                model.addConstr(Y[i] + yh[i] <= (hh - g) * U[i])
                
            else:
                model.addConstr(Y[i] + yh[i] <= hh * U[i])

        for j in I:
            free_J = (open_sides[j.split("_")[1]] 
                if j.split("_")[1] in open_sides.keys() 
                else fixed_structs[j.removeprefix("fixed_")]["open_sides"])
            
            if check_inequality(i, j, fixed_structs):
                if 3 in free_I or 1 in free_J:
                    model.addConstr(X[i] + xw[i] - X[j] + g * l[i, j] <= hw * (1 - l[i, j]))

                else:
                    model.addConstr(X[i] + xw[i] - X[j] <= hw * (1 - l[i, j])) 
                    
                if 4 in free_I or 2 in free_J:
                    model.addConstr(Y[i] + yh[i] - Y[j] + g * b[i, j] <= hh * (1 - b[i, j]))

                else:
                    model.addConstr(Y[i] + yh[i] - Y[j] <= hh * (1 - b[i, j])) 
                
                model.addConstr(l[i,j] + l[j,i] + b[i,j] + b[j,i] >= 1)

            if ((i,j) in I_smaller_J 
                and of_type in distance_of_types): 
                    model.addConstr(d_x[i,j] >= X[i] - X[j] + (xw[i] - xw[j])/2)
                    model.addConstr(d_x[i,j] >= X[j] - X[i] + (xw[j] - xw[i])/2) 
                    
                    model.addConstr(d_y[i,j] >= Y[i] - Y[j] + (yh[i] - yh[j])/2)
                    model.addConstr(d_y[i,j] >= Y[j] - Y[i] + (yh[j] - yh[i])/2)         

    # Use selected binary to pull down z_dist
    # If selected = 0, z_dist = 0
    # If selected = 1, z_dist = d_x + d_y 
    if of_type in distance_of_types:
        model.addConstrs(selected[i, j] + 1 >= U[i] + U[j] 
                        for (i, j) in I_smaller_J)
        
        model.addConstrs(selected[i, j] <= U[i] 
                        for (i, j) in I_smaller_J)
        
        model.addConstrs(selected[i, j] <= U[j] 
                        for (i, j) in I_smaller_J)

        model.addConstrs(z_dist[i, j] >= (hw + hh) * (1 - selected[i, j])
                        for (i, j) in I_smaller_J)

        model.addConstrs(z_dist[i, j] >= d_x[i, j] + d_y[i, j]
                        for (i, j) in I_smaller_J)
    # OPTIMIZE
    model.optimize()

    # Status checking
    status = model.Status
    if status in (GRB.INF_OR_UNBD, GRB.INFEASIBLE, GRB.UNBOUNDED):
        print("The model cannot be solved because it is infeasible or "
              "unbounded")
        sys.exit(1)

    if status not in (GRB.OPTIMAL, GRB.TIME_LIMIT):
        print(f"Optimization was stopped with status {status}.")
        sys.exit(1)

    else:
        print(f"Optimization was successful. The optimal objective is {model.ObjVal:.2f}.")
        
    # GET VARIABLES AND SOLUTION
    used_stands = [i for i in I if U[i].X == 1]
    ofv = model.ObjVal

    if of_type == "relation_matrix_big_m" or of_type == "max_number_of_stands":
        print(f"""Unused stands: {set(list(colors.keys())) - 
                                set([int(stand.split('_')[0]) 
                                    for stand in used_stands 
                                    if not stand.startswith('fixed_aisle')])}""")

    # positions and dimensions
    x_values = {stand: X[stand].X 
                for stand in used_stands if not stand.startswith("fixed")}
    
    y_values = {stand: Y[stand].X 
                for stand in used_stands if not stand.startswith("fixed")}
    
    w_values = {stand: width[stand] 
                for stand in used_stands if not stand.startswith("fixed")}
    
    h_values = {stand: height[stand] 
                for stand in used_stands if not stand.startswith("fixed")}

    if plot_solution:
        plot_items(x_values=x_values,
                y_values=y_values,
                w_values=w_values,
                h_values=h_values,
                colors=colors,
                hall_width=hw,
                hall_height=hh)
    
    return ofv, x_values, y_values, w_values, h_values, colors, hw, hh, fixed_structs


def solve_model_phase1(stand_data: pd.DataFrame, 
                             hw: int, 
                             hh: int,
                             output_info: bool = False,
                             fixed_structs: dict = {},
                             time_limit: int = None,
                             mip_gap: float = 1e-4,
                             plot_solution: bool = True,
                             of_type: str = "relation_matrix",
                             p_com: tuple[int] = (0, 0),
                             percentage_dist: float = 0.005,
                             percentage_close: float = 0.01,
                             number_of_configs: int = 1,
                             stand_types: dict = None,
                             pref_mat: dict = None,
                             priority: dict = None) -> tuple[list] | tuple[list[list]]:
    '''
    Function used to solve the bin packing problem.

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
        Plot the solution
    of_type : str
        Type of objective function to be used
    p_com : tuple[int]
        Coordinates of the center of mass of the hall

    Returns
    -------
    If collect_multiple_solutions is False
    tuple
        ofv, x_values, y_values, w_values, h_values, colors, W, H

    If collect_multiple_solutions is True
    tuple[tuple]
        ofv, x_values, y_values, w_values, h_values, colors, W, H
    
    '''
    # Derive Params from stand_data
    # preference dict and significance rating per stand needed
    # s_i and p_ij
    width, height, colors, preference, priority, open_sides = derive_params(stand_data=stand_data, 
                                                                            percentage_dist=percentage_dist, 
                                                                            percentage_close=percentage_close,
                                                                            number_of_configs=number_of_configs,
                                                                            pref_mat=pref_mat,
                                                                            stand_types=stand_types)

    # Parameters
    alpha = 1
    g = 3
    distance_of_types = ["relation_matrix", "relation_matrix_big_m", "com_z_dist"]

    unique_stand_ids = list(colors.keys())
    I = list(width.keys())

    # For distance
    I_smaller_J = [(i, j) for i in I for j in I if 
                   not (i.startswith("fixed") or j.startswith("fixed")) 
                   and int(i.split("_")[0]) < int(j.split("_")[0])]
    
    I_bigger_J = [(i, j) for i in I for j in I if 
                  not (i.startswith("fixed") or j.startswith("fixed")) 
                  and int(i.split("_")[0]) > int(j.split("_")[0])]

    if "ground_truth" not in fixed_structs.keys():
        fixed_structs["fixed_ground_truth"] = {
            "x": p_com[0],
            "y": p_com[1],
            "width": 0,
            "height": 0,
            "check": False, # Whether it has to be checked for open sides
            "open_sides": [] # Which sides should be open 
        }

    I.extend([key for key in fixed_structs.keys()])

    # Create the Gurobi model
    model = gp.Model()

    # Set parameters
    model.setParam('OutputFlag', 1 if output_info else 0)
    model.setParam('MIPGap', mip_gap)

    if time_limit is not None:
        model.setParam('TimeLimit', time_limit)

    # DECISION VARIABLES
    U = model.addVars(I, vtype=gp.GRB.BINARY, name="U") # Binary variable to indicate whether item i is used
    X = model.addVars(I, lb=0, ub=hw, vtype=GRB.CONTINUOUS, name="X") # X location of item i
    Y = model.addVars(I, lb=0, ub=hh, vtype=GRB.CONTINUOUS, name="Y") # Y location of item i

    # Adding fixed objects
    for key, value in fixed_structs.items():
        x, y, w, h = value["x"], value["y"], value["width"], value["height"]

        U[f"fixed_{key}"].lb = 1; U[f"fixed_{key}"].ub = 1
        X[f"fixed_{key}"].lb = x; X[f"fixed_{key}"].ub = x
        Y[f"fixed_{key}"].lb = y; Y[f"fixed_{key}"].ub = y
        width[f"fixed_{key}"] = w; height[f"fixed_{key}"] = h

    # VARIABLES
    xw = model.addVars(I, lb=0, vtype=GRB.INTEGER, name="xw") # width of item i based on orientation i chosen 
    yh = model.addVars(I, lb=0, vtype=GRB.INTEGER, name="yh") # height of item i based on orientation i chosen
    
    # Define the binary variables to indicate whether two items overlap
    l = model.addVars(I, I, vtype=GRB.BINARY, name="l") # lij = 1 if i is left of j, 0 otherwise 
    b = model.addVars(I, I, vtype=GRB.BINARY, name="b") # bij = 1 if i is below j, 0 otherwise
    
    if of_type in distance_of_types:
        d_x = model.addVars(I_smaller_J, lb=0, ub=hw, vtype=GRB.CONTINUOUS, name="d_x")
        d_y = model.addVars(I_smaller_J, lb=0, ub=hh, vtype=GRB.CONTINUOUS, name="d_y")
        selected = model.addVars(I_smaller_J, vtype=GRB.BINARY, name="selected") # 1 if i and j are selected else 0
        z_dist = model.addVars(I_smaller_J, lb=0, ub=hw+hh, vtype=GRB.CONTINUOUS, name="z_dist")
            
    # OBJECTIVE FUNCTION
    if of_type in ["relation_matrix", "relation_matrix_max_stands"]:
        if number_of_configs == 1:
            model.setObjective((gp.quicksum((priority[i.split("_")[0]] ** alpha * preference[i.split("_")[0], j.split("_")[0]] * z_dist[i, j]) 
                                            for (i, j) in I_smaller_J if (i.split("_")[0], 
                                                                        j.split("_")[0]) in preference.keys()) + 
                                gp.quicksum((priority[i.split("_")[0]] ** alpha * preference[i.split("_")[0], j.split("_")[0]] * z_dist[j, i]) 
                                            for (i, j) in I_bigger_J if (i.split("_")[0], 
                                                                        j.split("_")[0]) in preference.keys())), 
                                        gp.GRB.MINIMIZE)
        
        else:
            model.setObjective((gp.quicksum((priority[i.split("_")[0]] ** alpha * preference[i.split("_")[0], j.split("_")[0]] * (hw + hh - z_dist[i, j])) 
                                        for (i, j) in I_smaller_J if (i.split("_")[0], 
                                                                      j.split("_")[0]) in preference.keys()) + 
                            gp.quicksum((priority[i.split("_")[0]] ** alpha * preference[i.split("_")[0], j.split("_")[0]] * (hw + hh - z_dist[j, i])) 
                                        for (i, j) in I_bigger_J if (i.split("_")[0], 
                                                                      j.split("_")[0]) in preference.keys())), 
                                    gp.GRB.MAXIMIZE)
        
    elif of_type == "relation_matrix_big_m":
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
        
    elif of_type == "max_number_of_stands":
        model.setObjective(gp.quicksum(U[i] for i in I), gp.GRB.MAXIMIZE)
        
    elif of_type == "com_z_dist":
        model.setObjective(gp.quicksum(z_dist[i, "fixed_ground_truth"] for i in I
                                    if not i.startswith("fixed")), gp.GRB.MINIMIZE)

    elif of_type == "com_sum_x_y":
        model.setObjective(gp.quicksum((X[i] - p_com[0]) + (Y[i] - p_com[1]) for i in I
                                    if not i.startswith("fixed")), gp.GRB.MINIMIZE)  
    else:
        raise ValueError("Invalid objective function type")

    # CONSTRAINTS 
    if of_type in ["max_number_of_stands", "relation_matrix_max_stands"]:
        model.addConstrs(gp.quicksum(U[i] for i in I if i.split("_")[0] == str(u)) <= 1 
                                            for u in unique_stand_ids)
        
    else:
        model.addConstrs(gp.quicksum(U[i] for i in I if i.split("_")[0] == str(u)) == 1 
                                        for u in unique_stand_ids)
            
    # Ensures that two items do not overlap
    # If item i and item j overlap, then the overlap[i,j] binary variable must be equal to 1
    for i in I:
        free_I = (open_sides[i.split("_")[1]] 
                  if i.split("_")[1] in open_sides.keys()
                  else fixed_structs[i.removeprefix("fixed_")]["open_sides"])

        if 1 in free_I:
            X[i].lb = g

        if 2 in free_I:
            Y[i].lb = g

        model.addConstr(xw[i] == width[i] * U[i])
        model.addConstr(yh[i] == height[i] * U[i])

        if number_of_configs > 1:
            if 3 in free_I:
                model.addConstr(X[i] + xw[i] <= (hw - g))
                
            else:
                model.addConstr(X[i] + xw[i] <= hw)

            if 4 in free_I:
                model.addConstr(Y[i] + yh[i] <= (hh - g))
                
            else:
                model.addConstr(Y[i] + yh[i] <= hh)

        else:
            if 3 in free_I:
                model.addConstr(X[i] + xw[i] <= (hw - g) * U[i])
            
            else:
                model.addConstr(X[i] + xw[i] <= hw * U[i])

            if 4 in free_I:
                model.addConstr(Y[i] + yh[i] <= (hh - g) * U[i])
                
            else:
                model.addConstr(Y[i] + yh[i] <= hh * U[i])

        for j in I:
            free_J = (open_sides[j.split("_")[1]] 
                if j.split("_")[1] in open_sides.keys() 
                else fixed_structs[j.removeprefix("fixed_")]["open_sides"])
            
            if check_inequality(i, j, fixed_structs):
                if 3 in free_I or 1 in free_J:
                    model.addConstr(X[i] + xw[i] - X[j] + g * l[i, j] <= hw * (1 - l[i, j]))

                else:
                    model.addConstr(X[i] + xw[i] - X[j] <= hw * (1 - l[i, j])) 
                    
                if 4 in free_I or 2 in free_J:
                    model.addConstr(Y[i] + yh[i] - Y[j] + g * b[i, j] <= hh * (1 - b[i, j]))

                else:
                    model.addConstr(Y[i] + yh[i] - Y[j] <= hh * (1 - b[i, j])) 
                
                model.addConstr(l[i,j] + l[j,i] + b[i,j] + b[j,i] >= 1)

            if ((i,j) in I_smaller_J 
                and of_type in distance_of_types): 
                    model.addConstr(d_x[i,j] >= X[i] - X[j] + (xw[i] - xw[j])/2)
                    model.addConstr(d_x[i,j] >= X[j] - X[i] + (xw[j] - xw[i])/2) 
                    
                    model.addConstr(d_y[i,j] >= Y[i] - Y[j] + (yh[i] - yh[j])/2)
                    model.addConstr(d_y[i,j] >= Y[j] - Y[i] + (yh[j] - yh[i])/2)         

    # Use selected binary to pull down z_dist
    # If selected = 0, z_dist = 0
    # If selected = 1, z_dist = d_x + d_y 
    if of_type in distance_of_types:
        model.addConstrs(selected[i, j] + 1 >= U[i] + U[j] 
                        for (i, j) in I_smaller_J)
        
        model.addConstrs(selected[i, j] <= U[i] 
                        for (i, j) in I_smaller_J)
        
        model.addConstrs(selected[i, j] <= U[j] 
                        for (i, j) in I_smaller_J)

        model.addConstrs(z_dist[i, j] >= (hw + hh) * (1 - selected[i, j])
                        for (i, j) in I_smaller_J)

        model.addConstrs(z_dist[i, j] >= d_x[i, j] + d_y[i, j]
                        for (i, j) in I_smaller_J)
    # OPTIMIZE
    model.optimize()

    # Status checking
    status = model.Status
    if status in (GRB.INF_OR_UNBD, GRB.INFEASIBLE, GRB.UNBOUNDED):
        print("The model cannot be solved because it is infeasible or "
              "unbounded")
        sys.exit(1)

    if status not in (GRB.OPTIMAL, GRB.TIME_LIMIT):
        print(f"Optimization was stopped with status {status}.")
        sys.exit(1)

    else:
        print(f"Optimization was successful. The optimal objective is {model.ObjVal:.2f}.")
        
    # GET VARIABLES AND SOLUTION
    used_stands = [i for i in I if U[i].X == 1]
    ofv = model.ObjVal

    if of_type == "relation_matrix_big_m" or of_type == "max_number_of_stands":
        print(f"""Unused stands: {set(list(colors.keys())) - 
                                set([int(stand.split('_')[0]) 
                                    for stand in used_stands 
                                    if not stand.startswith('fixed_aisle')])}""")

    # positions and dimensions
    x_values = {stand: X[stand].X 
                for stand in used_stands if not stand.startswith("fixed")}
    
    y_values = {stand: Y[stand].X 
                for stand in used_stands if not stand.startswith("fixed")}
    
    w_values = {stand: width[stand] 
                for stand in used_stands if not stand.startswith("fixed")}
    
    h_values = {stand: height[stand] 
                for stand in used_stands if not stand.startswith("fixed")}

    if plot_solution:
        plot_items(x_values=x_values,
                y_values=y_values,
                w_values=w_values,
                h_values=h_values,
                colors=colors,
                hall_width=hw,
                hall_height=hh)
    
    return ofv, x_values, y_values, w_values, h_values, colors, hw, hh, fixed_structs


def solve_model_phase2(fixed_structs: dict,
                       x_fixed: dict,
                       y_fixed: dict,
                       w_fixed: dict,
                       h_fixed: dict, # x_values, y_values, w_values, h_values, colors
                       colors: dict,
                       stand_data,
                       hall_width, 
                       hall_height,
                       output_info: bool = False,
                       time_limit: int = None,
                       mip_gap: float = 1e-4,
                       plot_solution: bool = True,
                       of_type: str = "relation_matrix",
                       pref_mat: pd.DataFrame = None,
                       percentage_close: float = 0.01,
                       percentage_dist: float = 0.005,
                       number_of_configs: int = 1,
                       stand_types: dict = None,
                       p_com: tuple[int] = (0, 0),
                       priority: dict = None,
                       old_open_sides: dict = None)-> tuple[dict] | tuple[list[dict]]:
    '''
    Function used to solve the bin packing problem.

    Parameters
    ----------
    fixed : dict
        Dictionary of fixed stands and structs
    x_fixed : dict
        Dictionary of x values
    y_fixed : dict
        Dictionary of y values
    w_fixed : dict
        Dictionary of width values
    h_fixed : dict
        Dictionary of height values
    colors : dict
        Dictionary of colors
    small_stands : dict
        Dictionary of small stands
    hall_width : int
        Width of the hall
    hall_height : int
        Height of the hall
    output_info : bool
        Output information
    multiple_solutions : int
        Number of multiple solutions
    time_limit : int
        Time limit
    mip_gap : float
        MIP gap
    plot_solution : bool
        Plot solution
    of_type : str
        Type of output
    pref_mat : pd.DataFrame
        Preference matrix for every pair of stands
        -1: stand j is not preferred to stand i
        0: stand j is indifferent to stand i
        1: stand j is preferred to stand i
    percentage_close : float
        Percentage of the relationship matrix that should be set to 1
    percentage_dist : float
        Percentage of the relationship matrix that should be set to -1
    number_of_configs : int
        The number of configurations to derive per class (maximum is 8)
    stand_types : dict
        Dictionary of stand types

    Returns
    -------
    If collect_multiple_solutions is False
    tuple
        ofv, x_values, y_values, w_values, h_values, colors, W, H

    If collect_multiple_solutions is True
    tuple[tuple]
        ofv, x_values, y_values, w_values, h_values, colors, W, H
    
    '''
    # Derive Params from stand_data
    # preference dict and significance rating per stand needed
    # s_i and p_ij
    width, height, update_colors, preference, priority, open_sides = derive_params(stand_data=stand_data,
                                                                                   pref_mat=pref_mat,
                                                                                   priority=priority,
                                                                                   stand_types=stand_types,
                                                                                   number_of_configs=number_of_configs,
                                                                                   percentage_dist=percentage_dist,
                                                                                   percentage_close=percentage_close)
    if old_open_sides is not None:
        open_sides.update(old_open_sides)
        
    colors.update(update_colors)

    # Parameters
    alpha = 1
    g = 3
    distance_of_types = ["relation_matrix", "relation_matrix_big_m", "com_z_dist"]

    unique_stand_ids = list(colors.keys())
    I = list(width.keys())

    # If ground truth not defined add it to the fixed structs
    if "ground_truth" not in fixed_structs.keys():
        fixed_structs["fixed_ground_truth"] = {
            "x": p_com[0],
            "y": p_com[1],
            "width": 0,
            "height": 0,
            "check": False, # Whether it has to be checked for open sides
            "open_sides": [] # Which sides should be open 
        }

    # Add the stands from the previous iteration
    # to the fixed structs as so called fixed stands
    fixed_structs.update({
        f"fixed_{stand}": {
            "x": x_fixed[stand],
            "y": y_fixed[stand],
            "width": w_fixed[stand],
            "height": h_fixed[stand],
            "check": True,
            "open_sides": open_sides[stand.split("_")[1]],
        } for stand in x_fixed.keys()
    })

    # Extend I, the set of all objects with the fixed structs
    I.extend([key for key in fixed_structs.keys()])

    # Define I_smaller_J and I_bigger_J for distance calculation
    I_smaller_J = [(i, j) for i in I for j in I if 
                   not (i.startswith("fixed") or j.startswith("fixed")) 
                   and int(i.split("_")[0]) < int(j.split("_")[0])]
    
    I_bigger_J = [(i, j) for i in I for j in I if 
                  not (i.startswith("fixed") or j.startswith("fixed")) 
                  and int(i.split("_")[0]) > int(j.split("_")[0])]

    # Create the Gurobi model
    model = gp.Model()

    # Set parameters
    model.setParam('OutputFlag', 1 if output_info else 0)
    model.setParam('MIPGap', mip_gap)

    if time_limit is not None:
        model.setParam('TimeLimit', time_limit)

   # DECISION VARIABLES
    U = model.addVars(I, vtype=gp.GRB.BINARY, name="U") # Binary variable to indicate whether item i is used
    X = model.addVars(I, lb=0, ub=hall_width, vtype=GRB.CONTINUOUS, name="X") # X location of item i
    Y = model.addVars(I, lb=0, ub=hall_height, vtype=GRB.CONTINUOUS, name="Y") # Y location of item i

    # Adding fixed objects
    for key, value in fixed_structs.items():
        x, y, w, h = value["x"], value["y"], value["width"], value["height"]

        U[key].lb = 1; U[key].ub = 1
        X[key].lb = x; X[key].ub = x
        Y[key].lb = y; Y[key].ub = y
        width[key] = w; height[key] = h

    # VARIABLES
    xw = model.addVars(I, lb=0, ub=max(width.values()), vtype=GRB.INTEGER, name="xw") # width of item i based on orientation i chosen 
    yh = model.addVars(I, lb=0, ub=max(height.values()), vtype=GRB.INTEGER, name="yh") # height of item i based on orientation i chosen
    
    for key, value in fixed_structs.items():
        w = value["width"]
        h = value["height"]

        xw[key].lb = w; xw[key].ub = w 
        yh[key].lb = h; yh[key].ub = h

    # Define the binary variables to indicate whether two items overlap
    l = model.addVars(I, I, vtype=GRB.BINARY, name="l") # lij = 1 if i is left of j, 0 otherwise 
    b = model.addVars(I, I, vtype=GRB.BINARY, name="b") # bij = 1 if i is below j, 0 otherwise

    # For distance
    if of_type in distance_of_types:
        d_x = model.addVars(I, I, lb=0, ub=hall_width, vtype=GRB.CONTINUOUS, name="d_x")
        d_y = model.addVars(I, I, lb=0, ub=hall_height, vtype=GRB.CONTINUOUS, name="d_y")
        selected = model.addVars(I, I, vtype=GRB.BINARY, name="selected") # 1 if i and j are selected else 0
        z_dist = model.addVars(I, I, lb=0, ub=hall_width+hall_height, vtype=GRB.CONTINUOUS, name="z_dist")
            
    # OBJECTIVE FUNCTION
    if of_type == "relation_matrix":
        model.setObjective(gp.quicksum((priority[i.split("_")[0]] ** alpha * preference[i.split("_")[0], j.split("_")[0]] * z_dist[i, j]) 
                                    for i in I for j in I if i != j 
                                    and (i.split("_")[0], j.split("_")[0]) in preference.keys()
                                    and not (i.startswith("fixed") or j.startswith("fixed"))), gp.GRB.MINIMIZE)
        
    elif of_type == "relation_matrix_big_m":
         M_0 = 100000
         number_of_stands = len(list(colors.keys()))

         model.setObjective(gp.quicksum((priority[i.split("_")[0]] ** alpha * preference[i.split("_")[0], j.split("_")[0]] * z_dist[i, j]) 
                                    for i in I for j in I if i != j 
                                    and (i.split("_")[0], j.split("_")[0]) in preference.keys()
                                    and not (i.startswith("fixed") or j.startswith("fixed")))
                                    + M_0 * (number_of_stands - gp.quicksum(U[i] for i in I)), gp.GRB.MINIMIZE)
         
    elif of_type == "max_number_of_stands":
        model.setObjective(gp.quicksum(U[i] for i in I), gp.GRB.MAXIMIZE)
        
    elif of_type == "com_z_dist":
        model.setObjective(gp.quicksum(z_dist[i, "fixed_ground_truth"] for i in I
                                    if not i.startswith("fixed")), gp.GRB.MINIMIZE)

    elif of_type == "com_sum_x_y":
        model.setObjective(gp.quicksum((X[i] - p_com[0]) + (Y[i] - p_com[1]) for i in I
                                    if not i.startswith("fixed")), gp.GRB.MINIMIZE)  
    else:
        raise ValueError("Invalid objective function type")

    # CONSTRAINTS 
    if of_type == "max_number_of_stands":
        model.addConstrs(gp.quicksum(U[i] for i in I if i.split("_")[0] == str(u)) <= 1 
                                            for u in unique_stand_ids)
        
    else:
        model.addConstrs(gp.quicksum(U[i] for i in I if i.split("_")[0] == str(u)) == 1 
                                        for u in unique_stand_ids)
            
    # Ensures that two items do not overlap
    # If item i and item j overlap, then the overlap[i,j] binary variable must be equal to 1
    for i in I:
        free_I = (open_sides[i.split("_")[1]] 
                if (i.split("_")[1] in open_sides.keys()) else [])
        
        if i not in x_fixed.keys():
            if 1 in free_I or 3 in free_I:
                if 1 in free_I and 3 in free_I:
                    model.addConstr(xw[i] == (width[i] + 2 * g) * U[i]) # 2g
                    
                else:
                    model.addConstr(xw[i] == (width[i] + g) * U[i]) # g

                if 1 in free_I:
                    X[i].lb = g
                    model.addConstr((X[i] - g) + xw[i] <= hall_width * U[i])  # X[i] - g

                else:
                    model.addConstr(X[i] + xw[i] <= hall_width * U[i])

                if 3 in free_I:
                    X[i].ub = hall_width - g

            else:
                model.addConstr(X[i] + xw[i] <= hall_width * U[i])
                model.addConstr(xw[i] == width[i] * U[i])

            if 2 in free_I or 4 in free_I:
                if 2 in free_I:
                    Y[i].lb = g
                    model.addConstr((Y[i] - g) + yh[i] <= hall_height * U[i]) # Y[i] - g

                else:
                    model.addConstr(Y[i] + yh[i] <= hall_height * U[i])

                if 4 in free_I:
                    Y[i].ub = hall_height - g

                if 2 in free_I and 4 in free_I:
                    model.addConstr(yh[i] == (height[i] + 2 * g) * U[i]) # 2g

                else:
                    model.addConstr(yh[i] == (height[i] + g) * U[i]) # g

            else:
                model.addConstr(Y[i] + yh[i] <= hall_height * U[i])
                model.addConstr(yh[i] == height[i] * U[i])

        for j in I:
            if i != j and not (i in x_fixed.keys() and j in x_fixed.keys()):
                free_J = (open_sides[j.split("_")[1]] 
                    if (j.split("_")[1] in open_sides.keys()) else [])
                
                if 1 in free_I and 1 in free_J:
                    model.addConstr((X[i] - g) - (X[j] - g) + xw[i] + hall_width * l[i,j] <= hall_width) # X[i] - g

                    if (of_type in distance_of_types 
                        and not (i.startswith("fixed_aisle") or j.startswith("fixed_aisle"))):
                        model.addConstr(d_x[i,j] >= (X[i] - g) - (X[j] - g) + (xw[i] - xw[j])/2)
                        model.addConstr(d_x[i,j] >= (X[j] - g) - (X[i] - g) + (xw[j] - xw[i])/2)

                elif 1 in free_I and 1 not in free_J:
                    model.addConstr((X[i] - g) - X[j] + xw[i] + hall_width * l[i,j] <= hall_width) # X[i] - g

                    if (of_type in distance_of_types 
                        and not (i.startswith("fixed_aisle") or j.startswith("fixed_aisle"))):
                        model.addConstr(d_x[i,j] >= (X[i] - g) - X[j] + (xw[i] - xw[j])/2)
                        model.addConstr(d_x[i,j] >= X[j] - (X[i] - g) + (xw[j] - xw[i])/2)

                elif 1 in free_J and 1 not in free_I:
                    model.addConstr(X[i] - (X[j] - g) + xw[i] +  hall_width * l[i,j] <= hall_width)

                    if (of_type in distance_of_types 
                        and not (i.startswith("fixed_aisle") or j.startswith("fixed_aisle"))):
                        model.addConstr(d_x[i,j] >= X[i] - (X[j] - g) + (xw[i] - xw[j])/2)
                        model.addConstr(d_x[i,j] >= (X[j] - g) - X[i] + (xw[j] - xw[i])/2)
                else:
                    model.addConstr(X[i] - X[j] + xw[i] +  hall_width * l[i,j] <= hall_width) 

                    if (of_type in distance_of_types 
                        and not (i.startswith("fixed_aisle") or j.startswith("fixed_aisle"))):
                        model.addConstr(d_x[i,j] >= X[i] - X[j] + (xw[i] - xw[j])/2)
                        model.addConstr(d_x[i,j] >= X[j] - X[i] + (xw[j] - xw[i])/2) 

                if 2 in free_I and 2 in free_J:
                    model.addConstr((Y[i] - g) - (Y[j] - g) + yh[i] + hall_height * b[i,j] <= hall_height) # Y[i] - g

                    if (of_type in distance_of_types 
                        and not (i.startswith("fixed_aisle") or j.startswith("fixed_aisle"))):
                        model.addConstr(d_y[i,j] >= (Y[i] - g) - (Y[j] - g) + (yh[i] - yh[j])/2)
                        model.addConstr(d_y[i,j] >= (Y[j] - g) - (Y[i] - g) + (yh[j] - yh[i])/2)

                elif 2 in free_I and 2 not in free_J:
                    model.addConstr((Y[i] - g) - Y[j] + yh[i] + hall_height * b[i,j] <= hall_height) # Y[i] - g

                    if (of_type in distance_of_types 
                        and not (i.startswith("fixed_aisle") or j.startswith("fixed_aisle"))):
                        model.addConstr(d_y[i,j] >= (Y[i] - g) - Y[j] + (yh[i] - yh[j])/2)
                        model.addConstr(d_y[i,j] >= Y[j] - (Y[i] - g) + (yh[j] - yh[i])/2)

                elif 2 in free_J and 2 not in free_I:
                    model.addConstr(Y[i] - (Y[j] - g) + yh[i] + hall_height * b[i,j] <= hall_height) # Y[i] - g

                    if (of_type in distance_of_types 
                        and not (i.startswith("fixed_aisle") or j.startswith("fixed_aisle"))):
                        model.addConstr(d_y[i,j] >= Y[i] - (Y[j] - g) + (yh[i] - yh[j])/2)
                        model.addConstr(d_y[i,j] >= (Y[j] - g) - Y[i] + (yh[j] - yh[i])/2)
                else:
                    model.addConstr(Y[i] - Y[j] + yh[i] + hall_height * b[i,j] <= hall_height) # Y[i] - g

                    if (of_type in distance_of_types 
                        and not (i.startswith("fixed_aisle") or j.startswith("fixed_aisle"))):
                        model.addConstr(d_y[i,j] >= Y[i] - Y[j] + (yh[i] - yh[j])/2)
                        model.addConstr(d_y[i,j] >= Y[j] - Y[i] + (yh[j] - yh[i])/2)
                
                model.addConstr(l[i,j] + l[j,i] + b[i,j] + b[j,i] >= 1)

    # Use selected binary to pull down z_dist
    # If selected = 0, z_dist = 0
    # If selected = 1, z_dist = d_x + d_y 
    if of_type in distance_of_types:
        model.addConstrs(selected[i, j] + 1 >= U[i] + U[j] 
                        for i in I for j in I if i != j 
                        and not (i.startswith("fixed_aisle") or j.startswith("fixed_aisle")))
        
        model.addConstrs(selected[i, j] <= U[i] 
                        for i in I for j in I if i != j 
                        and not (i.startswith("fixed_aisle") or j.startswith("fixed_aisle")))
        
        model.addConstrs(selected[i, j] <= U[j] 
                        for i in I for j in I if i != j 
                        and not (i.startswith("fixed_aisle") or j.startswith("fixed_aisle")))

        model.addConstrs(z_dist[i, j] >= (hall_width + hall_height) * (1 - selected[i, j])
                        for i in I for j in I if i != j 
                        and not (i.startswith("fixed_aisle") or j.startswith("fixed_aisle")))

        model.addConstrs(z_dist[i, j] >= d_x[i, j] + d_y[i, j]
                        for i in I for j in I if i != j 
                        and not (i.startswith("fixed_aisle") or j.startswith("fixed_aisle")))

    # OPTIMIZE
    model.optimize()

    # Status checking
    status = model.Status
    if status in (GRB.INF_OR_UNBD, GRB.INFEASIBLE, GRB.UNBOUNDED):
        print("The model cannot be solved because it is infeasible or "
              "unbounded")
        sys.exit(1)

    if status not in (GRB.OPTIMAL, GRB.TIME_LIMIT):
        print(f"Optimization was stopped with status {status}.")
        sys.exit(1)

    else:
        print(f"Optimization was successful. The optimal objective is {model.ObjVal:.2f}.")

    # GET VARIABLES AND SOLUTION
    used_stands = [i for i in I if U[i].X == 1]
    ofv = model.ObjVal

    if of_type == "relation_matrix_big_m" or of_type == "max_number_of_stands":
        print(f"""Unused stands: {set(list(update_colors.keys())) - 
                                set([int(stand.split('_')[0]) 
                                    for stand in used_stands 
                                    if not stand.startswith('fixed')])}""")

    # positions and dimensions
    x_values = {stand: X[stand].X 
                for stand in used_stands if not stand.startswith("fixed")}
    x_values.update(x_fixed)
    
    y_values = {stand: Y[stand].X 
                for stand in used_stands if not stand.startswith("fixed")}
    y_values.update(y_fixed)

    w_values = {stand: width[stand] 
                for stand in used_stands if not stand.startswith("fixed")}
    w_values.update(w_fixed)

    h_values = {stand: height[stand] 
                for stand in used_stands if not stand.startswith("fixed")}
    h_values.update(h_fixed)

    if plot_solution:
        plot_items(x_values=x_values,
                y_values=y_values,
                w_values=w_values,
                h_values=h_values,
                colors=colors,
                hall_width=hall_width,
                hall_height=hall_height)
    
    return ofv, x_values, y_values, w_values, h_values, colors, hall_width, hall_height, fixed_stands


def two_phase_opt(stand_data: pd.DataFrame,
              hall_width: int, 
              hall_height: int,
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
              stand_types: dict = None,
              pref_mat: dict = None,
              priority: dict = None) -> tuple[list] | tuple[list[list]]:
    # Calculate area
    stand_data["area"] = stand_data["width"] * stand_data["height"]

    # Drop unnecessary columns
    if "Continuous_w" in stand_data.columns:
        stand_data.drop(columns=['Continuous_w', 'Continuous_h'], inplace=True)

    # Filter big stands
    big_stands = stand_data[stand_data["area"] > 50]
    small_stands = stand_data[stand_data["area"] <= 50]

    # Initialize variables
    (_, x_values, y_values, w_values, 
     h_values, colors, hall_width, 
     hall_height, fixed) = solve_model_phase1(stand_data=big_stands,
                                                hw=hall_width,
                                                hh=hall_height,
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
                                                stand_types=stand_types,
                                                pref_mat=pref_mat,
                                                priority=priority)

    solve_model_phase2(stand_data=small_stands,
                    x_fixed=x_values,
                    y_fixed=y_values,
                    w_fixed=w_values,
                    h_fixed=h_values,
                    colors=colors,
                    fixed_structs=fixed,
                    output_info=True,
                    multiple_solutions=multiple_solutions,
                    time_limit=time_limit,
                    mip_gap=0.17,
                    plot_solution=True,
                    hall_width=hall_width,
                    hall_height=hall_height,
                    p_com=p_com,
                    percentage_dist=percentage_dist,
                    percentage_close=percentage_close,
                    number_of_configs=number_of_configs,
                    stand_types=None,
                    pref_mat=None,
                    priority=None,
                    of_type="max_number_of_stands")


def all_in_one(stand_data: pd.DataFrame,
              hall_width: int, 
              hall_height: int,
              output_info: bool = False,
              multiple_solutions: int = None,
              time_limit: int = None,
              plot_solution: bool = True,
              mip_gap: float = 1e-4,
              p_com: tuple[int] = (0, 0),
              of_type: str = "relation_matrix",
              percentage_dist: float = 0.005,
              percentage_close: float = 0.01,
              number_of_configs: int = 1) -> tuple[list] | tuple[list[list]]:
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
    return solve_model_phase1(stand_data=stand_data,
                       hw=hall_width,
                       hh=hall_height,
                       output_info=output_info,
                       multiple_solutions=multiple_solutions,
                       time_limit=time_limit,
                       mip_gap=mip_gap,
                       plot_solution=plot_solution,
                       of_type=of_type,
                       p_com=p_com,
                       percentage_dist=percentage_dist,
                       percentage_close=percentage_close,
                       number_of_configs=number_of_configs)


def plot_items(x_values: list, 
               y_values: list, 
               w_values: list, 
               h_values: list, 
               colors: list,
               hall_width: int,
               hall_height: int) -> None:
    '''
    Function to plot the solution of the model as a sketch of the map of the hall.

    Parameters
    ----------
    x_values : list
        List of x values
    y_values : list
        List of y values
    w_values : list
        List of width values
    h_values : list
        List of height values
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
    for i in x_values.keys():
        rect = plt.Rectangle((x_values[i], y_values[i]), 
                            w_values[i], 
                            h_values[i], 
                            edgecolor='black', 
                            facecolor=colors[i.split("_")[0]])
        ax.add_patch(rect)
        
        # Add text inside the rectangle
        ax.text(x_values[i] + w_values[i] / 2, 
                y_values[i] + h_values[i] / 2, 
                i.split("_")[0], color='white', 
                fontsize=8, ha='center', 
                va='center',
                fontweight='bold')

    # Set the limits of the plot as the size of the hall
    plt.xlim([0, hall_width])
    plt.ylim([0, hall_height])

    # Set the aspect ratio
    plt.gca().set_aspect('equal', adjustable='box')

    print('Rot: Reihenstand (1 freie Seite)', 
           'Orange: Eckstand (2 freie Seite)', 
           'Grün: Kopfstand (3 freie Seite)', 
           'Blau: Blockstand (4 freie Seite)', sep="\n")
    
    # Show the plot
    plt.show()


if __name__ == '__main__':
    # Define the knapsack dimensions, the size of the hall
    hall_width = 100
    hall_height = 100

    # Hall_2 data definition
    stand_data = pd.read_excel('data/halls/hall_2.xlsx')

    stand_data["area"] = stand_data["width"] * stand_data["height"]

    if "Continuous_w" in stand_data.columns:
        stand_data.drop(columns=['Continuous_w', 'Continuous_h'], inplace=True)

    big_stands = stand_data[stand_data["area"] > 50]

    params = derive_params(stand_data=big_stands)

    print(params[3])
    print(params[4])
    print(params[5])
