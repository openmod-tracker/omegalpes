#! usr/bin/env python3
#  coding=utf-8 #

"""
    ** This Module is an example of storage capacity optimisation.**

        This example describes a simple microgrid with :
            - A load profile known in advance
            - An adjustable production unit, with a maximum power limit
            - A storage system with maximum charging and discharging power values

        The objective consists in minimizing the storage capacity.
"""

from matplotlib import pyplot as plt
from pulp import LpStatus

from ENIGMa.energy.energy_nodes import EnergyNode
from ENIGMa.energy.units.consumption_units import FixedConsumptionUnit
from ENIGMa.energy.units.production_units import ProductionUnit
from ENIGMa.energy.units.storage_units import StorageUnit
from ENIGMa.general.optim_models import OptimisationModel
from ENIGMa.general.time import TimeUnit
from ENIGMa.general.utils import plot_quantity


def main(load_profile, production_pmax, storage_pcharge_max, storage_pdischarge_max):
    """
    :param production_pmax: Maximal power delivered by the production unit [kW]
    :type production_pmax: float or int
    :param storage_pcharge_max: Maximal charging power for the storage [kW]
    :type storage_pcharge_max: float or int
    :param storage_pdischarge_max: Maximal discharging power for the storage [kW]
    :type storage_pdischarge_max: float or int
    :param load_profile: hourly load profile during a day
    :type load_profile: list of 24 float or int

    """

    global model, time, load, production, storage

    # Creating an empty model
    model = OptimisationModel(name='example')  # Optimisation model
    time = TimeUnit(TBEG='01/01 00:00', TEND='01/01 23:00', step='hour')  # Study on a day, hour
    # steps

    # Creating the load - The load profile is known
    load = FixedConsumptionUnit(time, 'load', p=load_profile)

    # Creating the production unit - The production profile is unknown
    production = ProductionUnit(time, 'production', pmax=production_pmax)

    # Creating the storage
    storage = StorageUnit(time, name='storage', pc_max=storage_pcharge_max,
                          pd_max=storage_pdischarge_max)

    #Objective : minimizing the storage capacity
    storage.minimize_capacity()

    # Creating the energy node and connecting units
    node = EnergyNode(time, 'energy_node')
    node.connect_units(load, production, storage)  # Connect all units on the same energy node

    # Adding the energy node to the model
    model.addNode(time, node)  # Add node to the model

    # Optimisation process
    model.writeLP('optim_models\simple_storage_design.lp')
    model.solve_and_update()


def print_results():
    """
        *** This function print the optimisation result:
                - The optimal capacity

            Then plot the power curves :
                - Power consumed by the storage, labelled 'Storage'
                - Power consumed by the load, labelled 'Load'
                - Power delivered by the production unit, labelled 'Production'
    """

    if LpStatus[model.status] == 'Optimal':
        print("\n - - - - - OPTIMISATION RESULTS - - - - - ")
        print(("The optimal storage capacity is {0} kWh".format(storage.emax)))

        # Show the graph
        fig = plt.figure()
        ax = plt.axes()
        legend = []

        plot_quantity(time, storage.p, fig, ax)
        legend += ['Storage']

        plot_quantity(time, load.p_in, fig, ax)
        legend += ['Load']

        plot_quantity(time, production.p_out, fig, ax)
        legend += ['Production']

        plt.title('Optimisation results')
        plt.xlabel('Time (hours)')
        plt.ylabel("Hourly mean power (kW)")
        plt.legend(legend)

        plt.show()

    elif LpStatus[model.status] == 'Infeasible':
        print("Sorry, the optimisation problem is infeasible !")


if __name__ == '__main__':
    # SIMULATION PARAMETERS #
    LOAD_PROFILE = [4, 5, 6, 2, 3, 4, 7, 8, 13, 24, 18, 16, 17, 12, 20, 15, 17, 21, 25,
                    23, 18, 16, 13, 4]  # Load
    PRODUCTION_P_MAX = 15  # Production
    (STORAGE_PC_MAX, STORAGE_PD_MAX) = 20, 20  # Storage

    main(load_profile=LOAD_PROFILE, production_pmax=PRODUCTION_P_MAX,
         storage_pcharge_max=STORAGE_PC_MAX, storage_pdischarge_max=STORAGE_PD_MAX)

    print_results()
