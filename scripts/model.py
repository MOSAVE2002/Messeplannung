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
import json
import pickle


class Settings:
    def __init__(self, 
                 data_path: str = "data/halls/hall_2.xlsx",
                 hall_width: int = 150,
                 hall_height: int = 100,
                 percentage_dist: float = 0.001,
                 percentage_close: float = 0.002,
                 number_of_configs: int = 1,
                 output_info: bool = True,
                 plot_solution: bool = True,
                 p_com: tuple[int] = (0, 0),
                 time_limit: int = None,
                 mip_gap: float = 1e-4,
                 of_type: str = "relation_matrix",
                 fixed_structs_json: str = None) -> None:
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

        if fixed_structs_json is not None:
            self.fixed_structs = json.loads(open(fixed_structs_json).read())
        
        else:
            self.fixed_structs = {}


class Params:
    def __init__(self, 
                 settings: Settings,
                 stand_types: dict = None,
                 preference: dict = None,
                 priority: dict = None) -> None:
        # Setting a seed
        random.seed(1337)

        self.settings = settings
        self.stand_data = pd.read_excel(settings.data_path)

        # Calculate area
        self.stand_data["area"] = self.stand_data["width"] * self.stand_data["height"]

        self.big_stands = self.stand_data[self.stand_data["area"] > 50]
        self.small_stands = self.stand_data[self.stand_data["area"] <= 50]

        # Drop unnecessary columns
        if "Continuous_w" in self.stand_data.columns:
            self.stand_data.drop(columns=['Continuous_w', 'Continuous_h'], inplace=True)

        self.stand_indices = list(self.stand_data.index)

        if stand_types is None:
            self.generate_stand_types()

        self.generate_colors()
        self.get_width_and_height()
        self.generate_open_sides()
        
        if preference is None:
            self.generate_preferences()
        
        if priority is None:
            self.generate_priority()

        if self.settings.output_info:
            print("Preference Matrix: ", 
                self.pref_mat, 
                "Priority Matrix: ", 
                self.prio_mat, sep="\n")
            
        self.I = list(self.width.keys())

    
    def change_I(self, type: str = "default", list_of_indices: list = None) -> None:
        if list_of_indices is not None:
            self.I = [element for element in self.width.keys() 
                        if element.split("_")[0]
                        in list_of_indices]
        else:
            if type == "default":
                self.I = list(self.width.keys())

            elif type == "small":
                self.I = [element for element in self.width.keys() 
                        if int(element.split("_")[0]) 
                        in self.small_stands.index]

            elif type == "big":
                self.I = [element for element in self.width.keys() 
                        if int(element.split("_")[0]) 
                        in self.big_stands.index]


    def generate_stand_types(self) -> dict:
        self.types = ["r", "e", "k", "b"]
        self.stand_types = {idx: random.choice(self.types) 
                    for idx in self.stand_indices}
    

    def generate_colors(self) -> None:
        self.colors = {}

        # {"Rot": "Reihenstand", 
        # "Orange": "Eckstand", 
        # "Grün": "Kopfstand", 
        # "Blau": "Blockstand"}
        # Change colors to represent the stand type
        for key, value in self.stand_types.items():
            if value == "r":
                self.colors[str(key)] = "tab:red" # Reihenstand 
            
            elif value == "e":
                self.colors[str(key)] = "tab:orange" # Eckstand
            
            elif value == "k":
                self.colors[str(key)] = "tab:green" # Kopfstand
            
            elif value == "b":
                self.colors[str(key)] = "tab:blue" # Blockstand
        

    def get_width_and_height(self) -> None:
        self.width, self.height = {}, {}
        for stand_index in self.stand_indices:
            for i in range(1, self.settings.number_of_configs + 1):
                if self.stand_types[stand_index] == "b" and i > 2:
                    continue

                elif i <= 4:
                    self.width[f"{stand_index}_{self.stand_types[stand_index]}{i}"] = self.stand_data["width"][stand_index]
                    self.height[f"{stand_index}_{self.stand_types[stand_index]}{i}"] = self.stand_data["height"][stand_index]

                else:
                    self.width[f"{stand_index}_{self.stand_types[stand_index]}{i}"] = self.stand_data["height"][stand_index]
                    self.height[f"{stand_index}_{self.stand_types[stand_index]}{i}"] = self.stand_data["width"][stand_index]


    def generate_open_sides(self) -> None:
        self.open_sides = {}

        for stand_type in self.types:
            for number in range(1, self.settings.number_of_configs + 1):
                if stand_type == "r":
                    if number // 5 == 0:
                        self.open_sides[f"{stand_type}{number}"] = [number]

                    else:
                        self.open_sides[f"{stand_type}{number}"] = [number % 4 + 1]

                elif stand_type == "e":
                    dict_e = {1: [1, 2], 2: [2, 3], 3: [3, 4], 4: [1, 4],
                            5: [1, 4], 6: [1, 2], 7: [2, 3], 8: [3, 4]}

                    self.open_sides[f"{stand_type}{number}"] = dict_e[number]

                elif stand_type == "k":
                    if number // 5 == 0:
                        ret = [i for i in range(1, 5)]
                        ret.remove(number)

                        self.open_sides[f"{stand_type}{number}"] = ret

                    else:
                        ret = [i for i in range(1, 5)]
                        ret.remove(number % 4 + 1)

                        self.open_sides[f"{stand_type}{number}"] = ret

                elif stand_type == "b":
                    if number > 2:
                        break
                    
                    # All sides are open
                    self.open_sides[f"{stand_type}{number}"] = [i for i in range(1, 5)]


    def generate_preferences(self) -> None:
        self.pref_mat = {}
        for i in self.stand_indices:
                for j in self.stand_indices:
                    if i != j:
                        random_int = random.randint(1, 10000)

                        if random_int > 10000 * (1 - self.settings.percentage_dist):
                            self.pref_mat[(str(i), str(j))] = -1

                        elif random_int > 9950 * (1 - self.settings.percentage_dist - self.settings.percentage_close):
                            self.pref_mat[(str(i), str(j))] = 1
        

    def generate_priority(self) -> None:
        # Randomly generate the priority matrix
        priority_set = [1, 2, 3, 4, 5]
        median = self.stand_data["area"].median()
        
        
        self.prio_mat = {str(key): max(priority_set) if self.stand_data["area"][key] > median 
                        else random.choice(priority_set[:-1]) for key in self.stand_indices}
            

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


