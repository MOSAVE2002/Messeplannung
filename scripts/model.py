import gurobipy as gp
from gurobipy import GRB
import pandas as pd
import matplotlib.pyplot as plt
import sys
import random


def derive_params(stand_data: pd.DataFrame, 
                  pref_mat: dict = None,
                  priority: dict = None,
                  stand_types: str = None) -> tuple[dict, pd.DataFrame]:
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
    significance : dict
        Significance rating for every stand

    Returns
    -------
    tuple
        wr, hr, colors, pref_mat, priority
    '''
    # Setting a seed
    random.seed(1337)

    # Derive model data from input data
    colors = stand_data['color']

    types = ["r", "e", "k", "b"]
    if stand_types is None:
        stand_types = {idx: random.choice(types) 
                       for idx in stand_data.index}

    width, height = {}, {}
    for stand_index in stand_data.index:
        for i in range(1, 9):
            if stand_types[stand_index] == "b" and i > 2:
                continue

            elif i % 2 != 0:
                width[f"{stand_index}_{stand_types[stand_index]}{i}"] = stand_data["width"][stand_index]
                height[f"{stand_index}_{stand_types[stand_index]}{i}"] = stand_data["height"][stand_index]

            else:
                width[f"{stand_index}_{stand_types[stand_index]}{i}"] = stand_data["height"][stand_index]
                height[f"{stand_index}_{stand_types[stand_index]}{i}"] = stand_data["width"][stand_index]

    open_sides = {}
    for stand_type in types:
        for number in range(1, 9):
            if stand_type == "r":
                if number // 5 == 0:
                    open_sides[f"{stand_type}{number}"] = [number]

                else:
                    open_sides[f"{stand_type}{number}"] = [number % 4 + 1]

            elif stand_type == "e":
                dict_e = {1: (1, 2), 2: (2, 3), 3: (3, 4), 4: (1, 4),
                          5: (1, 4), 6: (1, 2), 7: (2, 3), 8: (3, 4)}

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

    # Randomly generate the matrix; let's say in 85% of the cases stands don't care
    # about relative positioning; in 10% they want to be next to each other; in 5% they
    # want to be as far apart as possible
    if pref_mat is None:
        pref_mat = dict()

        for i in stand_data.index:
            for j in stand_data.index:
                if i != j:
                    random_int = random.randint(1, 1000)

                    if random_int > 997:
                        pref_mat[(str(i), str(j))] = -1

                    elif random_int > 990:
                        pref_mat[(str(i), str(j))] = 1

    priority_set = [1, 2, 3, 4, 5]
    median = stand_data["area"].median()
    
    if priority is None:
        priority = {str(key): max(priority_set) if stand_data["area"][key] > median 
                        else random.choice(priority_set[:-1]) for key in stand_data.index}

    print(priority, pref_mat)
    return width, height, colors, pref_mat, priority, open_sides


def solve_model_phase1(stand_data: pd.DataFrame, 
                             hall_width: int, 
                             hall_height: int,
                             output_info: bool = False,
                             multiple_solutions: int = None,
                             time_limit: int = None,
                             mip_gap: float = 1e-4) -> tuple[list] | tuple[list[list]]:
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
    width, height, colors, preference, priority, open_sides = derive_params(stand_data=stand_data)

    fixed = {
        "aisle1":{
            "x": 0,
            "y": hall_height//2,
            "width": hall_width,
            "height": 4  # becomes 450 in cm representation
        },
    }

    # Set of all stands; double the size of the stands because it also
    # Contains rotated stands
    unqiue_stand_ids = list(colors.index)
    I = list(width.keys())
    I.extend([f"fixed_{key}" for key in fixed.keys()])

    number_of_stands = len(I)//2

    # Create the Gurobi model
    model = gp.Model()

    # Set parameters
    model.setParam('OutputFlag', 1 if output_info else 0)

    if time_limit is not None:
        model.setParam('TimeLimit', time_limit)

    model.setParam('MIPGap', mip_gap)

    # DECISION VARIABLES
    U = model.addVars(I, vtype=gp.GRB.BINARY, name="U") # Binary variable to indicate whether item i is used
    X = model.addVars(I, lb=0, ub=hall_width, vtype=GRB.CONTINUOUS, name="X") # X location of item i
    Y = model.addVars(I, lb=0, ub=hall_height, vtype=GRB.CONTINUOUS, name="Y") # Y location of item i

    # Adding fixed objects
    for key, value in fixed.items():
        x, y, w, h = value["x"], value["y"], value["width"], value["height"]

        U[f"fixed_{key}"].lb = 1; U[f"fixed_{key}"].ub = 1
        X[f"fixed_{key}"].lb = x; X[f"fixed_{key}"].ub = x
        Y[f"fixed_{key}"].lb = y; Y[f"fixed_{key}"].ub = y
        width[f"fixed_{key}"] = w; height[f"fixed_{key}"] = h

    # VARIABLES
    xw = model.addVars(I, lb=0, ub=max(width.values()), vtype=GRB.INTEGER, name="xw") # width of item i based on orientation i chosen 
    yh = model.addVars(I, lb=0, ub=max(height.values()), vtype=GRB.INTEGER, name="yh") # height of item i based on orientation i chosen
    
    # Define the binary variables to indicate whether two items overlap
    l = model.addVars(I, I, vtype=GRB.BINARY, name="l") # lij = 1 if i is left of j, 0 otherwise 
    b = model.addVars(I, I, vtype=GRB.BINARY, name="b") # bij = 1 if i is below j, 0 otherwise

    # For distance
    d_x = model.addVars(I, I, lb=0, ub=hall_width, vtype=GRB.CONTINUOUS, name="d_x")
    d_y = model.addVars(I, I, lb=0, ub=hall_height, vtype=GRB.CONTINUOUS, name="d_y")

    # Binary Variable for Big-M for non-fixed aisles and to check if stand i and stand j are selected
    gamma = model.addVars(I, I, vtype=GRB.BINARY, name="gamma") # Change I to be better defined
    mu = model.addVars(I, I, vtype=GRB.BINARY, name="mu") # Change I to be better defined
    selected = model.addVars(I, I, vtype=GRB.BINARY, name="selected") # 1 if i and j are selected else 0
    delta = model.addVars(I, I, vtype=GRB.BINARY, name="delta")
    aux_1 = model.addVars(I, I, vtype=GRB.BINARY, name="aux_1")
    aux_2 = model.addVars(I, I, vtype=GRB.BINARY, name="aux_2")
    aux_3 = model.addVars(I, I, vtype=GRB.BINARY, name="aux_3")
    aux_4 = model.addVars(I, I, vtype=GRB.BINARY, name="aux_4")

    # OBJECTIVE FUNCTION
    # model.setObjective(gp.quicksum(U[i] for i in I), gp.GRB.MAXIMIZE)
    M_0 = 100000 # Some Big M to make that part of the equation important 
    alpha = 1

    # Constraints for non fixed aisles and different types of stands
    g = 3
    M_1 = hall_width
    M_2 = hall_height

    model.setObjective(gp.quicksum((priority[i.split("_")[0]] ** alpha * preference[i.split("_")[0], j.split("_")[0]] * (d_x[i,j] + d_y[i,j])) 
                                   for i in I for j in I if i != j and (i.split("_")[0], j.split("_")[0]) in preference.keys() and not (i.startswith("fixed") 
                                                                            or j.startswith("fixed"))), GRB.MINIMIZE)
                                   # + M_0 * (number_of_stands - gp.quicksum(U[i] for i in I)), gp.GRB.MINIMIZE)

    # CONSTRAINTS
    model.addConstrs(xw[i] == width[i] * U[i] for i in I) 
    model.addConstrs(yh[i] == height[i] * U[i] for i in I)
                
    # Only one of non-rotated/rotated pair can be used
    model.addConstrs(gp.quicksum(U[i] for i in I if i.split("_")[0] == str(u)) == 1 
                                        for u in unqiue_stand_ids) 

    # Ensures that two items do not overlap
    # If item i and item j overlap, then the overlap[i,j] binary variable must be equal to 1
    model.addConstrs(X[i] + xw[i] <= hall_width * U[i]
                     for i in I) 
    
    model.addConstrs(Y[i] + yh[i] <= hall_height * U[i]
                     for i in I)
    
    model.addConstrs(X[i] - X[j] + hall_width * l[i,j] <= hall_width - xw[i] 
                     for i in I for j in I if i != j)
       
    model.addConstrs(Y[i] - Y[j] + hall_height * b[i,j] <= hall_height - yh[i] 
                     for i in I for j in I if i != j) 
    
    model.addConstrs(l[i,j] + l[j,i] + b[i,j] + b[j,i] >= 1
                     for i in I for j in I if i != j)
    
    # # ???
    # model.addConstr(gp.quicksum([width[i] * height[i] * U[i] for i in I]) 
    #                 <= hall_width * hall_height)
    
    # Constraints to calculate distance d_x and d_y
    # from the center of each rectangle to the center of the other
    # d_x
    model.addConstrs(d_x[i,j] >= X[i] - X[j] + (width[i] - width[j])/2
                     for i in I for j in I if i != j 
                     and not (i.startswith("fixed") or j.startswith("fixed")))
    
    model.addConstrs(d_x[i,j] >= X[j] - X[i] + (width[j] - width[i])/2
                     for i in I for j in I if i != j
                     and not (i.startswith("fixed") or j.startswith("fixed")))

    # d_y
    model.addConstrs(d_y[i,j] >= Y[i] - Y[j] + (height[i] - height[j])/2
                     for i in I for j in I if i != j
                     and not (i.startswith("fixed") or j.startswith("fixed")))
    
    model.addConstrs(d_y[i,j] >= Y[j] - Y[i] + (height[j] - height[i])/2
                     for i in I for j in I if i != j
                     and not (i.startswith("fixed") or j.startswith("fixed")))
    
    # Upper limit for d_x and d_y in order to disallow them 
    # influencing the OF when selected_ij != 1
    # model.addConstrs(d_x[i,j] <= M_1 * selected[i,j]
    #                  for i in I for j in I if i != j)
    
    # model.addConstrs(d_y[i,j] <= M_2 * selected[i,j]
    #                  for i in I for j in I if i != j)

    ### BESCHRÄNKEN DER SETS IN DEN BIG-Ms UND CONSTRAINTS, AUßERDEM ÜBERLEGEN WIE MAN U[i]/U[j] EINBAUEN MUSS ###
    ### VERWENDUNG VON OPEN_SIDES DICT ###
    # Big-M gamma binary
    model.addConstrs(Y[j] - (Y[i] - g) <= M_1 * aux_1[i, j] 
                     for i in I for j in I if i != j and not (i.startswith("fixed_aisle") or j.startswith("fixed_aisle")) 
                      and (1 in open_sides[i.split("_")[1]] or 3 in open_sides[i.split("_")[1]])) 

    model.addConstrs(Y[j] - (Y[i] + height[i] + g) <= -M_1 * aux_2[i, j] 
                     for i in I for j in I if i != j and not (i.startswith("fixed_aisle") or j.startswith("fixed_aisle")) 
                      and (1 in open_sides[i.split("_")[1]] or 3 in open_sides[i.split("_")[1]])) 

    model.addConstrs(Y[j] - (Y[i] - g) >= -M_1 * (1 - aux_1[i, j]) 
                     for i in I for j in I if i != j and not (i.startswith("fixed_aisle") or j.startswith("fixed_aisle")) 
                      and (1 in open_sides[i.split("_")[1]] or 3 in open_sides[i.split("_")[1]])) 

    model.addConstrs(Y[j] - (Y[i] + height[i] + g) <= (1 - M_1 * aux_2[i, j]) 
                     for i in I for j in I if i != j and not (i.startswith("fixed_aisle") or j.startswith("fixed_aisle")) 
                      and (1 in open_sides[i.split("_")[1]] or 3 in open_sides[i.split("_")[1]])) 

    model.addConstrs(gamma[i, j] + 1 >= aux_1[i, j] + aux_2[i, j]
                     for i in I for j in I if i != j and not (i.startswith("fixed_aisle") or j.startswith("fixed_aisle")) 
                      and (1 in open_sides[i.split("_")[1]] or 3 in open_sides[i.split("_")[1]]))
    
    model.addConstrs(gamma[i, j] <= aux_1[i, j] for i in I for j in I if i != j and not (i.startswith("fixed_aisle") or j.startswith("fixed_aisle")) 
                      and (1 in open_sides[i.split("_")[1]] or 3 in open_sides[i.split("_")[1]]))
    
    model.addConstrs(gamma[i, j] <= aux_2[i, j] for i in I for j in I if i != j and not (i.startswith("fixed_aisle") or j.startswith("fixed_aisle")) 
                      and (1 in open_sides[i.split("_")[1]] or 3 in open_sides[i.split("_")[1]]))

    # # Big-M mu binary
    # model.addConstrs(X[j] - (X[i] - g) <= M_2 * aux_3[i, j] 
    #                  for i in I for j in I if i != j and not (i.startswith("fixed") or j.startswith("fixed")) 
    #                  and (2 in open_sides[i.split("_")[1]] or 4 in open_sides[i.split("_")[1]])) 

    # model.addConstrs(X[j] - (X[i] + width[i] + g) <= -M_2 * aux_4[i, j] 
    #                  for i in I for j in I if i != j and not (i.startswith("fixed") or j.startswith("fixed")) 
    #                  and (2 in open_sides[i.split("_")[1]] or 4 in open_sides[i.split("_")[1]])) 
    #
    # model.addConstrs(X[j] - (X[i] - g) >= -M_2 * (1 - aux_3[i, j]) 
    #                  for i in I for j in I if i != j and not (i.startswith("fixed") or j.startswith("fixed")) 
    #                  and (2 in open_sides[i.split("_")[1]] or 4 in open_sides[i.split("_")[1]])) 
    #
    # model.addConstrs(X[j] - (X[i] + width[i] + g) <= (1 - M_2 * aux_4[i, j]) 
    #                  for i in I for j in I if i != j and not (i.startswith("fixed") or j.startswith("fixed")) 
    #                  and (2 in open_sides[i.split("_")[1]] or 4 in open_sides[i.split("_")[1]])) 
    #
    # model.addConstrs(mu[i, j] + 1 >= aux_3[i, j] + aux_4[i, j]
    #                  for i in I for j in I if i != j and not (i.startswith("fixed") or j.startswith("fixed")) 
    #                  and (2 in open_sides[i.split("_")[1]] or 4 in open_sides[i.split("_")[1]]))
    # model.addConstrs(mu[i, j] <= aux_3[i, j] for i in I for j in I if i != j and not (i.startswith("fixed") or j.startswith("fixed")) 
    #                  and (1 in open_sides[i.split("_")[1]] or 3 in open_sides[i.split("_")[1]]))
    #
    # model.addConstrs(mu[i, j] <= aux_4[i, j] for i in I for j in I if i != j and not (i.startswith("fixed") or j.startswith("fixed")) 
    #                  and (2 in open_sides[i.split("_")[1]] or 4 in open_sides[i.split("_")[1]]))
    
    # # Selected binary 
    # model.addConstrs(selected[i, j] + 1 >= U[i] + U[j] 
    #                  for i in I for j in I if i != j 
    #                  and not (i.startswith("fixed_aisle") or j.startswith("fixed_aisle")))
    
    # model.addConstrs(selected[i, j] <= U[i] 
    #                  for i in I for j in I if i != j 
    #                  and not (i.startswith("fixed_aisle") or j.startswith("fixed_aisle")))
    
    # model.addConstrs(selected[i, j] <= U[j] 
    #                  for i in I for j in I if i != j 
    #                  and not (i.startswith("fixed_aisle") or j.startswith("fixed_aisle")))

    # Delta Binary
    model.addConstrs(delta[i, j] + 1 >=  gamma[i, j] - l[i, j] # selected[i, j] +
                     for i in I for j in I if i != j 
                     and not (i.startswith("fixed_aisle") or j.startswith("fixed_aisle")))
    
    model.addConstrs(delta[i, j] <= (1 - l[i, j]) 
                     for i in I for j in I if i != j 
                     and not (i.startswith("fixed_aisle") or j.startswith("fixed_aisle")))
    
    model.addConstrs(delta[i, j] <= gamma[i, j] 
                     for i in I for j in I if i != j 
                     and not (i.startswith("fixed_aisle") or j.startswith("fixed_aisle")))
    
    # model.addConstrs(delta[i, j] <= selected[i, j] 
    #                  for i in I for j in I if i != j 
    #                  and not (i.startswith("fixed_aisle") or j.startswith("fixed_aisle")))

    # Type 1
    model.addConstrs(d_x[i, j] - (width[i] + width[j])/2 >= g * delta[i, j]
                     for i in I for j in I if not (i.startswith("fixed_aisle") or j.startswith("fixed_aisle")) 
                     and 1 in open_sides[i.split("_")[1]]) 

    # Type 2
    # model.addConstr((1 - b[i, j]) * (Y[i] - (Y[j] + height[j])) >= g * (1 - b[i, j]) * mu[i, j] 
    #                 for i in I for j in I if 2 in open_sides[i.split("_")[1]])

    # Type 3
    # model.addConstrs(l[i, j] * (X[j] - (X[i] + width[i])) >= g * l[i, j] * gamma[i, j] 
    #                  for i in I for j in I if 3 in open_sides[i.split("_")[1]])

    # Type 4
    # model.addConstrs(b[i, j] * (Y[j] - (Y[i] + height[i])) >= g * b[i, j] * mu[i, j] 
    #                  for i in I for j in I if 4 in open_sides[i.split("_")[1]])
    
    if multiple_solutions is not None:
        # Limit how many solutions to collect
        # Standard Value 1024
        model.setParam(GRB.Param.PoolSolutions, multiple_solutions)
        
        # Limit the search space by setting a gap for the worst possible solution
        # that will be accepted
        model.setParam(GRB.Param.PoolGap, 0.10)

        # do a systematic search for the k-best solutions
        model.setParam(GRB.Param.PoolSearchMode, 2)

    # OPTIMIZE
    model.optimize()

    # Status checking
    status = model.Status
    if status in (GRB.INF_OR_UNBD, GRB.INFEASIBLE, GRB.UNBOUNDED):
        print('The model cannot be solved because it is infeasible or '
              'unbounded')
        sys.exit(1)

    if status not in (GRB.OPTIMAL, GRB.TIME_LIMIT):
        print('Optimization was stopped with status ' + str(status))
        sys.exit(1)

    else:
        print("Optimization was successful. The optimal objective is %g" % model.ObjVal)

    return model, X, Y, U, colors, width, height, I


def solve_model_phase2(model, X, Y, U, width, height, I, priority, preference,
                             output_info: bool = False,
                             multiple_solutions: int = None,
                             time_limit: int = None,
                             mip_gap: float = 1e-4) -> tuple[list] | tuple[list[list]]:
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

    Returns
    -------
    If collect_multiple_solutions is False
    tuple
        ofv, x_values, y_values, w_values, h_values, colors, W, H

    If collect_multiple_solutions is True
    tuple[tuple]
        ofv, x_values, y_values, w_values, h_values, colors, W, H
    
    '''
    # Set parameters
    model.setParam('OutputFlag', 1 if output_info else 0)

    if time_limit is not None:
        model.setParam('TimeLimit', time_limit)

    model.setParam('MIPGap', mip_gap)

    # DECISION VARIABLES
    U = model.addVars(I, vtype=gp.GRB.BINARY, name="U") # Binary variable to indicate whether item i is used
    X = model.addVars(I, lb=0, ub=hall_width, vtype=GRB.INTEGER, name="X") # X location of item i
    Y = model.addVars(I, lb=0, ub=hall_height, vtype=GRB.INTEGER, name="Y") # Y location of item i

    # VARIABLES
    xw = model.addVars(I, lb=0, ub=max(width.values()), vtype=GRB.INTEGER, name="xw") # width of item i based on orientation i chosen 
    yh = model.addVars(I, lb=0, ub=max(height.values()), vtype=GRB.INTEGER, name="yh") # height of item i based on orientation i chosen
    
    # Define the binary variables to indicate whether two items overlap
    l = model.addVars(I, I, vtype=GRB.BINARY, name="l") # lij = 1 if i is left of j, 0 otherwise 
    b = model.addVars(I, I, vtype=GRB.BINARY, name="b") # bij = 1 if i is below j, 0 otherwise

    # For distance
    d_x = model.addVars(I, I, lb=0, ub=hall_width, vtype=GRB.CONTINUOUS, name="d_x")
    d_y = model.addVars(I, I, lb=0, ub=hall_height, vtype=GRB.CONTINUOUS, name="d_y")

    # OBJECTIVE FUNCTION
    # model.setObjective(gp.quicksum(U[i] for i in I), gp.GRB.MAXIMIZE)
    M = 100000 # Some Big M to make that part of the equation important 

    model.setObjective(gp.quicksum((U[i] * priority[i] * preference[i, j] * (d_x[i,j] + d_y[i,j])) 
                                   for i in I for j in I if i != j and (i,j) in preference.keys()))
        # + M * (number_of_stands - gp.quicksum(U[i] for i in I)), gp.GRB.MINIMIZE)

    # CONSTRAINTS
    model.addConstrs(xw[i] == width[i] * U[i] for i in I) 
    model.addConstrs(yh[i] == height[i] * U[i] for i in I)
                
    # Only one of non-rotated/rotated pair can be used
    model.addConstrs(U[i] + U[i + "_r"] == 1 for i in I if "_r" not in i) 
    # model.addConstrs(U[i] + U[i + "_r"] <= 1 for i in I if "_r" not in i) 

    # Ensures that two items do not overlap
    # If item i and item j overlap, then the overlap[i,j] binary variable must be equal to 1
    model.addConstrs(X[i] + xw[i] <= hall_width 
                     for i in I for j in I if i != j) 
    
    model.addConstrs(Y[i] + yh[i] <= hall_height 
                     for i in I for j in I if i != j)
    
    model.addConstrs(X[i] - X[j] + hall_width * l[i,j] <= hall_width - xw[i] 
                     for i in I for j in I if i != j)
       
    model.addConstrs(Y[i] - Y[j] + hall_height * b[i,j] <= hall_height - yh[i] 
                     for i in I for j in I if i != j) 
    
    model.addConstrs(l[i,j] + l[j,i] + b[i,j] + b[j,i] >= 1 
                     for i in I for j in I if i != j)
    
    # ???
    model.addConstr(sum([width[i] * height[i] * U[i] for i in I]) 
                    <= hall_width * hall_height)
    
    # Constraints to calculate distance d_x and d_y
    # from the center of each rectangle to the center of the other
    # d_x
    model.addConstrs(d_x[i,j] >= X[i] - X[j] + (width[i] - width[j])/2 
                     for i in I for j in I if i != j and (i,j) in preference.keys())
    model.addConstrs(d_x[i,j] >= X[j] - X[i] + (width[j] - width[i])/2 
                     for i in I for j in I if i != j and (i,j) in preference.keys())

    # d_y
    model.addConstrs(d_y[i,j] >= Y[i] - Y[j] + (height[i] - height[j])/2 
                     for i in I for j in I if i != j and (i,j) in preference.keys())
    model.addConstrs(d_y[i,j] >= Y[j] - Y[i] + (height[j] - height[i])/2 
                     for i in I for j in I if i != j and (i,j) in preference.keys())
    
    if multiple_solutions is not None:
        # Limit how many solutions to collect
        # Standard Value 1024
        model.setParam(GRB.Param.PoolSolutions, multiple_solutions)
        
        # Limit the search space by setting a gap for the worst possible solution
        # that will be accepted
        model.setParam(GRB.Param.PoolGap, 0.10)

        # do a systematic search for the k-best solutions
        model.setParam(GRB.Param.PoolSearchMode, 2)

    # OPTIMIZE
    model.optimize()

    # Status checking
    status = model.Status
    if status in (GRB.INF_OR_UNBD, GRB.INFEASIBLE, GRB.UNBOUNDED):
        print('The model cannot be solved because it is infeasible or '
              'unbounded')
        sys.exit(1)

    if status not in (GRB.OPTIMAL, GRB.TIME_LIMIT):
        print('Optimization was stopped with status ' + str(status))
        sys.exit(1)

    else:
        print("Optimization was successful. The optimal objective is %g" % model.ObjVal)


