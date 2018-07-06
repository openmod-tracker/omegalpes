#! usr/bin/env python3
#  -*- coding: utf-8 -*-

"""
    ** This Module is an example of decision support for electricity grid_productions **

    The electrical system operator needs to decide whether to provide electricity from the grid_production A or B
    depending on their operating costs. The module includes :
     - A dwelling load with a fixed consumption profile
     - Two electricity grid_productions with variable operating costs

     The objective consists in minimizing the electricity grid_productions operating costs
"""

import os
import sys

from pulp import LpStatus, GUROBI_CMD
from OMEGALPES.energy.energy_nodes import EnergyNode
from OMEGALPES.energy.units.production_units import VariableProductionUnit
from OMEGALPES.energy.units.consumption_units import FixedConsumptionUnit
from OMEGALPES.general.optimisation.model import OptimisationModel
from OMEGALPES.general.time import TimeUnit
from OMEGALPES.general.plots import plot_quantity, plt


def main():

    global time, model, dwelling_consumption, grid_production_A, grid_production_B

    # Creating an empty model
    model = OptimisationModel(name='elec_prod_simple_example')

    # Creating the unit dedicated to time management, and importing time-dependent data
    time = TimeUnit(start='11/06/2018', periods=24, dt=1)
    building_cons_file = open("data/building_consumption_day.txt", "r")

    # Creating the dwelling consumption
    electrical_load = [c for c in map(float, building_cons_file)]
    dwelling_consumption = FixedConsumptionUnit(time, 'dwelling_consumption', energy_type='Electrical',
                                                p=electrical_load)

    # Creating the production units
    grid_production_A = VariableProductionUnit(time=time, name='grid_production_A', energy_type='Electrical',
                                               operating_cost=[1, 1, 1, 1, 4, 0, 3, 0, 0, 0, 0, 0, 0, 0,
                                                               0, 0, 0, 0, 0, 0, 0, 0, 0, 0])
    grid_production_B = VariableProductionUnit(time=time, name='grid_production_B', energy_type='Electrical',
                                               operating_cost=[2, 2, 1, 2, 2, 1, 2, 0, 0, 0, 0, 0, 0, 0,
                                                               0, 0, 0, 0, 0, 0, 0, 0, 0, 0])

    # Objective : Minimizing the part of the electrical load covered by the electrical production plants
    grid_production_A.minimize_operating_cost()
    grid_production_B.minimize_operating_cost()

    # Creating the energy nodes and connecting units
    elec_node = EnergyNode(time, 'elec_node', energy_type='Electrical')
    elec_node.connect_units(dwelling_consumption, grid_production_A, grid_production_B)

    # Adding the energy node to the model
    model.add_nodes(elec_node)

    # Optimisation process
    model.writeLP('optim_models\elec_prod_simple_example.lp')
    model.solve_and_update(GUROBI_CMD())  # Run optimization and update values


def print_results():
    """
        *** This function prints the optimisation result:
                - The dwelling consumption
                - The grid_production A
                - The grid_production B

            Then plots the power curves :
                - Consumption form the dwelling load, labelled 'dwelling consumption'
                - grid_productions A and B, labelled 'grid_production A' and 'grid_production B'
    """
    if LpStatus[model.status] == 'Optimal':
        print("\n - - - - - OPTIMIZATION RESULTS - - - - - ")
        print('Dwelling consumption = {0} kWh.'.format(dwelling_consumption.e))
        print('grid_production A production = {0} kWh'.format(grid_production_A.e))
        print('grid_production B production = {0} kWh'.format(grid_production_B.e))

        # Plot the figures
        fig1 = plt.figure(1)
        ax1 = plt.axes()
        legend1 = []

        plot_quantity(time, dwelling_consumption.p, fig1, ax1)
        legend1 += ['Dwelling consumption']

        plt.legend(legend1)

        fig2 = plt.figure(2)
        ax2 = plt.axes()
        legend2 = []

        plot_quantity(time, grid_production_A.p, fig2, ax2)
        legend2 += ['grid production A']

        plot_quantity(time, grid_production_B.p, fig2, ax2)
        legend2 += ['grid production B']

        plt.legend(legend2)

        plt.show()

    elif LpStatus[model.status] == 'Infeasible':
        print("Sorry, the problem is infeasible !")


if __name__ == "__main__":

    main()

    print_results()