def solve_model(fixed_structs: dict,
                settings: Settings,
                params: Params,
                placed_stand_coordinates: namedtuple = None) -> namedtuple:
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
    # Parameters
    alpha = 1
    g = 3
    distance_of_types = ["relation_matrix", 
                         "relation_matrix_big_m",  
                         "relation_matrix_max_stands"]
    
    U_smaller_equal_one = ["max_number_of_stands", 
                            "relation_matrix_max_stands",
                            "relation_matrix_big_m"]
    
    I = params.I.copy()

    # If ground truth not defined add it to the fixed structs
    # if "fixed_ground_truth" not in fixed_structs.keys():
    #     fixed_structs["fixed_ground_truth"] = {
    #         "x": settings.p_com[0],
    #         "y": settings.p_com[1],
    #         "width": 0,
    #         "height": 0,
    #         "check": False, # Whether it has to be checked for open sides
    #         "open_sides": [] # Which sides should be open 
    #     }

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
                "open_sides": params.open_sides[stand.split("_")[1]],
            } for stand in placed_stand_coordinates.x.keys()
        })

    # Extend I, the set of all objects with the fixed structs
    I.extend([key for key in fixed_structs.keys()])

    I_bigger_J, I_smaller_J, unique_stand_ids, relevant_IJ, negative_relevant_IJ, positive_relevant_IJ = [], [], [], [], [], []
    for i in I:
        if not i.startswith("fixed"):
                clean_i = i.split("_")[0]

        else:
            if i.startswith("fixed_stand"):
                clean_i = i.split("_")[2] 

            else:
                continue  

        unique_stand_ids.append(clean_i)

        for j in I:
            if not j.startswith("fixed"):
                clean_j = j.split("_")[0]

            else:
                if j.startswith("fixed_stand"):
                    clean_j = j.split("_")[2] 

                else:
                    continue 

            if (clean_i, clean_j) in params.pref_mat.keys():
                relevant_IJ.append((i, j))

                if int(clean_i) > int(clean_j):
                    I_bigger_J.append((i, j))
                
                elif int(clean_i) < int(clean_j):
                    I_smaller_J.append((i, j))

                if params.pref_mat[(clean_i, clean_j)] == -1:
                    negative_relevant_IJ.append((i, j))

                elif params.pref_mat[(clean_i, clean_j)] == 1:
                    positive_relevant_IJ.append((i, j))
    
    unique_stand_ids = sorted(list(set(unique_stand_ids)))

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

    width = params.width.copy()
    height = params.height.copy()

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
        d_x = model.addVars(relevant_IJ, lb=0, ub=settings.hall_width, vtype=GRB.CONTINUOUS, name="d_x")
        d_y = model.addVars(relevant_IJ, lb=0, ub=settings.hall_height, vtype=GRB.CONTINUOUS, name="d_y")
        selected = model.addVars(relevant_IJ, vtype=GRB.BINARY, name="selected") # 1 if i and j are selected else 0
        z_p = model.addVars(positive_relevant_IJ, lb=0, ub=settings.hall_width+settings.hall_height, vtype=GRB.CONTINUOUS, name="z_p")
        z_n = model.addVars(negative_relevant_IJ, lb=0, ub=settings.hall_width+settings.hall_height, vtype=GRB.CONTINUOUS, name="z_n")
            
    # OBJECTIVE FUNCTION
    if settings.of_type in ["relation_matrix", 
                            "relation_matrix_max_stands"]:
        model.setObjective((gp.quicksum((params.prio_mat[(i.split("_")[0] if not 
                                                            i.startswith("fixed_stand") else i.split("_")[2])] ** alpha * params.pref_mat[(i.split("_")[0] if not 
                                                            i.startswith("fixed_stand") else i.split("_")[2]), (j.split("_")[0] if not 
                                                            j.startswith("fixed_stand") else j.split("_")[2])] * z_p[i, j]) 
                                    for (i, j) in positive_relevant_IJ)) - 
                                    gp.quicksum((params.prio_mat[(i.split("_")[0] if not 
                                                            i.startswith("fixed_stand") else i.split("_")[2])] ** alpha * params.pref_mat[(i.split("_")[0] if not 
                                                            i.startswith("fixed_stand") else i.split("_")[2]), (j.split("_")[0] if not 
                                                            j.startswith("fixed_stand") else j.split("_")[2])] * z_n[i, j]) 
                                    for (i, j) in negative_relevant_IJ), 
                                    gp.GRB.MINIMIZE)
        
    elif settings.of_type == "max_number_of_stands":
        model.setObjective(gp.quicksum(U[i] for i in I), gp.GRB.MAXIMIZE)

    elif settings.of_type == "com_sum_x_y":
        model.setObjective(gp.quicksum((X[i] - settings.p_com[0]) + (Y[i] - settings.p_com[1]) for i in I
                                    if not i.startswith("fixed")), gp.GRB.MINIMIZE)  
    else:
        raise ValueError("Invalid objective function type")

    # CONSTRAINTS 
    I_without_fixed = [i for i in I if not i.startswith("fixed") or i.startswith("fixed_stand")]
    if settings.of_type in U_smaller_equal_one:
        model.addConstrs(gp.quicksum(U[i] for i in I_without_fixed if (i.split("_")[0] if not 
                                                            i.startswith("fixed_stand") else i.split("_")[2]) == str(u)) <= 1 
                                            for u in unique_stand_ids)
        
    else:
        model.addConstrs(gp.quicksum(U[i] for i in I_without_fixed if (i.split("_")[0] if not 
                                                            i.startswith("fixed_stand") else i.split("_")[2]) == str(u)) == 1 
                                        for u in unique_stand_ids)
            
    # Ensures that two items do not overlap
    # If item i and item j overlap, then the overlap[i,j] binary variable must be equal to 1
    for i in I:
        configI = i.split("_")[1]
        openSidesI = (params.open_sides[configI] 
                  if configI in params.open_sides.keys()
                  else fixed_structs[i]["open_sides"])
        
        if not i.startswith("fixed"):
            if 1 in openSidesI:
                X[i].lb = g

            if 2 in openSidesI:
                Y[i].lb = g

            model.addConstr(xw[i] == width[i] * U[i])
            model.addConstr(yh[i] == height[i] * U[i])

            if 3 in openSidesI:
                model.addConstr(X[i] + xw[i] <= (settings.hall_width - g))
                
            else:
                model.addConstr(X[i] + xw[i] <= settings.hall_width)

            if 4 in openSidesI:
                model.addConstr(Y[i] + yh[i] <= (settings.hall_height - g))
                
            else:
                model.addConstr(Y[i] + yh[i] <= settings.hall_height)

        for j in I:
            configJ = j.split("_")[1]
            openSidesJ = (params.open_sides[configJ] 
                if configJ in params.open_sides.keys() 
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

                if ((i,j) in relevant_IJ 
                    and settings.of_type in distance_of_types): 
                        model.addConstr(d_x[i,j] >= X[i] - X[j] + (xw[i] - xw[j])/2)
                        model.addConstr(d_x[i,j] >= X[j] - X[i] + (xw[j] - xw[i])/2) 
                        
                        model.addConstr(d_y[i,j] >= Y[i] - Y[j] + (yh[i] - yh[j])/2)
                        model.addConstr(d_y[i,j] >= Y[j] - Y[i] + (yh[j] - yh[i])/2)

    if settings.of_type in distance_of_types:
        model.addConstrs(selected[i, j] + 1 >= U[i] + U[j] 
                        for (i, j) in relevant_IJ)
        
        model.addConstrs(selected[i, j] <= U[i] 
                        for (i, j) in relevant_IJ)
        
        model.addConstrs(selected[i, j] <= U[j] 
                        for (i, j) in relevant_IJ)

        model.addConstrs(z_p[i, j] >= (settings.hall_width + settings.hall_height) * (1 - selected[i, j])
                        for (i, j) in positive_relevant_IJ)

        model.addConstrs(z_p[i, j] >= d_x[i, j] + d_y[i, j]
                        for (i, j) in positive_relevant_IJ)
        
        model.addConstrs(z_n[i, j] <= (settings.hall_width + settings.hall_height) * selected[i, j]
                        for (i, j) in negative_relevant_IJ)

        model.addConstrs(z_n[i, j] <= d_x[i, j] + d_y[i, j]
                        for (i, j) in negative_relevant_IJ)

    # OPTIMIZE
    model.optimize()

    # COMPUTE COMPUTING TIME
    computing_time = time.perf_counter() - starting_time

    # Status checking
    status = model.Status
    if status in (GRB.OPTIMAL, GRB.TIME_LIMIT):
        if model.ObjVal == math.inf:
            print("Time limit reached but no optimal solution was found.")
            sys.exit(1)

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

    used_stand_ids = sorted([stand.split('_')[0] if not stand.startswith('fixed') 
                          else stand.split('_')[2] for stand in used_stands])
    unused_stands = sorted(list(set(unique_stand_ids) - set(used_stand_ids)))

    if settings.of_type in U_smaller_equal_one:
        print(f"Unused stands: {unused_stands}")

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
                colors=params.colors,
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
                                            'unused_stands', 
                                            'model','X','Y','yh','xw','U','l','b'])

    solve_model_return = ReturnValues(ofv, 
                                      placed_stand_coordinates, 
                                      params.colors, 
                                      settings.hall_width, 
                                      settings.hall_height, 
                                      fixed_structs, 
                                      unused_stands,
                                      model, X, Y, yh, xw, U, l, b)
    
    return solve_model_return