def algorithm(stand_data: pd.DataFrame,
              hall_width: int, 
              hall_height: int,
              output_info: bool = False,
              multiple_solutions: int = None,
              time_limit: int = None,
              plot_solution: bool = True,
              mip_gap: float = 1e-4) -> tuple[list] | tuple[list[list]]:
    # Calculate area
    stand_data["area"] = stand_data["width"] * stand_data["height"]

    # Drop unnecessary columns
    if "Continuous_w" in stand_data.columns:
        stand_data.drop(columns=['Continuous_w', 'Continuous_h'], inplace=True)

    # Filter big stands
    big_stands = stand_data[stand_data["area"] > 50]

    # Initialize variables
    model, X, Y, U, colors, width, height, I = solve_model_phase1(stand_data=big_stands,
                                                hall_width=hall_width,
                                                hall_height=hall_height,
                                                output_info=output_info,
                                                multiple_solutions=multiple_solutions,
                                                time_limit=time_limit,
                                                mip_gap=mip_gap)

    if multiple_solutions is not None:
        # Print number of solutions stored
        nSolutions = model.SolCount
        list_of_values = []
        
        # Iterate over different solutions and add values to the list_of_values
        for e in range(nSolutions):
            model.setParam(GRB.Param.SolutionNumber, e)

            # GET VARIABLES AND SOLUTION
            used_stands = [i for i in I if U[i].X == 1]
            ofv = model.PoolObjVal

            # positions and dimensions
            x_values = {int(stand.split("_")[0]): X[stand].Xn 
                        for stand in used_stands if not stand.startswith("fixed_aisle")}
            
            y_values = {int(stand.split("_")[0]): Y[stand].Xn 
                        for stand in used_stands if not stand.startswith("fixed_aisle")}
            
            w_values = {int(stand.split("_")[0]): width[stand] 
                        for stand in used_stands if not stand.startswith("fixed_aisle")}
            
            h_values = {int(stand.split("_")[0]): height[stand] 
                        for stand in used_stands if not stand.startswith("fixed_aisle")}

            list_of_values.append((ofv,
                                   x_values, 
                                   y_values, 
                                   w_values, 
                                   h_values, 
                                   colors, 
                                   hall_width, 
                                   hall_height))
        if plot_solution:
            for values in list_of_values:
                plot_items(*values[1:])

        return list_of_values

    else:
        # GET VARIABLES AND SOLUTION
        used_stands = [i for i in I if U[i].X == 1]
        ofv = model.ObjVal

        # positions and dimensions
        x_values = {int(stand.split("_")[0]): X[stand].X 
                    for stand in used_stands if not stand.startswith("fixed_aisle")}
        
        y_values = {int(stand.split("_")[0]): Y[stand].X 
                    for stand in used_stands if not stand.startswith("fixed_aisle")}
        
        w_values = {int(stand.split("_")[0]): width[stand] 
                    for stand in used_stands if not stand.startswith("fixed_aisle")}
        
        h_values = {int(stand.split("_")[0]): height[stand] 
                    for stand in used_stands if not stand.startswith("fixed_aisle")}

        if plot_solution:
            plot_items(x_values=x_values,
                    y_values=y_values,
                    w_values=w_values,
                    h_values=h_values,
                    colors=colors,
                    hall_width=hall_width,
                    hall_height=hall_height)
        
        return ofv, x_values, y_values, w_values, h_values, colors, hall_width, hall_height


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
                            facecolor=colors[i])
        ax.add_patch(rect)
        
        # Add text inside the rectangle
        ax.text(x_values[i] + w_values[i] / 2, 
                y_values[i] + h_values[i] / 2, 
                i, color='white', 
                fontsize=8, ha='center', 
                va='center',
                fontweight='bold')

    # Set the limits of the plot as the size of the hall
    plt.xlim([0, hall_width])
    plt.ylim([0, hall_height])

    # Set the aspect ratio
    plt.gca().set_aspect('equal', adjustable='box')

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
