#! usr/bin/env python3
#  -*- coding: utf-8 -*-

"""
    To fill
"""
import sys
sys.path.append('..')

from pulp import LpStatus, GUROBI_CMD
from omegalpes.energy.energy_nodes import EnergyNode
from omegalpes.energy.units.consumption_units import VariableConsumptionUnit
from omegalpes.energy.units.conversion_units import ElectricalToHeatConversionUnit, HeatPump
from omegalpes.energy.units.storage_units import ThermoclineStorage, StorageUnit
from omegalpes.general.optimisation.model import OptimisationModel
from omegalpes.general.optimisation.elements import ExtDynConstraint
from omegalpes.general.time import TimeUnit
from omegalpes.general.plots import plot_quantity, plt, plot_node_energetic_flows
from omegalpes.general.utils import save_energy_flows
import csv

def main(nb_days=365, dt=1, lncmi_cons_config='free', storage_config=3, heat_pump_config=2, ill_on=True,
         lncmi_pmax=36000, annual_e_lncmi=35430000, p_min_for_export=2000, lncmi_power=24, nb_hp=1):
    """
    :param time_horizon: Duration of the study: 'week' or 'year'
    :type time_horizon: str
    :param lncmi_cons_config: LNCMI consumption, can be: 'free' or 'fixed' (that is to say power profiles of the previous year)
    :type lncmi_cons_config: str
    :param storage_config: Should be set to 1, 2, 3 or 4
    :type storage_config: int
    :param heat_pump_config: Should be set to 1, 2 or 3
    :type heat_pump_config_config: int
    :param ill_on: Indicates if the ill is on: True or not: False
    :type ill_on: bool
    :param lncmi_pmax: Maximal electrical power consumption for the LNCMI
    :type lncmi_pmax: int or float
    :param e_lncmi: Energy which has to be consumed by the LNCMI during the time range
    :type e_lncmi: int or float
    :param p_min_for_export: Minimal heating power required for the LNCMI to export
    :type p_min_for_export: int or float


    """

    global time, lncmi, heating_network_return, heat_pump, heat_node_aft_valve, \
        heat_node_aft_hp, heat_node_bef_valve, thermocline_storage, model, dissipation

    # --- OPTIMIZATION MODEL CREATION ---
    # Creating an empty model
    model = OptimisationModel(name='lncmi_model')

    # Creating the unit dedicated to time management
    periods = 24 / dt * nb_days
    time = TimeUnit(periods=periods, dt=dt)

    # --- LNCMI CREATION ---
    if lncmi_cons_config == 'fixed':
        lncmi_cons_file = open("data/lncmi_consumption_v6_10_min.txt")

        if lncmi_power == 24:
            lncmi_cons = [c for c in map(float, lncmi_cons_file)]
        elif lncmi_power == 30:
            lncmi_cons = [1.2 * c for c in map(float, lncmi_cons_file)]
        elif lncmi_power == 36:
            lncmi_cons = [1.5 * c for c in map(float, lncmi_cons_file)]
        else:
            raise ValueError("The LNCMI power should be 24 or 36.")

        new_p_lncmi = []
        if dt < 1:
            for p in lncmi_cons:
                new_p_lncmi += [p] * int(1 / (6 * dt))
        else:
            k = 0
            while k < len(lncmi_cons):
                new_p_lncmi.append(sum(lncmi_cons[k:k + 6]) / 6)
                k += 6

        lncmi_cons = new_p_lncmi
        lncmi = ElectricalToHeatConversionUnit(time, 'lncmi', pmax_in_heat=1,
                                               elec_to_heat_ratio=0.85,
                                               p_in_elec=lncmi_cons)

    elif lncmi_cons_config == 'free':
        lncmi = ElectricalToHeatConversionUnit(time, 'lncmi',
                                               pmax_in_elec=lncmi_pmax,
                                               pmax_in_heat=1,
                                               elec_to_heat_ratio=0.85)

        e_lncmi = annual_e_lncmi * periods / (8760 * dt)
        lncmi.elec_consumption_unit.set_energy_limits_on_time_period(
            e_min=e_lncmi, e_max=e_lncmi)

    else:
        raise ValueError("The lncmi consumption configuration should be free "
                         "or fixed and is set to {0}".format(lncmi_cons_config))

    # --- HEAT DISSIPATION CREATION ---
    # Importing Drac temperatures (hourly temperatures from 16/04/18 to 22/04/18)
    drac_temp_file = open("data/drac_temp.txt", "r")

    isere_max_temp = 29
    RHO = 998.30  # Water density at 20 °C [kg·m-3]
    cp = 4185.5  # Water specific heat at 15°C [J·kg-1·K-1]
    cp /= 1000  # Water specific heat at 15°C [kW.s·kg-1·K-1]
    MAX_FLOW_ILL_ON = 0.333  # Maximum water flow [m3.s-1] when the ILL is in operation
    # (about 4 months a year)
    MAX_FLOW_ILL_OFF = 0.5  # Maximum water flow [m3.s-1] when the ILL is not in operation.
    max_flow = MAX_FLOW_ILL_ON if ill_on else MAX_FLOW_ILL_OFF
    max_dissip_power = [RHO * cp * max_flow * (isere_max_temp - float(temp))
                        for temp in drac_temp_file]

    new_max_dissip_power = []
    for p in max_dissip_power:
        new_max_dissip_power += [p] * int(1 / dt)
    max_dissip_power = new_max_dissip_power

    dissipation = VariableConsumptionUnit(time, 'dissipation',
                                          pmax=max_dissip_power,
                                          energy_type='Heat')

    # --- STORAGE CREATION ---
    # Storage configurations
    if storage_config == 1:
        pc_max = 3333
        pd_max = pc_max
        capacity = 10000

    elif storage_config == 2:
        pc_max = 6666
        pd_max = pc_max
        capacity = 20000

    elif storage_config == 3:
        pc_max = 10000
        pd_max = pc_max
        capacity = 30000

    elif storage_config == 4:
        pc_max = 13333
        pd_max = pc_max
        capacity = 40000

    else:
        raise ValueError("The storage configuration should be 1, 2, 3 or 4 "
                         "and is set to {0}".format(storage_config))

    # Creating the Thermocline storage
    thermocline_storage = ThermoclineStorage(time, 'thermocline_storage',
                                             pc_max=pc_max, pd_max=pd_max,
                                             #pc_min=0.2 * pc_max, pd_min=0.2
                                             #  * pd_max,
                                             capacity=capacity, cycling=False)

    # --- HEAT PUMP CREATION ---
    if heat_pump_config == 1:       # Carrier CCIAG
        COP_HP = 3.25
        pmax_elec = 1140
        pmin_elec = 0.17 * pmax_elec
    elif heat_pump_config == 2:  # Carrier LST
        COP_HP = 3
        pmax_elec = 1260
        pmin_elec = pmax_elec / 6
    elif heat_pump_config == 3:  # Johnson LST
        COP_HP = 3.43
        pmax_elec = 1021
        pmin_elec = 0.2 * pmax_elec
    else:
        raise ValueError("The heat pump configuration should be 1, 2 or 3 and "
                         "is set to {0}".format(heat_pump_config))

    heat_pump_list = []
    heat_pump_cons_list = []
    heat_pump_prod_list = []

    for k in range(nb_hp):
        name = 'nb_{0}_heat_pump'.format(k+1)
        cmd = name + ' = HeatPump(time, "' + name + '", COP=COP_HP, ' \
                                                    'pmax_in_elec=pmax_elec,' \
                                                    'pmin_in_elec=pmin_elec)'
        exec(cmd)

        heat_pump_list.append(eval(name))
        heat_pump_cons_list.append(eval(name + '.heat_consumption_unit'))
        heat_pump_prod_list.append(eval(name + '.heat_production_unit'))


    # heat_pump = HeatPump(time, 'heat_pump', COP=COP_HP,
    #                      pmax_in_elec=nb_hp*pmax_elec,
    #                      pmin_in_elec=nb_hp*pmin_elec)

    # --- DISTRICT HEAT LOAD CREATION ---
    # Creating the district heat load
    heating_network_return = VariableConsumptionUnit(time,
                                                     'heating_network_return',
                                                     energy_type='Heat')

    # --- HEAT NODES CREATION ---
    # Creating the heat node for the energy flows
    heat_node_bef_valve = EnergyNode(time, 'heat_node_bef_valve',
                                     energy_type='Heat')
    heat_node_aft_valve = EnergyNode(time, 'heat_node_aft_valve',
                                     energy_type='Heat')
    heat_node_aft_hp = EnergyNode(time, 'heat_node_aft_hp',
                                  energy_type='Heat')

    # Connecting units to the nodes
    heat_node_bef_valve.connect_units(lncmi.heat_production_unit, dissipation)
    heat_node_bef_valve.export_to_node(heat_node_aft_valve)  #
    # Export
    # after
    # the valve 1
    cst_exp = '{0}_heat_prod_p[t] >= {1} * heat_node_bef_valve_is_exporting_to_heat_node_aft_valve[t]'\
        .format(lncmi.name, p_min_for_export)
    heat_node_bef_valve.export_min = ExtDynConstraint(cst_exp,
                                                      t_range='for t in time.I',
                                                      parent=heat_node_bef_valve)
    heat_node_aft_valve.connect_units(thermocline_storage, *heat_pump_cons_list)
    heat_node_aft_hp.connect_units(heating_network_return, *heat_pump_prod_list)

    # --- OBJECTIVE CREATION ---
    # Objective : Minimizing the part of the heat load covered by the heat production plants
    dissipation.minimize_consumption()

    # --- ADDING ALL UNITS TO THE OPTIMIZATION MODEL ---
    model.add_nodes(heat_node_bef_valve, heat_node_aft_valve, heat_node_aft_hp)

    # Writing into lp file
    model.writeLP('optim_models\lncmi_return_recovery.lp')

    # --- SOLVING AND UPDATING ---
    model.solve_and_update(GUROBI_CMD())  # Run optimization and update values


