#! usr/bin/env python3
#  coding=utf-8 #

"""
    ** This Module is an example of storage capacity optimisation.**

        This example describes a simple microgrid with :
            - A load profile known in advance
            - An adjustable production unit, with a maximum power limit
            - A storage system with power in charge and power in discharge

        The objective consists on minimizing the storage capacity.
"""

from pulp import LpStatus

from OMEGALPES.energy.energy_nodes import EnergyNode
from OMEGALPES.energy.units.consumption_units import FixedConsumptionUnit
from OMEGALPES.energy.units.production_units import VariableProductionUnit
from OMEGALPES.energy.units.storage_units import StorageUnit
from OMEGALPES.general.optimisation.model import OptimisationModel
from OMEGALPES.general.plots import plot_node_energetic_flows
from OMEGALPES.general.utils import save_energy_flows
from OMEGALPES.general.time import TimeUnit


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

    global model, time, load, production, storage, node

    # Create an empty model
    model = OptimisationModel(name='example')  # Optimisation model
    time = TimeUnit(start='01/01/2018', periods=24, dt=1)  # Study on a day, delta_t = 1h

    # Create the load - The load profile is known
    load = FixedConsumptionUnit(time, 'load', p=load_profile)

    # Create the production unit - The production profile is unknown
    production = VariableProductionUnit(time, 'production', pmax=production_pmax)

    # Create the storage
    storage = StorageUnit(time, name='storage', pc_max=storage_pcharge_max,
                          pd_max=storage_pdischarge_max)
    storage.minimize_capacity()  # Minimize the storage capacity

    # Create the energy node and connect units
    node = EnergyNode(time, 'energy_node')

    # Add the energy node to the model
    node.connect_units(load, production, storage)  # Connect all units on the same energy node
    model.add_nodes(node)  # Add node to the model

    # Optimisation process
    model.writeLP('optim_models\simple_storage_design.lp')
    model.solve_and_update()


def print_results():
    """
        *** This function print the optimisation result:
                - The optimal capacity

            And plot the power curves :
                - Power consumed by the storage, labelled 'Storage'
                - Power consumed by the load, labelled 'Load'
                - Power delivered by the production unit, labelled 'Production'
    """

    if LpStatus[model.status] == 'Optimal':
        print("\n - - - - - OPTIMISATION RESULTS - - - - - ")
        print(("The optimal storage capacity is {0} kWh".format(storage.capacity)))

        # Show the graph
        plot_node_energetic_flows(node)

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

    save_energy_flows('results\storage_design', node)
    print_results()

