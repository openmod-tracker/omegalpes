# coding=utf-8 #

"""
** This Module is an example of storage capacity optimisation.**

    This example describes a simple microgrid with :
        - A load profile known in advance
        - An adjustable production unit, with a maximum power limit
        - A storage system with power in charge and power in discharge

    The objective consists on minimizing the storage capacity.
"""

from matplotlib import pyplot as plt
from pulp import *

from ENIGMa.energy.energy_nodes import EnergyNode
from ENIGMa.energy.units.consumption_units import FixedConsumptionUnit
from ENIGMa.energy.units.production_units import ProductionUnit
from ENIGMa.energy.units.storage_units import StorageUnit
from ENIGMa.general.optim_models import OptimisationModel
from ENIGMa.general.time import TimeUnit
from ENIGMa.general.utils import plotQuantity

# SIMULATION PARAMETERS #
load_profile = [4, 5, 6, 2, 3, 4, 7, 8, 13, 24, 18, 16, 17, 12, 20, 15, 17, 21, 25, 23, 18, 16, 13, 4]  # Load
production_pmax = 15  # Production
(storage_pcharge_max, storage_pdischarge_max) = 20, 20  # Storage

# Create an empty model
mgm = OptimisationModel(name='example')  # Optimization model
time = TimeUnit(TBEG='01/01 00:00', TEND='01/01 23:00', step='hour')  # Study on a day, hour steps

# Create the load - The load profile is known
load = FixedConsumptionUnit(time, 'load', p=load_profile)

# Create the production unit - The production profile is unknown
production = ProductionUnit(time, 'production', pmax=production_pmax)

# Create the storage
storage = StorageUnit(time, name='Storage', pc_max=storage_pcharge_max, pd_max=storage_pdischarge_max)
storage.minimize_capacity()  # Minimize the storage capacity

# Create the energy node and connect units
node = EnergyNode(time, 'energy_node')

# Add the energy node to the model
node.connect_units(load, production, storage)  # Connect all units on the same energy node and add to the model
mgm.addNode(time, node)

# Optimization process
mgm.writeLP('optim_models\simple_storage_design.lp')
print("\n - - - - - RUN OPTIMIZATION - - - - - ")
mgm.solve()
mgm.updateUnits()

# Print results
if LpStatus[mgm.status] == 'Optimal':
    print ("\n - - - - - OPTIMIZATION RESULTS - - - - - ")
    print(("The optimal storage capacity is {0} kWh".format(storage.emax)))

    # Show the graph
    fig = plt.figure()
    ax = plt.axes()
    legend = []

    plotQuantity(time, storage.p, fig, ax)
    legend += ['Storage']

    plotQuantity(time, load.p_in, fig, ax)
    legend += ['Load']

    plotQuantity(time, production.p_out, fig, ax)
    legend += ['Production']

    plt.title('Optimisation results')
    plt.xlabel('Time (hours)')
    plt.ylabel("Hourly mean power (kW)")
    plt.legend(legend)

    plt.show()

elif LpStatus[mgm.status] == 'Infeasible':
    print("Sorry, the optimization problem is infeasible !")