def print_results():
    """
# TODO : update plots and results description
        *** This function print the optimisation result:
                - The district consumption during the year
                - The LNCMI consumption during the year
                - The CCIAG production during the year
                - The heat exported from the LNCMI
                - The rate of the load covered by the LNCMI

            And plot the power curves :
                - Heat consumed by the district, labelled 'District heat consumption'
                - Heat delivered by the CCIAG, labelled 'CCIAG heat production'
                - Heat delivered by the heat pump, labelled 'Heat delivered by the heat pump'
                - Heat consumed by the first thermocline storage, labelled 'Thermocline 1'

    """

    # Print results
    if LpStatus[model.status] == 'Optimal':
        print("\n - - - - - OPTIMIZATION RESULTS - - - - - ")
        print('District return heat recovered = {0} kWh.'.format(heating_network_return.e))
        print('LNMCI consumption = ', lncmi.elec_consumption_unit.e)
        print('LNMCI heat exported = ',
              sum(heat_node_bef_valve.energy_export_to_heat_node_aft_valve.value.values()))
        # print('Heat pump electricity consumption = ',
        # heat_pump.elec_consumption_unit.e)
        print("{0} % of the LNCMI heat that is recovered".format(
            round(sum(heat_node_bef_valve.energy_export_to_heat_node_aft_valve.value.values()) /
                  lncmi.heat_production_unit.e.value * 100))) # value is a dict, with time as a key, and power levels as values.

        # Show the graph
        plot_node_energetic_flows(heat_node_bef_valve)
        plot_node_energetic_flows(heat_node_aft_valve)
        plot_node_energetic_flows(heat_node_aft_hp)

        plt.show()

    elif LpStatus[model.status] == 'Infeasible':
        print("Sorry, the problem is infeasible !")


