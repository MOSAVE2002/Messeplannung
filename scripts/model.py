import gurobipy as gp
from gurobipy import GRB
import pandas as pd
import matplotlib.pyplot as plt
import sys


def derive_params(stand_data: pd.DataFrame) -> tuple[list]:
    '''
    Function used to derive the data in the form the models needs from the input data.

    Parameters
    ----------
    stand_data : pd.DataFrame
        Input data

    Returns
    -------
    tuple
        wr, hr, colors
    '''
    # Derive model data from input data
    colors = stand_data['color']

    width = {str(key): value for key, value in stand_data['width'].items()}
    height = {str(key): value for key, value in stand_data['height'].items()}

    wr = {f"{key}_r": value for key, value in height.items()}
    wr.update(width)

    hr = {f"{key}_r": value for key, value in width.items()}
    hr.update(height)

    return wr, hr, colors


def solve_model(stand_data: pd.DataFrame, 
                             hall_width: int, 
                             hall_height: int,
                             output_info: bool = False,
                             collect_multiple_solutions: bool = False) -> tuple[list] | tuple[list[list]]:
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
    collect_multiple_solutions : bool
        Collect multiple solutions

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
    wr, hr, colors = derive_params(stand_data=stand_data)

    # Set of all stands; double the size of the stands because it also
    # Contains rotated stands
    I = wr.keys()

    # Create the Gurobi model
    model = gp.Model()

    # Set parameters
    model.setParam('OutputFlag', 1 if output_info else 0)

    # DECISION VARIABLES
    U = model.addVars(I, vtype=gp.GRB.BINARY, name="U") # Binary variable to indicate whether item i is used
    X = model.addVars(I, lb=0, ub=hall_width, vtype=GRB.INTEGER, name="X") # X location of item i
    Y = model.addVars(I, lb=0, ub=hall_height, vtype=GRB.INTEGER, name="Y") # Y location of item i

    # VARIABLES
    xw = model.addVars(I, lb=0, ub=max(wr.values()), vtype=GRB.INTEGER, name="xw") # width of item i based on orientation i chosen 
    yh = model.addVars(I, lb=0, ub=max(hr.values()), vtype=GRB.INTEGER, name="yh") # height of item i based on orientation i chosen
    
    # Define the binary variables to indicate whether two items overlap
    l = model.addVars(I, I, vtype=GRB.BINARY, name="l") # lij = 1 if i is left of j, 0 otherwise 
    b = model.addVars(I, I, vtype=GRB.BINARY, name="b") # bij = 1 if i is below j, 0 otherwise

    # OBJECTIVE FUNCTION
    model.setObjective(gp.quicksum(U[i] for i in I), gp.GRB.MAXIMIZE)

    # CONSTRAINTS
    model.addConstrs(xw[i] == wr[i] * U[i] for i in I) 
    model.addConstrs(yh[i] == hr[i] * U[i] for i in I)
                
    # Only one of non-rotated/rotated pair can be used
    model.addConstrs(U[i] + U[i + "_r"] <= 1 for i in I if "_r" not in i) 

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
    model.addConstr(sum([wr[i] * hr[i] * U[i] for i in I]) 
                    <= hall_width * hall_height)
    
    if collect_multiple_solutions:
        # Limit how many solutions to collect
        model.setParam(GRB.Param.PoolSolutions, 1024)
        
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

    if status != GRB.OPTIMAL:
        print('Optimization was stopped with status ' + str(status))
        sys.exit(1)

    if collect_multiple_solutions:
        # Print number of solutions stored
        nSolutions = model.SolCount
        print('Number of solutions found: ' + str(nSolutions))

        list_of_values = []

        # Iterate over different solutions and add values to the list_of_values
        for e in range(nSolutions):
            model.setParam(GRB.Param.SolutionNumber, e)

            # GET VARIABLES AND SOLUTION
            used_stands = [i for i in I if U[i].X == 1]
            ofv = model.PoolObjVal

            # positions and dimensions
            x_values = {int(i) if "_r" not in i else int(i[:-2]): X[i].X for i in used_stands}
            y_values = {int(i) if "_r" not in i else int(i[:-2]): Y[i].X for i in used_stands}
            w_values = {int(i) if "_r" not in i else int(i[:-2]): wr[i] for i in used_stands}
            h_values = {int(i) if "_r" not in i else int(i[:-2]): hr[i] for i in used_stands}

            list_of_values.append((ofv,
                                   x_values, 
                                   y_values, 
                                   w_values, 
                                   h_values, 
                                   colors, 
                                   hall_width, 
                                   hall_height))

        return list_of_values

    else:
        # GET VARIABLES AND SOLUTION
        used_stands = [i for i in I if U[i].X == 1]
        ofv = model.ObjVal

        # positions and dimensions
        x_values = {int(i) if "_r" not in i else int(i[:-2]): X[i].X for i in used_stands}
        y_values = {int(i) if "_r" not in i else int(i[:-2]): Y[i].X for i in used_stands}
        w_values = {int(i) if "_r" not in i else int(i[:-2]): wr[i] for i in used_stands}
        h_values = {int(i) if "_r" not in i else int(i[:-2]): hr[i] for i in used_stands}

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
