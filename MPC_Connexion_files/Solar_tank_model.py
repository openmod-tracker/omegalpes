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
import pandas as pd

from omegalpes.energy.energy_nodes import EnergyNode
from omegalpes.energy.units.consumption_units import FixedConsumptionUnit, VariableConsumptionUnit
from omegalpes.energy.units.production_units import FixedProductionUnit, VariableProductionUnit
from omegalpes.energy.units.storage_units import StorageUnit, WaterTank
from omegalpes.general.optimisation.model import OptimisationModel, Quantity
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

    horizon = len(args[0])

    for i in range(horizon):
        T.append(T[i - 1] + args[0][i - 1] - args[3] * UA * (T[i - 1] - args[2]))
        error_list.append((T[i] - args[1][i]) ** 2)

    return math.sqrt(sum(error_list) / horizon)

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
    time = TimeUnit(start='01/01/2018', periods=horizon, dt=time_step / 60) # Study on a day, hour
    model = OptimisationModel(time = time, name='example')  # Optimisation model
    model.verbose = False

    # Create the load - The load profile is known
    load = FixedConsumptionUnit(time, 'load', p=load_profile)
    # load.u.value = u_load
    # Create the losses - modelled as a consumption
    loss = VariableConsumptionUnit(time, 'loss', pmin=0, pmax= 20.)

    # Create the production unit - The production profile is unknown
    production = FixedProductionUnit(time, 'production', p=production_p)
    # Create back-up
    back_up = VariableProductionUnit(time, 'back_up', pmin=back_up_power, pmax=back_up_power)
    # Create the storage
    storage = WaterTank(time, name='water_tank', ref_min=emin_storage/emax_storage, consumption_unit=u_load, soc_min = 0,
                        soc_max= emax_storage/emax_storage, e_0=einit_storage, capacity=emax_storage, ef_is_e0 = False)#,

    if indicator_mode == 'availability':
        back_up.minimize_time_of_use(weight=alpha)

        min_unavailability = Objective(name='min_unavailability',
                                       exp='lpSum({0}_thr[t] for t in time.I)'
                                       .format(storage.name, emin_storage), weight=(1 - alpha),
                                       parent=storage)
        setattr(storage, "min_unavailability", min_unavailability)
        del storage.def_is_load

    else:
        back_up.minimize_production(weight=alpha)

        min_discomfort = Objective(name='min_discomfort',
                                       exp='lpSum({0}_is_load[t] for t in time.I)'
                                       .format(storage.name, load.name), weight=1 - alpha,
                                       parent=storage)
        setattr(storage, "min_discomfort", min_discomfort)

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
    model.solve_and_update(PULP_CBC_CMD(fracGap = 0.1, options=['sec','45']))

    return model, time, load, loss, production, storage, back_up, node

