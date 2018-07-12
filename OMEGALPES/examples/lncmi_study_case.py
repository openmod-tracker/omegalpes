#! usr/bin/env python3
#  -*- coding: utf-8 -*-

"""
    To fill
"""

from pulp import LpStatus, GUROBI_CMD

from OMEGALPES.energy.energy_nodes import EnergyNode
from OMEGALPES.energy.units.consumption_units import FixedConsumptionUnit, VariableConsumptionUnit
from OMEGALPES.energy.units.conversion_units import ElectricalToHeatConversionUnit, HeatPump
from OMEGALPES.energy.units.production_units import ProductionUnit
from OMEGALPES.energy.units.storage_units import ThermoclineStorage
from OMEGALPES.general.optimisation.model import OptimisationModel
from OMEGALPES.general.time import TimeUnit
from OMEGALPES.general.plots import plot_quantity, plt, plot_power_flows
from OMEGALPES.general.utils import save_energy_flows

#TODO : créer un paramètre time_step, avec boucles if pour choix des données horaires ou min
def main(nb_days=365, dt=1, lncmi_cons_config='free', storage_config=3, heat_pump_config=2, ill_on=True,
         lncmi_pmax=36000, annual_e_lncmi=35430000, cciag_pmax=10000000, p_min_for_export=2000):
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
    :param cciag_p_max: Maximal heating power delivered by the CCIAG to the district
    :type cciag_p_max: int or float
    :param p_min_for_export: Minimal heating power required for the LNCMI to export
    :type p_min_for_export: int or float


    """

    global time, lncmi, district_heat_load, heat_pump, heat_production, heat_node_aft_valve_1, \
        heat_node_aft_valve_2, heat_node_bef_valve_1, heat_node_bef_valve_2, thermocline_storage_1, model, dissipation

    # OPTIMIZATION MODEL
    # Creating an empty model
    model = OptimisationModel(name='lncmi_model')

    # Creating the unit dedicated to time management
    periods = 24 / dt * nb_days
    time = TimeUnit(periods=periods, dt=dt)
    e_lncmi = annual_e_lncmi * periods / (8760*dt)

    if nb_days == 7:
        drac_temp_file = open("data/drac_temp_week.txt", "r")
    else:
        drac_temp_file = open("data/drac_temp.txt", "r")
    # lncmi_cons_file = open("data/lncmi_cons_v5_36MW_week.txt", "r")
    lncmi_cons_file = open("data/lncmi_consumption_v6_10_min.txt")

    disctrict_consumption_file = open('data/district_heat_consumption_2017.txt', 'r')
    heat_load = [c for c in map(float, disctrict_consumption_file)]

    # LNCMI CREATION
    # Creating the LNCMI unit
    if lncmi_cons_config == 'fixed':
        lncmi_cons = [c for c in map(float, lncmi_cons_file)]

        new_p_lncmi = []
        if dt < 1:
            for p in lncmi_cons:
                new_p_lncmi += [p] * int(1 / (6 * dt))
        else:
            for k in range(time.LEN):
                new_p_lncmi.append(sum(lncmi_cons[k:k+6])/6)

        lncmi_cons = new_p_lncmi

    elif lncmi_cons_config == 'free':
        lncmi_cons = None

    else:
        raise ValueError("The lncmi consumption configuration should be free or fixed and is set to {0}"
                         .format(lncmi_cons_config))

    lncmi = ElectricalToHeatConversionUnit(time, 'lncmi', pmax_in_elec=lncmi_pmax, pmax_in_heat=1,
                                           elec_to_heat_ratio=0.85, p_in_elec=lncmi_cons)

    if lncmi_cons_config == 'free':
            lncmi.elec_consumption_unit.set_energy_limits_on_time_period(e_min=e_lncmi, e_max=e_lncmi)

    # Creating unit for heat dissipation from the LNCMI
    # Importing Drac temperatures (hourly temperatures from 16/04/18 to 22/04/18)
    isere_max_temp = 29
    RHO = 998.30  # Water density at 20 °C [kg·m-3]
    cp = 4185.5  # Water specific heat at 15°C [J·kg-1·K-1]
    cp /= 1000  # Water specific heat at 15°C [kW.s·kg-1·K-1]
    MAX_FLOW_ILL_ON = 0.333  # Maximum water flow [m3.s-1] when the ILL is in operation
    # (about 4 months a year)
    MAX_FLOW_ILL_OFF = 0.5  # Maximum water flow [m3.s-1] when the ILL is not in operation.
    max_flow = MAX_FLOW_ILL_ON if ill_on else MAX_FLOW_ILL_OFF
    # TEST
    max_flow *= 1.1 # in order to make the model feasible
    # magnet_temp = 35      # Temperature of water out of lncmi magnets [°C]

    max_dissip_power = [RHO * cp * max_flow * (isere_max_temp - float(temp)) for temp in
                        drac_temp_file]

    new_max_dissip_power = []
    for p in max_dissip_power:
        new_max_dissip_power += [p] * int(1/dt)
    max_dissip_power = new_max_dissip_power

    dissipation = VariableConsumptionUnit(time, 'dissipation', pmax=max_dissip_power,
                                          energy_type='Heat')

    # STORAGE SYSTEMS CREATION
    # Storage configurations
    if storage_config == 1:
        pc_max_1 = 3300
        pd_max_1 = pc_max_1
        emax_1 = 10000

        pc_max_2 = 2000
        pd_max_2 = pc_max_2
        emax_2 = 15000

    elif storage_config == 2:
        pc_max_1 = 5000
        pd_max_1 = pc_max_1
        emax_1 = 20000

        pc_max_2 = 2000
        pd_max_2 = pc_max_2
        emax_2 = 15000

    elif storage_config == 3:
        pc_max_1 = 10000
        pd_max_1 = pc_max_1
        emax_1 = 30000

    elif storage_config == 4:
        pc_max_1 = 13300
        pd_max_1 = pc_max_1
        emax_1 = 40000

    else:
        raise ValueError("The storage configuration should be 1, 2, 3 or 4 and is set to {0}".format(storage_config))

    # Creating the Thermocline storage
    thermocline_storage_1 = ThermoclineStorage(time, 'thermocline_storage_1', pc_max=pc_max_1, pd_max=pd_max_1,
                                               pc_min=0.2*pc_max_1, pd_min=0.2*pd_max_1, capacity=emax_1) #, e0=0.2*emax_1)

    # HEAT PUMP CREATION
    # Creating the heat pump
    if heat_pump_config == 1:
        # Carrier CCIAG
        COP_HP = 3.25
        pmax_elec = 1140
    elif heat_pump_config == 2:
        # Carrier LST
        COP_HP = 3
        pmax_elec = 1260
    elif heat_pump_config == 3:
        # Johnson LST
        COP_HP = 3.43
        pmax_elec = 1021
    else:
        raise ValueError("The heat pump configuration should be 1, 2 or 3 and is set to {0}".format(
            heat_pump_config))
    heat_pump = HeatPump(time, 'heat_pump', COP=COP_HP, pmax_in_elec=pmax_elec)

    # DISTRICT HEAT LOAD CREATION
    # Creating the district heat load
    new_p = []
    for p in heat_load:
        new_p += [p] * round(1 / dt)
    heat_load = new_p
    district_heat_load = FixedConsumptionUnit(time, 'district_heat_load', p=heat_load, energy_type='Heat')

    # CCIAG PRODUCTION CREATION
    # Creating the heat production plants
    heat_production = ProductionUnit(time, name='heat_production', energy_type='Heat',
                                     p_max=cciag_pmax)

    # HEAT NODES CREATION
    # Creating the heat node for the energy flows
    heat_node_bef_valve_1 = EnergyNode(time, 'heat_node_bef_valve_1', energy_type='Heat')
    heat_node_aft_valve_1 = EnergyNode(time, 'heat_node_aft_valve_1', energy_type='Heat')
    heat_node_bef_valve_2 = EnergyNode(time, 'heat_node_bef_valve_2', energy_type='Heat')
    heat_node_aft_valve_2 = EnergyNode(time, 'heat_node_aft_valve_2', energy_type='Heat')

    # Connecting units to the nodes
    heat_node_bef_valve_1.connect_units(lncmi.heat_production_unit, dissipation)
    heat_node_bef_valve_1.export_to_node(heat_node_aft_valve_1,
                                         export_min=p_min_for_export)  # Export after the valve 1
    heat_node_aft_valve_1.connect_units(thermocline_storage_1, heat_pump.heat_consumption_unit)

    heat_node_bef_valve_2.connect_units(heat_pump.heat_production_unit)
    heat_node_bef_valve_2.export_to_node(heat_node_aft_valve_2)  # Export after the valve 2
    heat_node_aft_valve_2.connect_units(heat_production, district_heat_load)

    # OBJECTIVE CREATION
    # Objective : Minimizing the part of the heat load covered by the heat production plants
    heat_production.minimize_production()

    # ADD ALL UNITS TO THE OPTIMIZATION MODEL
    model.add_nodes(heat_node_bef_valve_1, heat_node_aft_valve_1, heat_node_bef_valve_2,
                    heat_node_aft_valve_2)

    # Writing into lp file
    model.writeLP('optim_models\lncmi_study_case.lp')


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
        print('District consumption = {0} kWh.'.format(district_heat_load.e))
        print('LNMCI consumption = ', lncmi.elec_consumption_unit.e)
        print('CCIAG production = ', heat_production.e)
        print('LNMCI heat exported = ',
              sum(heat_node_bef_valve_1.energy_export_to_heat_node_aft_valve_1.value.values()))
        print('Storage consumption = ', thermocline_storage_1.e)
        print('Heat_pump consumption = ', heat_pump.heat_consumption_unit.e)
        print('Heat pump electricity consumption = ', heat_pump.elec_consumption_unit.e)
        print("{0} % of the load coming from the LNCMI".format(
            round(sum(heat_node_bef_valve_1.energy_export_to_heat_node_aft_valve_1.value.values()) /
                  district_heat_load.e.value * 100))) #value is a dict, with time as a key, and power levels as
                                                         # values.
        #DEBUG
        print('Dissipation upper bound = ', dissipation.p.ub)
        print('ub est : ', type(dissipation.p.ub))
        # print('pmax est : ', type(dissipation.p_max))
        # TODO : make it work (wrong p_in format)
        # print("{0} % of the LNCMI heat that is valorised".format(
        #     round(sum(heat_node_bef_valve_1.energy_export_to_heat_node_aft_valve_1.value.values()) /
        #           dissipation.p_in.value * 100)))

        # Show the graph
        fig = plt.figure(1)
        ax = plt.axes()
        legend = []

        plot_quantity(time, district_heat_load.p, fig, ax)
        legend += ['District heat consumption']

        plot_quantity(time, heat_production.p, fig, ax)
        legend += ['CCIAG heat production']

        plot_quantity(time, heat_pump.heat_production_unit.p, fig, ax)
        legend += ['Heat delivered by the heat pump']

        plot_quantity(time, thermocline_storage_1.p, fig, ax)
        legend += ['Thermocline 1']

        plot_quantity(time, heat_node_bef_valve_1.energy_export_to_heat_node_aft_valve_1, fig, ax)
        legend += ['Recycled heat from the LNCMI']

        plot_quantity(time, dissipation.p, fig, ax)
        legend += ['Heat dissipated in the Isère river']

        #plot_quantity(time, dissipation.pmax_in_var, fig, ax)
        #legend += ['Maximum heat dissipated in the Isère river']

        # ax.plot(time.I, dissipation.pmax_in, 'x-')
        # legend += ['Maximum heat dissipated in the Isère river']
        # ax.plot(time.I, dissipation.p_in.ub, 'x-')
        # legend += ['Maximum heat dissipated in the Isère river']

        plt.legend(legend)
        # plt.show()

        #Other plots
        # TODO : revoir la double échelle pour que l'échelle; la légende et la couleur de la deuxième courbe soient cohérentes
        # fig2 = plt.figure(2)
        # ax1 = plt.axes()
        # ax2 = ax1.twinx()
        # legend1 = []
        #
        # plot_quantity(time, thermocline_storage_1.e, fig2, ax1)
        # legend1 += ['Thermocline storage energy level']
        #
        # plot_quantity(time, thermocline_storage_1.is_SOC_max, fig2, ax2)
        # legend1 += ['SOC max?']
        #
        # plt.legend(legend1)
        plt.show()

    elif LpStatus[model.status] == 'Infeasible':
        print("Sorry, the problem is infeasible !")


if __name__ == "__main__":
    # PARAMETERS #
    dt = 1  # Delta t (=1 for one hour)
    nb_days = 365   # Number of days for the study
    lncmi_cons_config = 'fixed'  # Choose between 'free' and 'fixed'
    storage_config = 1  # p (MW), e (MWh) : 1 :p=3.3 / e=10; 2 : p=5 / e=20 ; 3 :  p=10 / e= 30 ; 4 : p=13.3 / e=40
    heat_pump_config = 2  # 1 : Carrier CCIAG, 2 : Carrier LST, 3 : Johnson LST
    ill_on = False  # ILL in operation or not
    lncmi_pmax = 38000
    e_set_lncmi = 35430000  # Electrical power consumed by the LNCMI during a year [kW]
    pmin_export = 2000
    cciag_pmax = 100000

    main(nb_days, dt, lncmi_cons_config, storage_config, heat_pump_config, ill_on, lncmi_pmax, cciag_pmax=cciag_pmax,
         annual_e_lncmi=e_set_lncmi, p_min_for_export=pmin_export)

    model.solve_and_update(GUROBI_CMD())  # Run optimization and update values
    # model.solve_multi_objectives_and_update('heat_production_e_out', 'heat_pump_heat_prod_e_out')

    file_name = 'results\lncmi_flows_storage_conf_{0}_hp_conf_{1}_lncmi_conf_{2}'\
        .format(storage_config, heat_pump_config, lncmi_cons_config)

    save_energy_flows(file_name, heat_node_aft_valve_1, heat_node_aft_valve_2,
                      heat_node_bef_valve_1, heat_node_bef_valve_2,)

    print_results()
