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
from omegalpes.energy.units.storage_units import StorageUnit, WaterTank, IdentificationWaterTank
from omegalpes.general.optimisation.model import OptimisationModel
from omegalpes.general.time import TimeUnit
from omegalpes.general.plots import plt, plot_quantity, plot_node_energetic_flows
from omegalpes.general.utils import save_energy_flows
from omegalpes.general.optimisation.elements import Objective


def ballon_solaire_backup(load_profile, loss_profile, production_p, backup_p,
                           emax_storage, emin_storage, einit_storage,
                           horizon, time_step, alpha, u_load):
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
    load.u.value = u_load
    # Create the losses - modelled as a consumption
    loss = FixedConsumptionUnit(time, 'loss', p=loss_profile)
    # Create the production unit - The production profile is unknown
    production = FixedProductionUnit(time, 'production', p=production_p)
    # Create back-up
    back_up = IdentificationVariableProductionUnit(time, 'back_up', measurement = backup_p, pmin = 0)
    back_up.min_power_abs()
    # Create the storage
    storage = IdentificationWaterTank(time, name='water_tank', soc_min = 0, measurement=backup_p,
                        soc_max= emax_storage/emax_storage, e_0=einit_storage, ef_is_e0 = False)#,
    # Create the energy node and connect units
    node = EnergyNode(time, 'energy_node')
    # Add the energy node to the model
    node.connect_units(load, loss, production, storage, back_up)  # Connect all units on the same energy node
    model.add_nodes(node)
    # Optimisation process
    model.writeLP('C:/Users/brugeron/Dimosim/OMEGAlpes/examples/optim_models/optimMPC.lp')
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

    # SIMULATION PARAMETERS #
    with  open("C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
               'rb') as file_:
        stored = pickle.load(file_)
        simu_time_step = stored['SIMU_TIME_STEP']
        optim_time_step = stored['OPTIM_STEP_TIME']
        horizon = stored['HORIZON']
        tank_loss_factor = stored['THERMAL_LOSS_FACTOR']
        temperature_loss = stored['TEMPERATURE_LOSS']
        inter_load = stored['INTER_LOAD']
        inter_prod = stored['INTER_PROD']
        inter_losses = stored['INTER_LOSS']
        real_load = stored['REAL_LOAD']
        real_production = stored['REAL_PROD']
        real_thermal_losses = stored['REAL_LOSS']
        tank_temperature = stored['STATE_OF_CHARGE']
        BACK_UP_POWER = stored['BACKUP_POWER']
        backup_measurement = stored['BACKUP_MEASUREMENT']
        volume = stored['VOLUME']

    u_load = {}

    for i in range(len(real_load)):
        if real_load[i] > 0.:
            u_load[i] = 1
        else:
            u_load[i] = 0

    # horizon = round(24*3 * 60/optim_time_step)
    horizon = len(real_production)
    rho_water = 1000  # kg*/m3
    cp_water = 4186 / 3600  # [Wh/kg.K]
    storage_min_temperature = 57.5 + 273.15  # K
    storage_max_temperature = 90 + 273.15  # K

    (storage_Emin, storage_Emax) = round(storage_min_temperature * rho_water * cp_water * volume / 1000, 3), \
                                   round(storage_max_temperature * rho_water * cp_water * volume / 1000, 3)

    backup_normalized = 97649.0049
    availability_normalized = 402

    # à modifier à chaque reprise
    new_load_signal = 3795
    new_production_signal = 0
    thermal_loss = 175

    # optim_load = step_load.copy()
    # optim_load[0] = new_load_signal
    # optim_production = step_production.copy()
    # optim_production[0] = new_production_signal
    # optim_losses = step_thermal_losses.copy()
    # optim_losses[0] = thermal_loss

    # tank_temperature_float = float(np.array(received[obj]['tank_temperature']['value']))
    # tank_temperature = round(tank_temperature_float, 0)

    storage_init_temperature = tank_temperature + 273.15
    storage_Einit = rho_water * volume * cp_water * storage_init_temperature / 1000
    storage_Einit = round(storage_Einit, 3)

    alpha = 0.7

    MODEL, TIME, LOAD, LOSS, PRODUCTION, STORAGE, BACK_UP, NODE \
        = ballon_solaire_backup(load_profile=real_load,
                                loss_profile=real_thermal_losses,
                                production_p=real_production,
                                backup_p=backup_measurement,
                                emin_storage=storage_Emin,
                                emax_storage=storage_Emax,
                                einit_storage=storage_Einit,
                                horizon=horizon,
                                time_step=optim_time_step,
                                alpha = alpha,
                                u_load = u_load)

    new_signal_float = (STORAGE.e.value[1]) / rho_water / volume / cp_water - 273.15
    is_backup = BACK_UP.p.value[0]

    # Save energy flows into a CSV file
    save_energy_flows(NODE, file_name=WORK_PATH + r'\results\storage_design')

    # # print_results()
    #
    # test = BACK_UP.p.value
    # below_area = STORAGE.below_area.value
    # is_load = STORAGE.is_load.value
    # back_up_usage = 0.
    # below_value = 0.
    # is_load_value = 0.
    # thr_usage = 0.
    #
    # for i in range(len(test)):
    #     back_up_usage += test[i]/6
    #
    # for i in range(len(test)):
    #     below_value += below_area[i]/6
    #
    # for i in range(len(test)):
    #     is_load_value += is_load[i]/6
    #
    # print('The back-up consumption value is ' + str(back_up_usage) + ' kWh')
    # print('The energy in the water tank is going ' + str(below_value) + ' times below the minimal value of discomfort')
    # print('is_load ' + str(is_load_value))