def fracgap_ballon_solaire(load_profile, production_p, back_up_power,
                           emax_storage, emin_storage, einit_storage, external_temperature, thermal_loss, energy2temperature,
                           horizon, time_step, alpha, u_load, indicator_mode, fracgap, sec_time):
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

    time = TimeUnit(start='01/01/2018', periods=horizon, dt=time_step/60)
    model = OptimisationModel(name='example', time = time)  # Optimisation model  # Study on a day, hour
    model.verbose = False

    # Create the load - The load profile is known
    load = FixedConsumptionUnit(time, 'load', p=load_profile)
    # load.u.value = u_load
    # Create the losses - modelled as a consumption
    loss = VariableConsumptionUnit(time, 'loss', pmin=0., pmax= 1.)
    del loss.on_off_max
    del loss.on_off_min

    # Create the production unit - The production profile is unknown
    production = FixedProductionUnit(time, 'production', p=production_p)
    # Create back-up
    back_up = VariableProductionUnit(time, 'back_up', pmin=back_up_power, pmax=back_up_power)

    # Create the storage
    storage = WaterTank(time, name='water_tank', ref_min=emin_storage/emax_storage, consumption_unit=u_load,
                        soc_max= emax_storage/emax_storage, e_0=einit_storage, capacity=emax_storage, ef_is_e0 = False)#,
    del storage.def_max_charging
    del storage.def_max_discharging

    if indicator_mode == 'availability':
        back_up.minimize_production(weight = alpha)
        min_unavailability = Objective(name='min_unavailability',
                                       exp='lpSum({0}_thr[t] for t in time.I)'
                                       .format(storage.name), weight=(1. - alpha)/10,
                                       parent=storage)
        setattr(storage, "min_unavailability", min_unavailability)

        del storage.is_load
        del storage.below_area
        del storage.def_is_load
        del storage.def_below_area_one_inf
        del storage.def_below_area_one_sup
        del storage.def_below_area_zero_inf
        del storage.def_below_area_zero_sup

    else:
        back_up.minimize_production(weight=alpha)

        min_discomfort = Objective(name='min_discomfort',
                                       exp='lpSum({0}_is_load[t] for t in time.I)'
                                       .format(storage.name, load.name), weight=1. - alpha,
                                       parent=storage)
        setattr(storage, "min_discomfort", min_discomfort)


    calc_p_loss = DynamicConstraint(exp_t='{0}_p[t] == {3} * ({1}_e[t]*{4} - {2})'.format(loss.name, storage.name, external_temperature, thermal_loss, energy2temperature),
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
    model.solve_and_update(PULP_CBC_CMD(fracGap = fracgap, options=['sec', sec_time]))

    return model, time, load, loss, production, storage, back_up, node

def water_tank_noconstraint_charge(load_profile, production_p, back_up_power,
                           emax_storage, emin_storage, einit_storage, external_temperature, thermal_loss, energy2temperature,
                           horizon, time_step, alpha, u_load, indicator_mode, fracgap, sec_time):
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

    time = TimeUnit(start='01/01/2018', periods=horizon, dt=time_step/60)
    model = OptimisationModel(name='example', time = time)  # Optimisation model  # Study on a day, hour
    model.verbose = False

    # Create the load - The load profile is known
    load = FixedConsumptionUnit(time, 'load', p=load_profile)
    # load.u.value = u_load
    # Create the losses - modelled as a consumption
    loss = VariableConsumptionUnit(time, 'loss', pmin=0., pmax= 1.)

    # Create the production unit - The production profile is unknown
    production = FixedProductionUnit(time, 'production', p=production_p)
    # Create back-up
    back_up = VariableProductionUnit(time, 'back_up', pmin=back_up_power, pmax=back_up_power)

    # Create the storage
    storage = WaterTank(time, name='water_tank', ref_min=emin_storage/emax_storage, consumption_unit=u_load, pc_max=10., pd_max=10.,
                        soc_max= emax_storage/emax_storage, e_0=einit_storage, capacity=emax_storage, ef_is_e0 = False)#,

    if indicator_mode == 'availability':
        back_up.minimize_production(weight = alpha)
        min_unavailability = Objective(name='min_unavailability',
                                       exp='lpSum({0}_thr[t] for t in time.I)'
                                       .format(storage.name), weight=1. - alpha,
                                       parent=storage)
        setattr(storage, "min_unavailability", min_unavailability)

        del storage.is_load
        del storage.below_area
        del storage.def_is_load
        del storage.def_below_area_one_inf
        del storage.def_below_area_one_sup
        del storage.def_below_area_zero_inf
        del storage.def_below_area_zero_sup

    else:
        back_up.minimize_production(weight=alpha)

        min_discomfort = Objective(name='min_discomfort',
                                       exp='lpSum({0}_is_load[t] for t in time.I)'
                                       .format(storage.name, load.name), weight=1. - alpha,
                                       parent=storage)
        setattr(storage, "min_discomfort", min_discomfort)


    calc_p_loss = DynamicConstraint(exp_t='{0}_p[t] == {3} * ({1}_e[t]*{4} - {2})'.format(loss.name, storage.name, external_temperature, thermal_loss, energy2temperature),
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
    model.solve_and_update(PULP_CBC_CMD(fracGap = fracgap, options=['sec', sec_time]))

    return model, time, load, loss, production, storage, back_up, node

def water_tank_continuousbacckup(load_profile, production_p, back_up_power,
                           emax_storage, emin_storage, einit_storage, external_temperature, thermal_loss, energy2temperature,
                           horizon, time_step, alpha, u_load, indicator_mode, fracgap, sec_time):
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

    time = TimeUnit(start='01/01/2018', periods=horizon, dt=time_step/60)
    model = OptimisationModel(name='example', time = time)  # Optimisation model  # Study on a day, hour
    model.verbose = False

    # Create the load - The load profile is known
    load = FixedConsumptionUnit(time, 'load', p=load_profile)
    # load.u.value = u_load
    # Create the losses - modelled as a consumption
    loss = VariableConsumptionUnit(time, 'loss', pmin=0., pmax= 1.)

    # Create the production unit - The production profile is unknown
    production = FixedProductionUnit(time, 'production', p=production_p)
    # Create back-up
    back_up = VariableProductionUnit(time, 'back_up', pmin=0., pmax=back_up_power)

    # Create the storage
    storage = WaterTank(time, name='water_tank', ref_min=emin_storage/emax_storage, consumption_unit=u_load,
                        soc_max= emax_storage/emax_storage, e_0=einit_storage, capacity=emax_storage, ef_is_e0 = False)#,
    # del storage.def_max_charging
    # del storage.def_max_discharging

    if indicator_mode == 'availability':
        back_up.minimize_production(weight = alpha)
        min_unavailability = Objective(name='min_unavailability',
                                       exp='lpSum({0}_thr[t] for t in time.I)'
                                       .format(storage.name), weight=1. - alpha,
                                       parent=storage)
        setattr(storage, "min_unavailability", min_unavailability)

        del storage.is_load
        del storage.below_area
        del storage.def_is_load
        del storage.def_below_area_one_inf
        del storage.def_below_area_one_sup
        del storage.def_below_area_zero_inf
        del storage.def_below_area_zero_sup

    else:
        back_up.minimize_production(weight=alpha)

        min_discomfort = Objective(name='min_discomfort',
                                       exp='lpSum({0}_is_load[t] for t in time.I)'
                                       .format(storage.name, load.name), weight=1. - alpha,
                                       parent=storage)
        setattr(storage, "min_discomfort", min_discomfort)


    calc_p_loss = DynamicConstraint(exp_t='{0}_p[t] == {3} * ({1}_e[t]*{4} - {2})'.format(loss.name, storage.name, external_temperature, thermal_loss, energy2temperature),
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
    model.solve_and_update(PULP_CBC_CMD(fracGap = fracgap, options=['sec', sec_time]))

    return model, time, load, loss, production, storage, back_up, node

def water_tank_av_area_indicator(load_profile, production_p, back_up_power,
                           emax_storage, emin_storage, einit_storage, external_temperature, thermal_loss, energy2temperature,
                           horizon, time_step, alpha, u_load, indicator_mode, fracgap, sec_time):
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

    time = TimeUnit(start='01/01/2018', periods=horizon, dt=time_step/60)
    model = OptimisationModel(name='example', time = time)  # Optimisation model  # Study on a day, hour
    model.verbose = True

    # Create the load - The load profile is known
    load = FixedConsumptionUnit(time, 'load', p=load_profile)
    # load.u.value = u_load
    # Create the losses - modelled as a consumption
    loss = VariableConsumptionUnit(time, 'loss', pmin=0., pmax= 1.)
    del loss.on_off_min
    del loss.on_off_max

    # Create the production unit - The production profile is unknown
    production = FixedProductionUnit(time, 'production', p=production_p)
    # Create back-up
    back_up = VariableProductionUnit(time, 'back_up', pmin=back_up_power, pmax=back_up_power)

    # Create the storage
    storage = WaterTank(time, name='water_tank', ref_min=emin_storage/emax_storage, consumption_unit=u_load,
                        soc_max= emax_storage/emax_storage, e_0=einit_storage, capacity=emax_storage, ef_is_e0 = False)#,

    del storage.def_max_charging
    del storage.def_max_discharging

    if indicator_mode == 'availability':
        back_up.minimize_production(weight = alpha)
        min_unavailability = Objective(name='min_unavailability',
                                       exp='lpSum({0}_below_area[t] for t in time.I)'
                                       .format(storage.name), weight=(1. - alpha)/10,
                                       parent=storage)
        setattr(storage, "min_unavailability", min_unavailability)

        # del storage.is_load
        # del storage.below_area
        # del storage.def_is_load
        # del storage.def_below_area_one_inf
        # del storage.def_below_area_one_sup
        # del storage.def_below_area_zero_inf
        # del storage.def_below_area_zero_sup

    else:
        back_up.minimize_production(weight=1-alpha)

        storage.is_load = Quantity(name='is_load', opt=True,
                                   description='energy at t in the storage below the minimal value of discomfort',
                                   unit='kWh', vlen=time.LEN,
                                   lb=0, ub=storage.capacity, parent=storage)

        storage.def_is_load = DynamicConstraint(
            exp_t='{0}_is_load[t] == {0}_below_area[t]*{1}[t]'.format(storage.name, u_load),
            t_range='for t in time.I', name='def_is_load', parent=storage)

        min_discomfort = Objective(name='min_discomfort',
                                   exp='lpSum({0}_is_load[t] for t in time.I)'
                                   .format(storage.name, load.name), weight=1. - alpha/2,
                                   parent=storage)
        setattr(storage, "min_discomfort", min_discomfort)


    calc_p_loss = DynamicConstraint(exp_t='{0}_p[t] == {3} * ({1}_e[t]*{4} - {2})'.format(loss.name, storage.name, external_temperature, thermal_loss, energy2temperature),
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
    model.solve_and_update(PULP_CBC_CMD(fracGap = fracgap, options=['sec', sec_time]))

    return model, time, load, loss, production, storage, back_up, node

def ideal_water_tank(load_profile, production_p, back_up_power,
                           emax_storage, emin_storage, einit_storage, external_temperature, thermal_loss, energy2temperature,
                           horizon, time_step, alpha, u_load, indicator_mode, fracgap, sec_time):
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

    time = TimeUnit(start='01/01/2018', periods=horizon, dt=time_step/60)
    model = OptimisationModel(name='example', time = time)  # Optimisation model  # Study on a day, hour
    model.verbose = False

    # Create the load - The load profile is known
    load = FixedConsumptionUnit(time, 'load', p=load_profile)
    load.u_load = Quantity(name='u_load', value = u_load, opt = False,
                 description='energy at t in the storage below the minimal value of discomfort',
                 unit='kWh', vlen=time.LEN,
                 lb=0, ub=1, parent=load)
    # load.u.value = u_load
    # Create the losses - modelled as a consumption
    loss = VariableConsumptionUnit(time, 'loss', pmin=0., pmax= 2.)
    # del loss.on_off_max
    # del loss.on_off_min
    # Create the production unit - The production profile is unknown
    production = FixedProductionUnit(time, 'production', p=production_p)
    # Create back-up
    back_up = VariableProductionUnit(time, 'back_up', pmin=0., pmax=back_up_power)

    # Create the storage
    storage = WaterTank(time, name='water_tank', ref_min=emin_storage/emax_storage, consumption_unit=u_load,
                        soc_max= emax_storage/emax_storage, e_0=einit_storage, capacity=emax_storage, ef_is_e0 = False)#,
    # del storage.def_max_charging
    # del storage.def_max_discharging

    if indicator_mode == 'availability':
        back_up.minimize_production(weight = alpha)
        min_unavailability = Objective(name='min_unavailability',
                                       exp='lpSum({0}_below_area[t] for t in time.I)'
                                       .format(storage.name), weight=(1. - alpha)/10,
                                       parent=storage)
        setattr(storage, "min_unavailability", min_unavailability)

        # del storage.below_area
        # del storage.def_below_area_one_inf
        # del storage.def_below_area_one_sup
        # del storage.def_below_area_zero_inf
        # del storage.def_below_area_zero_sup

    else:
        back_up.minimize_production(weight=alpha)

        storage.is_load = Quantity(name='is_load', opt=True,
                 description='energy at t in the storage below the minimal value of discomfort',
                 unit='kWh', vlen=time.LEN,
                 lb=0, ub=storage.capacity, parent=storage)

        storage.def_is_load = DynamicConstraint(
            exp_t='{0}_is_load[t] == {0}_below_area[t]*{1}[t]'.format(storage.name, u_load),
            t_range='for t in time.I', name='def_is_load', parent=storage)

        min_discomfort = Objective(name='min_discomfort',
                                       exp='lpSum({0}_is_load[t] for t in time.I)'
                                       .format(storage.name, load.name), weight=(1. - alpha)/2,
                                       parent=storage)
        setattr(storage, "min_discomfort", min_discomfort)


    calc_p_loss = DynamicConstraint(exp_t='{0}_p[t] == {3} * ({1}_e[t]*{4} - {2})'.format(loss.name, storage.name, external_temperature, thermal_loss, energy2temperature),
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
    model.solve_and_update(PULP_CBC_CMD(fracGap = fracgap, options=['sec', sec_time]))

    return model, time, load, loss, production, storage, back_up, node

def print_results(MODEL, TIME, NODE, STORAGE, BACK_UP):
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

    with  open(
            "C:/Users/brugeron/Dimosim/OMEGAlpes/MPC_Connexion_files/area_indicator.txt",
            'rb') as file_:

        tosend = pickle.load(file_)
        alpha = tosend['alpha']
        infeasible = tosend['COUNT_INFEASIBLE_PROCESS']
        unbounded = tosend['COUNT_UNBOUNDED_PROCESS']
        undefined = tosend['COUNT_UNDEFINED_PROCESS']
        notsolved_opti = tosend['COUNT_NOTSOLVED_PROCESS_OPTI']
        notsolved_unopti = tosend['COUNT_NOTSOLVED_PROCESS_UNOPTI']

    path = 'C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control'
    csv_name = '/3days.csv'
    df = {}
    df = pd.DataFrame.from_csv(path + csv_name, sep=';')

    column_names = df.columns.values

    horizon = int(len(df.values))

    min_temperature = 60

    column_names[0] = "Tirage d'eau chaude sanitaire"
    column_names[1] = "Production solaire d'eau chaude sanitaire"
    column_names[2] = "Temperature moyenne au sein du ballon d'eau chaude solaire"
    column_names[3] = "Apport thermique du back-up"

    optim_load = list(df["Tirage d'eau chaude sanitaire"].values)
    optim_production = list(df["Production solaire d'eau chaude sanitaire"].values)

    # for i in range(horizon):
    #     optim_load[i] = round(optim_load[i], 3)
    #     optim_production[i] = round(optim_production[i], 3)

    rho_water = 1.  # kg/m3
    cp_water = 4186. / 3600.  # [kWh/kg.K]

    # OPTIMIZATION PARAMETERS #
    # WORK_PATH = os.getcwd()

    k = 10 / 60 / (rho_water * 0.2 * cp_water)

    optimization_horizon = round(horizon * 60 / 10)

    storage_min_temperature = 60 + 273.15  # K
    storage_max_temperature = 90 + 273.15  # K

    (storage_Emin, storage_Emax) = float(round(storage_min_temperature * rho_water * cp_water * 0.2, 1)), \
                                   float(round(storage_max_temperature * rho_water * cp_water * 0.2, 1))

    T_ext = 20. + 273.

    u_load = np.zeros(shape= horizon)
    for i in range(len(optim_load)):
        if optim_load[i] > 0.:
            u_load[i] = 1
        else:
            u_load[i] = 0

    u_load = u_load.tolist()
    energy2temperature = round(1/(rho_water * 0.2 * cp_water), 3)

    reduced_optim = False
    if reduced_optim == True:
        for i in range(len(optim_load)):
            optim_load[i] = round(optim_load[i], 1)
            optim_production[i] = round(optim_production[i], 1)

        is_init_inf = False

        if storage_Einit < storage_Emin:
            is_init_inf = True

        storage_Einit = int(storage_Einit)
        storage_Emin = int(storage_Emin)
        storage_Emax = int(storage_Emax)
        if storage_Einit == storage_Emin:
            if is_init_inf:
                storage_Einit -= 0.1
            else:
                storage_Einit += 0.

    temperature_profile = df["Temperature moyenne au sein du ballon d'eau chaude solaire"]
    # tank_temperature = round(tank_temperature)
    t_init = temperature_profile[0]
    storage_Einit = round(rho_water * 0.2 * cp_water * t_init, 1)
    # storage_Einit = 77.5

    thermal_loss = 1.4
    area = 2
    identification_result = round((thermal_loss*area)/1000,3)
    thr_listing = list()

    is_test_on = False

    if is_test_on == True:

        test_path = "C:/Users/brugeron/Dimosim/OMEGAlpes/MPC_Connexion_files/"
        csv_test_name = "TEST.csv"
        test_df = {}
        test_df = pd.DataFrame.from_csv(test_path + csv_test_name, sep=';')

        optim_load = list(test_df.values[:,0])
        optim_production = list(test_df.values[:,1])

        horizon = len(optim_load)

        u_load = np.zeros(shape=horizon)
        for i in range(len(optim_load)):
            if optim_load[i] > 0.:
                u_load[i] = 1
            else:
                u_load[i] = 0

        u_load = u_load.tolist()

        identification_result = 0.001

    alpha = 0.8

    MODEL, TIME, LOAD, LOSS, PRODUCTION, STORAGE, BACK_UP, NODE \
        = water_tank_av_area_indicator(load_profile=optim_load,
                                         production_p=optim_production,
                                         back_up_power=1.0,
                                         emin_storage=storage_Emin,
                                         emax_storage=storage_Emax,
                                         einit_storage=storage_Einit,
                                         external_temperature=int(T_ext),
                                         thermal_loss=identification_result,
                                         energy2temperature=energy2temperature,
                                         horizon=horizon,
                                         time_step=10,
                                         alpha=alpha,
                                         u_load=u_load,
                                         indicator_mode='usability',
                                         fracgap=0.01,
                                         sec_time='300')

    # print_results(MODEL, TIME, NODE, STORAGE, BACK_UP)

    # print_results()
    dimosim_below_area_list = (storage_Emin  - temperature_profile * rho_water * 0.2 * cp_water)
    dimosim_below_area = 0.
    dimosim_below_area_usa = 0.
    dimosim_thr = 0.
    dimosim_thr_usa = 0.

    for i in range(len(dimosim_below_area_list)):
        if dimosim_below_area_list[i] > 0:
            dimosim_thr += 1
            dimosim_thr += u_load[i]
            dimosim_below_area += dimosim_below_area_list[i]
            dimosim_below_area_usa += dimosim_below_area_list[i] * u_load[i]

    test = BACK_UP.p.value
    below_area = STORAGE.below_area.value
    thr = STORAGE.thr.value
    # is_load = STORAGE.is_load.value
    back_up_usage = 0.
    below_value = 0.
    below_value_usa = 0.
    thr_value = 0.
    is_load_value = 0.
    count_unav = 0.
    count_unusa = 0.

    for i in range(len(test)):
        back_up_usage += test[i]/6

    for i in range(len(test)):
        below_value_usa += below_area[i] * u_load[i]
        below_value += below_area[i]

        count_unav += thr[i]
        count_unusa += thr[i]*u_load[i]

    print("\nDimosim backup consumption: "+ str(round(df["Apport thermique du back-up"].sum() / 6, 3))+" kWh")
    print("Dimosim unavailability factor: " +str(round(dimosim_below_area, 3)) + " and Dimosim unusability factor: " + str(round(dimosim_below_area_usa,3)))
    print("\nDimosim count indicator -- Unavaibiliaty: " + str(round(dimosim_thr,3)) + " -- Unusability: " + str(round(dimosim_thr_usa, 3)))
    print("\nImaginary bakup consumption: " + str(round(back_up_usage, 3))+" kWh")
    print("\nImaginary unavailability factor: " +str(round(below_value, 3)) + " and Imaginary unusability factor: " + str(round(below_value_usa, 3)))
    print("Imaginary count indicator -- Unavaibiliaty: " + str(count_unav) + " -- Unusability: " + str(count_unusa))