def two_phase_opt(settings: Settings,
                  scnd_phase_of = "max_number_of_stands",
                  stand_types: dict = None,
                  preference: dict = None,
                  priority: dict = None) -> tuple[Params, namedtuple]:
    # Initialize variables
    params = Params(settings=settings,
                    stand_types=stand_types,
                    preference=preference,
                    priority=priority)
    params.change_I(type="big")
    
    # PHASE 1
    phase1_return = solve_model(params=params,
                                settings=settings,
                                fixed_structs=settings.fixed_structs)

    params.change_I(type="small")
    settings.of_type = scnd_phase_of

    # PHASE 2
    phase2_return = solve_model(params=params,
                                placed_stand_coordinates=phase1_return.placed_stand_coordinates,
                                settings=settings,
                                fixed_structs=phase1_return.fixed_structs)
    
    return params, phase1_return, phase2_return


def iterative_approach(settings: Settings,
                  scnd_phase_of = "max_number_of_stands",
                  stand_types: dict = None,
                  preference: dict = None,
                  priority: dict = None) -> namedtuple:
    '''
    1. initialize variables
    2. two_phase_opt with relation_matrix for both phases (use two_phase_opt for this)
    3. fix stands which fit in
    4. while (ofv gets better OR number of used stands increases):
        1. move_closer() with com objective function (adapt solve_model for this)

        2. add_smaller_stands() with relation matrix and U <= 1

        3. fix stands which fit in

        goto 4.1
    end

    Comment: This is just a starting point, not fully working. 
    '''
    params, phase1_return, phase2_return = two_phase_opt(settings=settings,
                                          scnd_phase_of=scnd_phase_of,
                                          stand_types=stand_types,
                                          preference=preference,
                                          priority=priority)
    
    move_closer(fixed_structs=phase2_return.fixed_structs,
                settings=settings,
                params=params,
                last_phase_return=phase2_return,
                scnd_last_phase_return=phase1_return)
    
    # params.change_I(list_of_indices=phase2_return.unused_stands)
    # settings.of_type = "relation_matrix_max_stands" # max_number_of_stands
    # phase3_return = solve_model(params=params,
    #                             placed_stand_coordinates=phase2_return.placed_stand_coordinates,
    #                             settings=settings,
    #                             fixed_structs=phase2_return.fixed_structs)


