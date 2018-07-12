#! usr/bin/env python3
#  -*- coding: utf-8 -*-

"""
    To fill
"""

from pulp import LpStatus, GUROBI_CMD

from ENIGMa.energy.energy_nodes import EnergyNode
from ENIGMa.energy.units.consumption_units import FixedConsumptionUnit, VariableConsumptionUnit
from ENIGMa.energy.units.conversion_units_new import ElectricalToHeatConversionUnit, HeatPump
from ENIGMa.energy.units.production_units import ProductionUnit
from ENIGMa.energy.units.storage_units import ThermoclineStorage
from ENIGMa.examples.load_forecast.load_forecast import consumption_forecast
from ENIGMa.general.optim_models import OptimisationModel
from ENIGMa.general.time import TimeUnit
from ENIGMa.general.utils import plot_quantity, plt


def main(study='week', storage_config=1, ill_on=True, lncmi_pmax=24000, annual_e_lncmi=14000000,
         cciag_pmax=10000000, p_min_for_export=5000):
    """
    :param storage_config: Should be set to 1, 2 or 3
    :type storage_config: int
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
    :param study: Duration of the study: 'week' or 'year'
    :type study: str

    """

    global time, lncmi, district_heat_load, heat_pump, heat_production, heat_node_aft_valve_1, \
        heat_node_aft_valve_2, heat_node_bef_valve_1, heat_node_bef_valve_2, thermocline_storage_1,\
        thermocline_storage_2, model

    # OPTIMIZATION MODEL
    # Creating an empty model
    model = OptimisationModel(name='lncmi_model')

    # Creating the unit dedicated to time management
    if study == 'week':
        time = TimeUnit(TBEG='16/04', TEND='22/04', step='hour', year=2018)
        e_lncmi = annual_e_lncmi / 52
    elif study == 'year':
        time = TimeUnit(TBEG='01/01', TEND='31/12', step='hour')
        e_lncmi = annual_e_lncmi

    # LNCMI CREATION
    # Creating the LNCMI unit
    lncmi = ElectricalToHeatConversionUnit(time, 'lncmi', pmax_in_elec=lncmi_pmax, pmax_in_heat=1,
                                           elec_to_heat_ratio=0.85)
    lncmi.elec_consumption_unit.set_energy_on_time_period(e_value=e_lncmi, sens='in')

    # Creating unit for heat dissipation from the LNCMI
    # Import Drac temperatures (hourly temperatures from 16/04/18 to 22/04/18)
    drac_temp_file = open("data/drac_temp", "r")
    isere_max_temp = 29
    RHO = 998.30  # Water density at 20 °C [kg·m-3]
    cp = 4185.5  # Water specific heat at 15°C [J·kg-1·K-1]
    cp /= 3600  # Water specific heat at 15°C [Wh·kg-1·K-1]
    MAX_FLOW_ILL_ON = 0.5  # Maximum water flow [m3.s-1] when the ILL is in operation
    # (about 4 months a year)
    MAX_FLOW_ILL_OFF = 0.556  # Maximum water flow [m3.s-1] when the ILL is not in operation.
    max_flow = MAX_FLOW_ILL_ON if ill_on else MAX_FLOW_ILL_OFF
    # magnet_temp = 35      # Temperature of water out of lncmi magnets [°C]

    max_dissip_power = [RHO * cp * max_flow * (isere_max_temp - float(temp)) for temp in
                        drac_temp_file]
    dissipation = VariableConsumptionUnit(time, 'dissipation', pmax=max_dissip_power,
                                          energy_type='Heat')

    # STORAGE SYSTEMS CREATION
    # Storage configurations
    if storage_config == 1:
        pc_max_1 = 2000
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

        pc_max_2 = 2000
        pd_max_2 = pc_max_2
        emax_2 = 15000

    else:
        raise ValueError("The storage configuration should be 1, 2 or 3 and is set to {0}".format(
            storage_config))

    # Create the first Thermocline storage (LNCMI side)
    thermocline_storage_1 = ThermoclineStorage(time, 'thermocline_storage_1', pc_max=pc_max_1,
                                               pd_max=pd_max_1,
                                               emax=emax_1)

    # Create the second Thermocline storage (consumption side)
    thermocline_storage_2 = ThermoclineStorage(time, 'thermocline_storage_2', pc_max=pc_max_2,
                                               pd_max=pd_max_2,
                                               emax=emax_2)

    # HEAT PUMP CREATION
    # Create the heat pump
    # TODO : Change value of pmax_in_elec
    heat_pump = HeatPump(time, 'heat_pump', COP=3.25, pmax_in_elec=3638 * 2 / 3.25)

    # DISTRICT HEAT LOAD CREATION
    # Create the district heat load
    if study == 'week':
        heat_load = consumption_forecast()
    elif study == 'year':
        disctrict_consumption_file = open('data/district_heat_consumption_2017.txt', 'r')
        heat_load = [c for c in map(float, disctrict_consumption_file)]
    district_heat_load = FixedConsumptionUnit(time, 'district_heat_load', p=heat_load,
                                              energy_type='Heat')

    # CCIAG PRODUCTION CREATION
    # Create the heat production plants
    heat_production = ProductionUnit(time, name='heat_production', energy_type='Heat',
                                     pmax=cciag_pmax)

    # HEAT NODES CREATION
    # Create the heat node for the energy flows
    heat_node_bef_valve_1 = EnergyNode(time, 'heat_node_bef_valve_1', energy_type='Heat')
    heat_node_aft_valve_1 = EnergyNode(time, 'heat_node_aft_valve_1', energy_type='Heat')
    heat_node_bef_valve_2 = EnergyNode(time, 'heat_node_bef_valve_2', energy_type='Heat')
    heat_node_aft_valve_2 = EnergyNode(time, 'heat_node_aft_valve_2', energy_type='Heat')

    # Connect units to the nodes
    heat_node_bef_valve_1.connect_units(lncmi.heat_production_unit, dissipation)
    heat_node_bef_valve_1.export_to_node(heat_node_aft_valve_1, export_max=lncmi_pmax,
                                         export_min=p_min_for_export)  # Export after the valve 1
    heat_node_aft_valve_1.connect_units(thermocline_storage_1, heat_pump.heat_consumption_unit)

    heat_node_bef_valve_2.connect_units(heat_pump.heat_production_unit, thermocline_storage_2)
    heat_node_bef_valve_2.export_to_node(heat_node_aft_valve_2)  # Export after the valve 2
    heat_node_aft_valve_2.connect_units(heat_production, district_heat_load)

    # OBJECTIVE CREATION
    # Objective : Minimize the part of the heat load covered by the heat production plants
    heat_production.minimize_production()

    # ADD ALL UNITS TO THE OPTIMIZATION MODEL
    model.addUnit(time, lncmi, heat_pump)
    model.addNode(time, heat_node_bef_valve_1, heat_node_aft_valve_1, heat_node_bef_valve_2,
                  heat_node_aft_valve_2)

    # Write into lp file
    model.writeLP('optim_models\lncmi_study_case.lp')


