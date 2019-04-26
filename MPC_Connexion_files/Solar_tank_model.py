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
from pulp import LpStatus, GUROBI_CMD, COIN_CMD, COINMP_DLL, PULP_CBC_CMD
import pickle
import os
import cProfile
import math
import numpy as np

from omegalpes.energy.energy_nodes import EnergyNode
from omegalpes.energy.units.consumption_units import FixedConsumptionUnit, VariableConsumptionUnit
from omegalpes.energy.units.production_units import FixedProductionUnit, VariableProductionUnit
from omegalpes.energy.units.storage_units import StorageUnit, WaterTank
from omegalpes.general.optimisation.model import OptimisationModel
from omegalpes.general.time import TimeUnit
from omegalpes.general.plots import plt, plot_quantity, plot_node_energetic_flows
from omegalpes.general.utils import save_energy_flows
from MPC_Connexion_files.MPC_Methods import  prediction_unit, identification_unit
from omegalpes.general.optimisation.elements import Objective
from omegalpes.general.optimisation.elements import DynamicConstraint

def UA_search_to_end(UA, *args):

    T = np.zeros(shape = len(args[1]))
    T[-1] = args[1][-1]
    error_list = np.zeros(shape = len(args[1]))
    error_list[-1] = 0
    horizon = len(args[1])

    for i in range(horizon):

        if i != 0:

            T[-i-1] = (T[-i] - args[0][-i-1] - args[3]*UA*args[2])/(1 - args[3]*UA)
            error_list[-i-1] = ((T[-i-1] - args[1][-i-1])**2)

    return math.sqrt(sum(error_list)/horizon)

def UA_search_from_start(UA, *args):

    T = list()
    T.append(args[1][0])

    error_list = list()
    error_list.append(0)

    horizon = len(args[1])

    for i in range(horizon):

        T.append(T[i-1] + args[0][i-1] - args[3] * UA*(T[i-1] - args[2]))
        error_list.append((T[i] - args[1][i])**2)

    return math.sqrt(sum(error_list)/horizon)

def UA_search_from_start_T_end(UA, args):

    T = list()
    T.append(args[1][0])

    error_list = list()
    error_list.append(0)

    horizon = len(args[0])

    for i in range(horizon):

        T.append(T[i-1] + args[0][i-1] - args[3] * UA*(T[i-1] - args[2]))
        error_list.append((T[i] - args[1][i])**2)

    return T[horizon]

def ballon_solaire_backup(load_profile, production_p, back_up_power,
                           emax_storage, emin_storage, einit_storage, external_temperature, thermal_loss, energy2temperature,
                           horizon, time_step, alpha, u_load, indicator_mode):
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
    loss = VariableConsumptionUnit(time, 'loss', pmin=0, pmax= 10.)

    # Create the production unit - The production profile is unknown
    production = FixedProductionUnit(time, 'production', p=production_p)
    # Create back-up
    back_up = VariableProductionUnit(time, 'back_up', pmin=back_up_power, pmax=back_up_power)
    back_up.minimize_time_of_use(weight = alpha)
    # Create the storage
    storage = WaterTank(time, name='water_tank', ref_min=emin_storage/emax_storage, consumption_unit=load.u,
                        soc_max= emax_storage/emax_storage, e_0=einit_storage, capacity=emax_storage, ef_is_e0 = False)#,

    if indicator_mode == 'availability':

        min_unavailability = Objective(name='min_unavailability',
                                       exp='lpSum({0}_thr[t] for t in time.I)'
                                       .format(storage.name, emin_storage), weight=(1 - alpha),
                                       parent=storage)
        setattr(storage, "min_unavailability", min_unavailability)
        # del storage.def_is_load

    else:

        min_discomfort = Objective(name='min_discomfort',
                                       exp='lpSum({0}_is_load[t] for t in time.I)'
                                       .format(storage.name, load.name), weight=1 - alpha,
                                       parent=storage)
        setattr(storage, "min_discomfort", min_discomfort)

    # lb = []
    # for i in range(horizon):
    #         lb.append(0)
    # storage.e.lb = lb

    calc_p_loss = DynamicConstraint(exp_t='{0}_p[t] == {3} * ({1}_e[t] * {4} - {2})'.format(loss.name, storage.name, external_temperature, thermal_loss, energy2temperature),
        t_range='for t in time.I', name='calc_p_loss')
    setattr(loss,"calc_p_loss", calc_p_loss)

    # Create the energy node and connect units
    node = EnergyNode(time, 'energy_node')

    # Add the energy node to the model
    node.connect_units(load, loss, production, storage, back_up)  # Connect all units on the same energy node
    model.add_nodes(node)

    # timeLimit – The number of seconds before forcing the solver to exit
    # fracGap – The fractional mip tolerance

    # Optimisation process
    model.writeLP('C:/Users/brugeron/Dimosim/OMEGAlpes/examples/optim_models/optimMPC.lp')
    model.solve_and_update(PULP_CBC_CMD(fracGap = 0.1, options=['sec','120']))

    return model, time, load, loss, production, storage, back_up, node