if __name__ == "__main__":
    # PARAMETERS #
    parametric = False #parametric study or not
    dt = 1  # Delta t (=1 for one hour)
    nb_days = 365  # Number of days for the study
    lncmi_cons_config = 'fixed'  # Choose between 'free' and 'fixed'
    storage_config = 4  # p (MW), e (MWh) : 1 :p=3.3 / e=10; 2 : p=6.7 / e=20
    #  ; 3 :  p=10 / e= 30 ; 4 : p=13.3 / e=40
    heat_pump_config = 3  # 1 : Carrier CCIAG, 2 : Carrier LST, 3 : Johnson LST
    nb_hp = 4   # Number of heat_pumps
    ill_on = False  # ILL in operation or not
    lncmi_pmax = 38000
    e_set_lncmi = 35430000  # Electrical power consumed by the LNCMI during a year [kWh]
    pmin_export = 8500     # Minimal power needed from LNCMI to be recovered
    # [kW]
    lncmi_power = 36

    if parametric:
        for storage_config in range(1, 5):
            for heat_pump_config in range(2, 4):
                for nb_hp in range(1, 5):
                    main(nb_days, dt, lncmi_cons_config, storage_config,
                         heat_pump_config, ill_on, lncmi_pmax,
                         annual_e_lncmi=e_set_lncmi, p_min_for_export=pmin_export,
                         lncmi_power=lncmi_power, nb_hp=nb_hp)

                    file_name = 'results\lncmi_return_storage_conf_{0}_{1}_hp_conf_{2}_lncmi_conf_{3}_{4}_MW' \
                        .format(storage_config, nb_hp, heat_pump_config, lncmi_cons_config, lncmi_power)
                    save_energy_flows(file_name, heat_node_bef_valve, heat_node_aft_valve, heat_node_aft_hp)

                    file_name_bis = 'results\lncmi_return_storage_conf_{0}_{1}_hp_conf_{2}_lncmi_conf_{3}_{4}_MW_percentage' \
                        .format(storage_config, nb_hp, heat_pump_config, lncmi_cons_config, lncmi_power)
                    file_name_bis += '.txt'
                    text = open(file_name_bis, 'w')
                    text.write("{0} GWh of the LNCMI heat that is "
                               "recovered".format(
            round(sum(
                heat_node_bef_valve.energy_export_to_heat_node_aft_valve
                    .value.values())/1000)/1000))

    else:
        main(nb_days, dt, lncmi_cons_config, storage_config, heat_pump_config,
             ill_on, lncmi_pmax, annual_e_lncmi=e_set_lncmi,
             p_min_for_export=pmin_export, lncmi_power=lncmi_power, nb_hp=nb_hp)

        print("{0} % of the LNCMI heat that is recovered".format(
            round(sum(heat_node_bef_valve.energy_export_to_heat_node_aft_valve.value.values()) /
                  lncmi.heat_production_unit.e.value * 100)))

        print("{0} GWh of the LNCMI heat that is recovered".format(
            round(sum(
                heat_node_bef_valve.energy_export_to_heat_node_aft_valve
                    .value.values()) / 1000)/1000))

        print_results()