def print_results():
    """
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
                - Heat consumed by the second thermocline storage, labelled 'Thermocline 2'
    """

    # Print results
    if LpStatus[model.status] == 'Optimal':
        print("\n - - - - - OPTIMIZATION RESULTS - - - - - ")
        print('District consumption during the time period = {0} MWh.'
              .format(round(district_heat_load.e_in.value/100)/10))
        print('LNMCI consumption = {0} MWh'
              .format(round(lncmi.elec_consumption_unit.e_in.value/100)/10))
        print('CCIAG production = {0} MWh'.format(round(heat_production.e_out.value/100)/10))
        print('LNMCI heat exported = {0} MWh'
              .format(round(sum(heat_node_bef_valve_1.energy_export_to_heat_node_aft_valve_1
                                .value.values())/100)/10))
        print("{0} % of the load comes from the LNCMI".format(
            round(sum(heat_node_bef_valve_1.energy_export_to_heat_node_aft_valve_1.value.values()) /
                  district_heat_load.e_in.value * 100)))
        print('{0}% of the heat generated by the LNCMI is consumed by the district.'.format(round(
            lncmi.heat_production_unit.e_out.value/
            sum(heat_node_bef_valve_1.energy_export_to_heat_node_aft_valve_1.value.values())*100)))

        # Show the graph
        fig = plt.figure()
        ax = plt.axes()
        legend = []

        plot_quantity(time, district_heat_load.p_in, fig, ax)
        legend += ['District heat consumption']

        plot_quantity(time, heat_production.p_out, fig, ax)
        legend += ['CCIAG heat production']

        plot_quantity(time, heat_pump.heat_production_unit.p_out, fig, ax)
        legend += ['Heat delivered by the heat pump']

        plot_quantity(time, thermocline_storage_1.p, fig, ax)
        legend += ['Thermocline 1']

        plot_quantity(time, thermocline_storage_2.p, fig, ax)
        legend += ['Thermocline 2']

        plot_quantity(time, heat_node_bef_valve_1.energy_export_to_heat_node_aft_valve_1, fig, ax)
        legend += ['Recycled heat from the LNCMI']

        # plotQuantity(time, lncmi.heat_production_unit.p_out, fig, ax)
        # legend += ['LNCMI heat production']

        plt.legend(legend)
        plt.show()

    elif LpStatus[model.status] == 'Infeasible':
        print("Sorry, the problem is infeasible !")


if __name__ == "__main__":
    # PARAMETERS #
    study = 'year'  # Choose between 'week' or 'year'
    storage_config = 1
    ill_on = True  # ILL in operation or not
    lncmi_pmax = 24000
    e_set_lncmi = 14000000  # Electrical power consumed by the LNCMI during a year [kWh]
    pmin_export = 5000

    main(study, storage_config, ill_on, lncmi_pmax, annual_e_lncmi=e_set_lncmi,
         p_min_for_export=pmin_export)

    model.solve_and_update(GUROBI_CMD())  # Run optimization and update values
    # model.solve_multi_objectives_and_update('heat_production_e_out', 'heat_pump_heat_prod_e_out')

    print_results()
