#! usr/bin/env python3
#  -*- coding: utf-8 -*-

"""
     ** This Module is an example of waste energy recovery **

    An electro-intensive industrial process consumes electricity and rejects heat. This waste energy is whether
    recovered or dissipated depending on the waste recovery system sizing. A storage system and a heat pump are used in
    order to recover the waste energy, which is then injected on a district heat network to provide heat to a district
    heat load. The missing heat will be provided by a district heat network production unit.
     The system includes :
     - An electro-intensive industry
     - A dissipation load
     - A thermal storage system
     - A heat pump
     - A district heat network load
     - A district heat network production unit

     The objective consists in maximizing the recovered waste energy
"""

from pulp import LpStatus, GUROBI_CMD

from OMEGALPES.energy.energy_nodes import EnergyNode
from OMEGALPES.energy.units.consumption_units import FixedConsumptionUnit, VariableConsumptionUnit
from OMEGALPES.energy.units.conversion_units import ElectricalToHeatConversionUnit, HeatPump
from OMEGALPES.energy.units.production_units import ProductionUnit
from OMEGALPES.energy.units.storage_units import StorageUnit
from OMEGALPES.general.optimisation.model import OptimisationModel
from OMEGALPES.general.time import TimeUnit
from OMEGALPES.general.plots import plot_quantity, plt


def main():
    """

    """

    global time, indus, district_heat_load, heat_pump, heat_production, heat_node_aft_valve_1, \
        heat_node_aft_valve_2, heat_node_bef_valve_1, heat_node_bef_valve_2, thermal_storage, dissipation, model

    # OPTIMIZATION MODEL
    # Creating an empty model
    model = OptimisationModel(name='waste_e_recovery_model')

    # Creating the unit dedicated to time management, and importing time-dependent data
    time = TimeUnit(start='16/04/2018', periods=24*7, dt=1)
    indus_cons_file = open("data/indus_cons_week.txt", "r")
    heat_load = [10] * time.LEN     # TODO : Change value

    # Creating the electro-intensive industry unit
    indus_cons = [c for c in map(float, indus_cons_file)]
    indus = ElectricalToHeatConversionUnit(time, 'indus', pmax_in_heat=1, elec_to_heat_ratio=0.9, p_in_elec=indus_cons)

    # Creating unit for heat dissipation from the industrial process
    dissipation = VariableConsumptionUnit(time, 'dissipation', energy_type='Heat')

    # Creating the thermal storage
    pc_max = 5000
    pd_max = pc_max
    e_max = 20000
    thermal_storage = StorageUnit(time, 'thermal_storage', pc_max=pc_max, pd_max=pd_max, pc_min=0.2*pc_max,
                                  pd_min=0.2*pd_max, capacity=e_max, e0=0.2*e_max)

    # Creating the heat pump
    COP_HP = 3
    pmax_elec = 1000
    heat_pump = HeatPump(time, 'heat_pump', COP=COP_HP, pmax_in_elec=pmax_elec)

    # Creating the district heat load
    district_heat_load = FixedConsumptionUnit(time, 'district_heat_load', p=heat_load, energy_type='Heat')

    # Creating the heat production plants
    heat_production = ProductionUnit(time, name='heat_production', energy_type='Heat')

    # Creating the heat node for the energy flows
    heat_node_bef_valve_1 = EnergyNode(time, 'heat_node_bef_valve_1', energy_type='Heat')
    heat_node_aft_valve_1 = EnergyNode(time, 'heat_node_aft_valve_1', energy_type='Heat')
    heat_node_bef_valve_2 = EnergyNode(time, 'heat_node_bef_valve_2', energy_type='Heat')
    heat_node_aft_valve_2 = EnergyNode(time, 'heat_node_aft_valve_2', energy_type='Heat')

    # Connecting units to the nodes
    heat_node_bef_valve_1.connect_units(indus.heat_production_unit, dissipation)
    heat_node_bef_valve_1.export_to_node(heat_node_aft_valve_1)  # Export after the valve 1
    heat_node_aft_valve_1.connect_units(thermal_storage, heat_pump.heat_consumption_unit)

    heat_node_bef_valve_2.connect_units(heat_pump.heat_production_unit)
    heat_node_bef_valve_2.export_to_node(heat_node_aft_valve_2)  # Export after the valve 2
    heat_node_aft_valve_2.connect_units(heat_production, district_heat_load)

    # OBJECTIVE CREATION
    # Objective : Minimizing the part of the heat load covered by the heat production plants
    heat_production.minimize_production()

    # ADD ALL UNITS TO THE OPTIMIZATION MODEL
    model.add_unit(time, indus, heat_pump)     # TODO : Try to delete (I'm on it @Camille )
    model.add_nodes(heat_node_bef_valve_1, heat_node_aft_valve_1, heat_node_bef_valve_2,
                    heat_node_aft_valve_2)

    # Writing into lp file
    model.writeLP('optim_models\waste_e_recovery.lp')