def fracgap_ballon_solaire(load_profile, production_p, back_up_power,
                           emax_storage, emin_storage, einit_storage, external_temperature, thermal_loss, energy2temperature,
                           horizon, time_step, alpha, u_load, indicator_mode, fracgap):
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
    loss = VariableConsumptionUnit(time, 'loss', pmin=0, pmax= 10.)

    # Create the production unit - The production profile is unknown
    production = FixedProductionUnit(time, 'production', p=production_p)
    # Create back-up
    back_up = VariableProductionUnit(time, 'back_up', pmin=back_up_power, pmax=back_up_power)
    back_up.minimize_time_of_use(weight = alpha)
    # Create the storage
    storage = WaterTank(time, name='water_tank', ref_min=emin_storage/emax_storage, consumption_unit=load.u,
                        soc_max= emax_storage/emax_storage, e_0=einit_storage, capacity=emax_storage, ef_is_e0 = False)#,

    if indicator_mode == 'availability':

        min_unavailability = Objective(name='min_unavailability',
                                       exp='lpSum({0}_thr[t] for t in time.I)'
                                       .format(storage.name, emin_storage), weight=(1 - alpha),
                                       parent=storage)
        setattr(storage, "min_unavailability", min_unavailability)
        # del storage.def_is_load

    else:

        min_discomfort = Objective(name='min_discomfort',
                                       exp='lpSum({0}_is_load[t] for t in time.I)'
                                       .format(storage.name, load.name), weight=1 - alpha,
                                       parent=storage)
        setattr(storage, "min_discomfort", min_discomfort)

    # lb = []
    # for i in range(horizon):
    #         lb.append(0)
    # storage.e.lb = lb

    calc_p_loss = DynamicConstraint(exp_t='{0}_p[t] == {3} * ({1}_e[t] * {4} - {2})'.format(loss.name, storage.name, external_temperature, thermal_loss, energy2temperature),
        t_range='for t in time.I', name='calc_p_loss')
    setattr(loss,"calc_p_loss", calc_p_loss)

    # Create the energy node and connect units
    node = EnergyNode(time, 'energy_node')

    # Add the energy node to the model
    node.connect_units(load, loss, production, storage, back_up)  # Connect all units on the same energy node
    model.add_nodes(node)

    # timeLimit – The number of seconds before forcing the solver to exit
    # fracGap – The fractional mip tolerance

    # Optimisation process
    model.writeLP('C:/Users/brugeron/Dimosim/OMEGAlpes/examples/optim_models/optimMPC.lp')
    model.solve_and_update(PULP_CBC_CMD(fracGap = fracgap))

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
        step_load = stored['LOAD_PROFILE']
        step_production = stored['SOLAR_PRODUCTION']
        step_tank_temperature = stored['T_PROFILE']
        step_backup = stored['BACKUP_PROFILE']
        alpha = stored['ALPHA']
        identification = stored['IDENTIFICATION']
        test = stored['COUNT_UNOPTIMAL_PROCESS']

    rho_water = 1000  # kg/m3
    cp_water = 4186 / 3600 / 1000  # [kWh/kg.K]
    optim_time_step = 10
    volume = 0.4

    # OPTIMIZATION PARAMETERS #
    # WORK_PATH = os.getcwd()

    k = optim_time_step / 60 / (rho_water * volume * cp_water)

    optimization_horizon = len(step_load)
    prediction_mode = 'naive'
    identification_mode = identification

    if prediction_mode == 'perfect':

        print('test')

    elif prediction_mode == 'naive':

        new_load_signal = 0.0
        if new_load_signal < 0:
            new_load_signal = 0
        else:
            new_load_signal = round(0.0, 3)

        new_backup_signal = 0

        if new_backup_signal < 0:
            new_backup_signal = 0
        else:
            new_backup_signal = round(0, 3)

        new_production_signal = 0

        if new_production_signal < 0:
            new_production_signal = 0
        else:
            new_production_signal = round(0/1000, 3)

        new_temperature = float(58.9+273.15)
        new_temperature = round(new_temperature, 3)

        newload = step_load[1:optimization_horizon]
        newload.append(new_load_signal)
        newproduction = step_production[1:optimization_horizon]
        newproduction.append(new_production_signal)
        new_tank_temperature = step_tank_temperature[1:optimization_horizon]
        new_tank_temperature.append(new_temperature)
        newbackup = step_backup[1:optimization_horizon]
        newbackup.append(new_backup_signal)

        stored['LOAD_PROFILE'] = newload
        stored['SOLAR_PRODUCTION'] = newproduction
        stored['T_PROFILE'] = new_tank_temperature
        stored['BACKUP_PROFILE'] = newbackup

        measurements = (step_load,
                        new_load_signal,
                        step_production,
                        new_production_signal)
    step = None

    prediction_result = prediction_unit(measurements, prediction_mode, step,
                                        optimization_horizon)

    optim_load = prediction_result[0]
    optim_production = prediction_result[1]

    T_ext = 20. + 273.15
    cst_min = np.zeros(shape=1)
    cst_min[0] = 2/1000
    cst_max = np.zeros(shape=1)
    cst_max[0] = 6/1000

    A = list()

    for i in range(optimization_horizon):
        def_a = k * (-step_load[i] + step_production[i] + step_backup[i])
        A.append(def_a)

    if identification_mode == 'T_0':

        identification_result = identification_unit(UA_search_from_start, A, step_tank_temperature, T_ext, k, cst_min,
                                                    cst_max, identification_mode)
        t_init = UA_search_from_start_T_end(identification_result.x[0], (A, step_tank_temperature, T_ext, k))

    elif identification_mode == 'T_end':

        identification_result = identification_unit(UA_search_to_end, A, step_tank_temperature, T_ext, k,
                                                    cst_min, cst_max, identification_mode)
        t_init = step_tank_temperature[-1]

    u_load = {}
    for i in range(len(optim_load)):
        if optim_load[i] > 0.:
            u_load[i] = 1
        else:
            u_load[i] = 0

    # tank_temperature = round(tank_temperature)

    storage_min_temperature = 60 + 273.15  # K
    storage_max_temperature = 90 + 273.15  # K

    (storage_Emin, storage_Emax) = round(storage_min_temperature * rho_water * cp_water * volume, 3), \
                                   round(storage_max_temperature * rho_water * cp_water * volume, 3)

    storage_Einit = rho_water * volume * cp_water * t_init
    storage_Einit = round(storage_Einit, 3)

    energy2temperature =  round(1/(rho_water*volume*cp_water), 3)
    identification_result = round(identification_result .x[0], 3)

    indicator_mode = 'usability'

    MODEL, TIME, LOAD, LOSS, PRODUCTION, STORAGE, BACK_UP, NODE \
        = ballon_solaire_backup(load_profile=optim_load,
                                production_p=optim_production,
                                back_up_power=2.,
                                emin_storage=storage_Emin,
                                emax_storage=storage_Emax,
                                einit_storage=storage_Einit,
                                external_temperature=T_ext,
                                thermal_loss=identification_result,
                                energy2temperature= energy2temperature,
                                horizon=optimization_horizon,
                                time_step=optim_time_step,
                                alpha=alpha,
                                u_load=u_load,
                                indicator_mode = indicator_mode)

    print_results()

    new_signal_float = (STORAGE.e.value[1]) / rho_water / volume / cp_water - 273.15
    # is_backup = BACK_UP.p.value[0]
    #
    # # Save energy flows into a CSV file
    # save_energy_flows(NODE, file_name=WORK_PATH + r'\results\storage_design')
    #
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