def fix_var(varOut, varIn, key):
    varOut[key].lb = varIn[key].X
    varOut[key].ub = varIn[key].X

    return varOut


def fix_ij_var(varOut, varIn, key, list_to_be_fixed):
    for j in list_to_be_fixed:
        if j != key:
            varOut[key, j].lb = varIn[key, j].X
            varOut[key, j].ub = varIn[key, j].X

    return varOut


def fix_ij_var_fs(varOut, varIn, key, list_to_be_fixed):
    for j in list_to_be_fixed:
        if j != key:
            varOut[key, j].lb = varIn[key.removeprefix("fixed_stand_"), j.removeprefix("fixed_stand_")].X
            varOut[key, j].ub = varIn[key.removeprefix("fixed_stand_"), j.removeprefix("fixed_stand_")].X

    return varOut


def unfix_var(varOut, key, ub):
    varOut[key].lb = 0
    varOut[key].ub = ub

    return varOut

def move_closer(fixed_structs: dict,
                settings: Settings,
                params: Params,
                last_phase_return: namedtuple,
                scnd_last_phase_return: namedtuple) -> namedtuple:
    '''
    -> Fix yh, xw, U[i] (those variables don't need to be restricted); l and b (those restrictions gotta be kept)
    -> Don't fix x and y coordinates of stands (such that they can move closer to each other)
    -> Don't put in any new stands
    -> Use com objective function either using the pom or distances between stands
    -> Adjuste solve_model to fit the problem

    Comment: This is just a starting point, not fully working.
    '''
    I = [i for i in last_phase_return.U.keys() if last_phase_return.U[i].X == 1]
    
    unique_stand_ids = [stand.split("_")[0] if not stand.startswith("fixed") else stand.split("_")[2] for stand in I]
    unique_stand_ids = sorted(list(set(unique_stand_ids)))

    width = params.width.copy()
    height = params.height.copy()

    # Extend I, the set of all objects with the fixed structs
    I.extend([key for key in fixed_structs.keys()])
    I_without_fixed = [i for i in I if i not in fixed_structs.keys()]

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
    
    for stand in last_phase_return.X.keys():
        if stand.startswith("fixed_stand") or not stand.startswith("fixed"):
            if last_phase_return.U[stand].X == 1:
                U = fix_var(varOut=U, varIn=last_phase_return.U, key=stand)
                l = fix_ij_var(varOut=l, varIn=last_phase_return.l, key=stand, list_to_be_fixed=I_without_fixed)
                b = fix_ij_var(varOut=b, varIn=last_phase_return.b, key=stand, list_to_be_fixed=I_without_fixed)
                yh = fix_var(varOut=yh, varIn=last_phase_return.yh, key=stand)
                xw = fix_var(varOut=xw, varIn=last_phase_return.xw, key=stand)

    other_stands = [stand for stand in I if stand.startswith("fixed_stand")]
    for stand_i in other_stands:
        l = fix_ij_var_fs(varOut=l, 
                          varIn=scnd_last_phase_return.l, 
                          key=stand_i, 
                          list_to_be_fixed=other_stands)
        
        b = fix_ij_var_fs(varOut=b, 
                          varIn=scnd_last_phase_return.b, 
                          key=stand_i, 
                          list_to_be_fixed=other_stands)

    # OBJECTIVE FUNCTION
    model.setObjective(gp.quicksum((X[i] - settings.p_com[0]) + (Y[i] - settings.p_com[1]) for i in I_without_fixed), gp.GRB.MINIMIZE) 

    # CONSTRAINTS
    g = 3
    # Ensures that two items do not overlap
    # If item i and item j overlap, then the overlap[i,j] binary variable must be equal to 1
    for i in I:
        configI = (i.split("_")[3] if i.startswith("fixed_stand") else i.split("_")[1])
        openSidesI = (params.open_sides[configI] 
                  if configI in params.open_sides.keys() 
                  else fixed_structs[i]["open_sides"])
        
        if 1 in openSidesI:
            X[i].lb = g

        if 2 in openSidesI:
            Y[i].lb = g

        if 3 in openSidesI:
            model.addConstr(X[i] + xw[i] <= (settings.hall_width - g))
            
        else:
            model.addConstr(X[i] + xw[i] <= settings.hall_width)

        if 4 in openSidesI:
            model.addConstr(Y[i] + yh[i] <= (settings.hall_height - g))
            
        else:
            model.addConstr(Y[i] + yh[i] <= settings.hall_height)

        for j in I:
            configJ = (j.split("_")[3] if j.startswith("fixed_stand") else j.split("_")[1])
            openSidesJ = (params.open_sides[configJ] 
                if configJ in params.open_sides.keys() 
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

    # Log the computing time
    starting_time = time.perf_counter()

    # OPTIMIZE
    model.optimize()

    # COMPUTE COMPUTING TIME
    computing_time = time.perf_counter() - starting_time

    # Status checking
    status = model.Status
    if status in (GRB.OPTIMAL, GRB.TIME_LIMIT):
        if model.ObjVal == math.inf:
            print("Time limit reached but no optimal solution was found.")
            sys.exit(1)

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

    used_stand_ids = sorted([stand.split('_')[0] if not stand.startswith('fixed') 
                          else stand.split('_')[2] for stand in used_stands])
    unused_stands = sorted(list(set(unique_stand_ids) - set(used_stand_ids)))

    print(f"Unused stands: {unused_stands}")

    width = params.width.copy()
    height = params.height.copy()

    # positions and dimensions
    x_values = {(stand if not stand.startswith('fixed') 
                 else stand.removeprefix('fixed_stand_')): X[stand].X 
                for stand in used_stands}
    
    y_values = {(stand if not stand.startswith('fixed') 
                 else stand.removeprefix('fixed_stand_')): Y[stand].X 
                for stand in used_stands}

    w_values = {(stand if not stand.startswith('fixed') 
                 else stand.removeprefix('fixed_stand_')): width[(stand if not stand.startswith('fixed') 
                 else stand.removeprefix('fixed_stand_'))] 
                for stand in used_stands}
    
    h_values = {(stand if not stand.startswith('fixed') 
                 else stand.removeprefix('fixed_stand_')): height[(stand if not stand.startswith('fixed') 
                 else stand.removeprefix('fixed_stand_'))] 
                for stand in used_stands}
    
    placedStandCoordinates = namedtuple("placedStandCoordinates", ["x", "y", "w", "h"])
    placed_stand_coordinates = placedStandCoordinates(x=x_values, 
                                                      y=y_values, 
                                                      w=w_values, 
                                                      h=h_values)

    if settings.plot_solution:
        plot_items(placed_stand_coordinates=placed_stand_coordinates,
                colors=params.colors,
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
                                            'unused_stands', 
                                            'model','X','Y','yh','xw','U','l','b'])

    solve_model_return = ReturnValues(ofv, 
                                      placed_stand_coordinates, 
                                      params.colors, 
                                      settings.hall_width, 
                                      settings.hall_height, 
                                      fixed_structs, 
                                      unused_stands,
                                      model, X, Y, yh, xw, U, l, b)
    
    return solve_model_return