def print_results():
    """
        *** This function prints the optimisation result:
                - The district consumption during the year
                - The industry consumption during the year
                - The district heat network production during the year
                - The heat exported from the industry
                - The rate of the load covered by the industry

            And plots the power curves :
                - Heat consumed by the district, labelled 'District heat consumption'
                - Heat recovered from the industry, labelled 'Recovered heat'
                - Heat delivered by the district heat network production, labelled 'District heat production'
                - Heat delivered by the heat pump, labelled 'Heat delivered by the heat pump'
                - Heat consumed or delivered by the thermal storage, labelled 'Thermal storage'
                - Dissipated heat, labelled 'Dissipated heat'

    """

    # Print results
    if LpStatus[model.status] == 'Optimal':
        print("\n - - - - - OPTIMIZATION RESULTS - - - - - ")
        print('District consumption = {0} kWh.'.format(district_heat_load.e))
        print('Industry consumption = {0} kWh.'.format(indus.elec_consumption_unit.e))
        print('District heat network production = {0} kWh.'.format(heat_production.e))
        print('Industry heat exported = {0} kWh.'.format(
            sum(heat_node_bef_valve_1.energy_export_to_heat_node_aft_valve_1.value.values())))
        print('Heat pump electricity consumption = {0} kWh.'.format(heat_pump.elec_consumption_unit.e))
        print("{0} % of the load coming from the industry".format(
            round(sum(heat_node_bef_valve_1.energy_export_to_heat_node_aft_valve_1.value.values()) /
                  district_heat_load.e.value * 100))) #value is a dict, with time as a key, and power levels as
                                                         # values.
        # Show the graph
        fig = plt.figure(1)
        ax = plt.axes()
        legend = []

        plot_quantity(time, district_heat_load.p, fig, ax)
        legend += ['District heat consumption']

        plot_quantity(time, heat_node_bef_valve_1.energy_export_to_heat_node_aft_valve_1, fig, ax)
        legend += ['Recovered heat']

        plot_quantity(time, heat_production.p, fig, ax)
        legend += ['District heat network production']

        plot_quantity(time, heat_pump.heat_production_unit.p, fig, ax)
        legend += ['Heat delivered by the heat pump']

        plot_quantity(time, thermal_storage.p, fig, ax)
        legend += ['Thermal storage']

        plot_quantity(time, dissipation.p, fig, ax)
        legend += ['Dissipated heat']

        plt.legend(legend)
        plt.show()

    elif LpStatus[model.status] == 'Infeasible':
        print("Sorry, the problem is infeasible !")


if __name__ == "__main__":
    # PARAMETERS #
    main()

    model.solve_and_update(GUROBI_CMD())  # Run optimization and update values
    # model.solve_multi_objectives_and_update('heat_production_e', 'heat_pump_heat_prod_e')

    print_results()
