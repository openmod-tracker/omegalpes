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

from matplotlib import pyplot as plt
from pulp import LpStatus, GUROBI_CMD, COIN_CMD
import pickle
import os
import cProfile

from omegalpes.energy.energy_nodes import EnergyNode
from omegalpes.energy.units.consumption_units import FixedConsumptionUnit
from omegalpes.energy.units.production_units import FixedProductionUnit, VariableProductionUnit, IdentificationVariableProductionUnit
from omegalpes.energy.units.storage_units import StorageUnit, WaterTank, IdentificationWaterTank, InitializationWaterTank
from omegalpes.general.optimisation.model import OptimisationModel
from omegalpes.general.time import TimeUnit
from omegalpes.general.plots import plt, plot_quantity, plot_node_energetic_flows
from omegalpes.general.utils import save_energy_flows
from omegalpes.general.optimisation.elements import Objective


def ballon_solaire_backup(load_profile, loss_profile, production_p, energy_profile,
                           emax_storage, emin_storage,
                           horizon, time_step, alpha):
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

    # global model, time, load, loss, production, storage, back_up, node

    # Create an empty model
    model = OptimisationModel(name='example')  # Optimisation model
    time = TimeUnit(start='01/01/2018', periods=horizon, dt=time_step/60)  # Study on a day, hour
    # Create the load - The load profile is known
    load = FixedConsumptionUnit(time, 'load', p=load_profile)
    # load.u.value = u_load
    # Create the losses - modelled as a consumption
    loss = FixedConsumptionUnit(time, 'loss', p=loss_profile)
    # Create the production unit - The production profile is unknown
    production = FixedProductionUnit(time, 'production', p=production_p)
    # Create back-up
    back_up = VariableProductionUnit(time, 'back_up', pmin = 0, pmax=1.)
    # Create the storage
    storage = InitializationWaterTank(time, name='water_tank', soc_min = 0, measurement=energy_profile,
                        soc_max= emax_storage/emax_storage, capacity= 90.512, ef_is_e0 = False)#,
    storage.min_energy_abs()
    # Create the energy node and connect units
    node = EnergyNode(time, 'energy_node')
    # Add the energy node to the model
    node.connect_units(load, loss, production, storage, back_up)  # Connect all units on the same energy node
    model.add_nodes(node)
    # Optimisation process
    model.writeLP('C:/Users/brugeron/Dimosim/OMEGAlpes/examples/optim_models/Initialization_Test.lp')
    model.solve_and_update()
    return model, time, load, loss, production, storage, back_up, node


def print_results():
    """
        *** This function print the optimisation result:
                - The optimal capacity

            And plot the power curves :
            Figure 1 :
                - Power consumed by the storage, labelled 'Storage'
                - Power consumed by the load, labelled 'Load'
                - Power delivered by the production unit, labelled 'Production'
            Figure 2 :
                - The state of charge of the storage unit
    """

    if LpStatus[MODEL.status] == 'Optimal':
        print("\n - - - - - OPTIMISATION RESULTS - - - - - ")

        # Show the graph
        # Power curves
        plot_node_energetic_flows(NODE)
        # SOC curve
        plot_quantity(TIME, STORAGE.e)
        plt.xlabel('Time (h)')
        plt.ylabel('Energy (kWh)')
        plt.title('Storage temperature')
        plt.show()

        plot_quantity(TIME, BACK_UP.p)
        plt.xlabel('Time (h)')
        plt.ylabel('Power (kW)')
        plt.title('Backup usage')
        plt.show()

    elif LpStatus[MODEL.status] == 'Infeasible':
        print("Sorry, the optimisation problem has no feasible solution !")

    elif LpStatus[MODEL.status] == 'Unbounded':
        print("The cost function of the optimisation problem is unbounded !")

    elif LpStatus[MODEL.status] == 'Undefined':
        print("Sorry, a feasible solution has not been found (but may exist). "
              "PuLP does not manage to interpret the solver's output, "
              "the infeasibility of the MILP problem may have been "
              "detected during presolve.")

    else:
        print("Sorry, the optimisation problem has not been solved.")


if __name__ == '__main__':
    # OPTIMIZATION PARAMETERS #
    WORK_PATH = os.getcwd()
    import pandas as pd

    path = 'C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control'

    optim_time_step = 60
    database = pd.DataFrame.from_csv(path + '/database.csv', sep=';')

    rho_water = 1000  # kg*/m3
    cp_water = 4186 / 3600  # [Wh/kg.K]
    storage_min_temperature = 57.5 + 273.15  # K
    storage_max_temperature = 90 + 273.15  # K

    (storage_Emin, storage_Emax) = round(storage_min_temperature * rho_water * cp_water * 0.2 / 1000, 3), \
                                   round(storage_max_temperature * rho_water * cp_water * 0.2 / 1000, 3)

    backup_normalized = 97649.0049
    availability_normalized = 402

    # à modifier à chaque reprise
    new_load_signal = 3795
    new_production_signal = 0
    thermal_loss = 175

    residu = 0

    path = 'C:/Users/brugeron/Dimosim/OMEGAlpes/examples/results'
    d = {}
    df = pd.DataFrame(data = d)
    df.to_csv(path + '/results.csv', sep=';')

    for i in range(int(len(database.values)/24)):
        print(i)
        j1= i*24
        j2 = (i+1)*24
        real_load = list(database.values[j1:j2, 0])
        real_production = list(database.values[j1:j2, 1])
        energy_profile = list(database.values[j1:j2, 2])
        real_thermal_losses = list(database.values[j1:j2, 3])

        # horizon = round(24*3 * 60/optim_time_step)
        horizon = len(real_production)

        alpha = 0.7

        MODEL, TIME, LOAD, LOSS, PRODUCTION, STORAGE, BACK_UP, NODE \
            = ballon_solaire_backup(load_profile=real_load,
                                    loss_profile=real_thermal_losses,
                                    production_p=real_production,
                                    energy_profile=energy_profile,
                                    emin_storage=storage_Emin,
                                    emax_storage=storage_Emax,
                                    horizon=horizon,
                                    time_step=optim_time_step,
                                    alpha = alpha)

        optim_result = list(STORAGE.e.value.values())[-1]
        measurement = energy_profile[-1]

        residu += (optim_result - measurement) ** (2)


    residu = (residu / len(database.values)/24) ** (1/2)

    print('test')