def all_in_one(settings: Settings,
               stand_types: dict = None,
                preference: dict = None,
                priority: dict = None) -> namedtuple:
    '''
    Solves the model using only one phase, meaning it takes the whole data 
    and then optimizes the given problem.

    Parameters
    ----------
    settings : Settings
        Settings of the model

    Returns
    -------
    If multiple_solutions is None:
        ofv, x_values, y_values, w_values, h_values, colors, hall_width, hall_height

    If multiple_solutions is not None:
    tuple[list]
        ofv, x_values, y_values, w_values, h_values, colors, hall_width, hall_height
    '''
    # Initialize variables
    params = Params(settings=settings,
                    stand_types=stand_types,
                    preference=preference,
                    priority=priority)

    return solve_model(settings=settings,
                       params=params,
                       fixed_structs=settings.fixed_structs)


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
    results_directory = 'results'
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
    with open(os.path.join(results_directory, 
                           f'{time.strftime("%Y%m%d-%H%M%S")}.csv'), 
                           'w', 
                           newline='') as f:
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
    import pickle


    hall_height = 100
    hall_width = 150
    fixed_structs_json = "data/fixed_structs.json"
    hall_xlsx = "data/halls/hall_2.xlsx"

    # Define the settings
    settings = Settings(data_path=hall_xlsx,
                        time_limit=100,
                        number_of_configs=2,)
                        # fixed_structs_json=fixed_structs_json)

    # phase2_return = two_phase_opt(settings=settings,
    #                               scnd_phase_of="relation_matrix") # max_number_of_stands
    # all_in_one(settings=settings)
    iterative_approach(settings=settings,
                       scnd_phase_of="relation_matrix")
