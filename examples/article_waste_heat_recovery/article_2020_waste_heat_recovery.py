#! usr/bin/env python3
#  -*- coding: utf-8 -*-

"""
Study case submitted to Energy Conversion and Management journal.
Reference:

Fitó J., Hodencq S., Ramousse J., Würtz F., Stutz B., Debray F., Vincent B.
'Energy- and exergy-based optimal designs of a low-temperature industrial
 waste heat recovery system in district heating'

"""

from pulp import LpStatus, GUROBI_CMD
import os
from omegalpes.energy.energy_nodes import EnergyNode
from omegalpes.energy.exergy import *
from omegalpes.energy.units.consumption_units import FixedConsumptionUnit, \
    VariableConsumptionUnit
from omegalpes.energy.units.conversion_units import \
    ElectricalToThermalConversionUnit, HeatPump
from omegalpes.energy.units.production_units import VariableProductionUnit
from omegalpes.energy.units.storage_units import StorageUnit
from omegalpes.general.optimisation.model import OptimisationModel
from omegalpes.general.time import TimeUnit
from omegalpes.general.utils.plots import plt, plot_node_energetic_flows, \
    plot_quantity

__docformat__ = "restructuredtext en"


def main(work_path, elec2heat_ratio=0.85, pc_max=6700, pd_max=6700,
         pc_min=1000,
         pd_min=1000, e_max=20000, self_disch_t=0.01 / 24, cop_hp=3.25,
         pmax_elec_hp=1140,
         storage_soc_0=0.2, temp_wh=35, pmax_bypass=249.2):
    # OPTIMIZATION MODEL
    time = TimeUnit(periods=8760, dt=1)
    model = OptimisationModel(time=time, name='waste_e_recovery_model')
    lncmi_cons_file = open(work_path + "/lncmi_cons_year.txt", "r")
    heat_load_file = open(work_path + "/heat_load_year.txt", "r")
    lncmi_cons = [c for c in map(float, lncmi_cons_file)]
    lncmi = ElectricalToThermalConversionUnit(time, 'lncmi',
                                              elec_to_therm_ratio=elec2heat_ratio,
                                              p_in_elec=lncmi_cons
                                              , pmax_out_therm=2e5
                                              , e_max=2e8
                                              )

    dissipation = VariableConsumptionUnit(time, 'dissipation', pmax=2e5,
                                          energy_type='Thermal', e_max=2e8)
    ThermalExergy(energy_unit=dissipation, temp_ref=8, temp_heat=temp_wh)
    ExergyDestruction(energy_unit=dissipation, exergy_eff=0)

    heat_pump = HeatPump(time, 'heat_pump', cop=cop_hp, pmax_in_therm=1e4,
                         pmax_out_therm=1e4, pmax_in_elec=pmax_elec_hp,
                         e_max=3e7)
    ElectricalExergy(energy_unit=heat_pump.elec_consumption_unit)

    ThermalExergy(energy_unit=heat_pump.thermal_consumption_unit,
                  temp_heat=temp_wh, temp_ref=8)
    ThermalExergy(energy_unit=heat_pump.thermal_production_unit,
                  temp_heat=85, temp_ref=8)
    ExergyDestruction(energy_unit=heat_pump
                      # , temp_heat=85, temp_ref=8
                      )

    heat_production = VariableProductionUnit(time, name='heat_production',
                                             energy_type='Thermal', e_max=3e7,
                                             pmax=2e4)
    ThermalExergy(energy_unit=heat_production, temp_heat=120, temp_ref=8)

    ExergyDestruction(energy_unit=heat_production, exergy_eff=0.4)

    thermal_storage = StorageUnit(time, 'thermal_storage', pc_max=pc_max,
                                  energy_type='Thermal',
                                  pd_max=pd_max, pc_min=pc_min, pd_min=pd_min,
                                  capacity=e_max
                                  , e_0=storage_soc_0 * e_max
                                  # , e_f=0
                                  , ef_is_e0=True
                                  # , self_disch=0.01/24
                                  , self_disch_t=self_disch_t
                                  )
    ThermalExergy(energy_unit=thermal_storage, temp_heat=temp_wh,
                  temp_ref=8)
    ExergyDestruction(energy_unit=thermal_storage, temp_heat=temp_wh,
                      temp_ref=8)
    heat_node_bef_valve = EnergyNode(time, 'heat_node_bef_valve',
                                     energy_type='Thermal')
    heat_node_aft_valve = EnergyNode(time, 'heat_node_aft_valve',
                                     # t_heat=temp_wh,
                                     energy_type='Thermal')
    heat_node_aft_hp = EnergyNode(time, 'heat_node_aft_hp',
                                  energy_type='Thermal',
                                  # th_bal=True
                                  )

    heat_load = [c for c in map(float, heat_load_file)]
    # ecs_heat_load = [c for c in map(float, ecs_heat_load_file)]
    district_heat_load = FixedConsumptionUnit(time, 'district_heat_load',
                                              p=heat_load,
                                              energy_type='Thermal')
    ThermalExergy(energy_unit=district_heat_load, temp_heat=85, temp_ref=8)
    ExergyDestruction(energy_unit=district_heat_load, exergy_eff=0.726)

    heat_node_bef_valve.connect_units(lncmi.thermal_production_unit,
                                      dissipation)
    heat_node_bef_valve.export_to_node(heat_node_aft_valve)
    heat_node_aft_valve.connect_units(heat_pump.thermal_consumption_unit,
                                      thermal_storage)
    # BY-PASS
    heat_node_aft_valve.export_to_node(heat_node_aft_hp,
                                       export_max=pmax_bypass)

    heat_node_aft_hp.connect_units(heat_pump.thermal_production_unit,
                                   heat_production, district_heat_load)

    # OBJECTIVES
    # -- EXERGETIC OPTIMIZATIONS --
    dissipation.minimize_exergy_destruction()
    thermal_storage.minimize_exergy_destruction()
    heat_pump.minimize_exergy_destruction()
    heat_production.minimize_exergy_destruction()
    district_heat_load.minimize_exergy_destruction()
    # -- ENERGETIC OPTIMIZATIONS --
    # heat_production.minimize_production()
    # dissipation.minimize_consumption()

    model.add_nodes(heat_node_bef_valve, heat_node_aft_valve, heat_node_aft_hp)
    model.writeLP(work_path + '\waste_heat_recovery.lp')
    # model.solve_and_update()
    model.solve_and_update(GUROBI_CMD())

    return model, time, lncmi, district_heat_load, heat_pump, \
           heat_production, dissipation, thermal_storage, \
           heat_node_bef_valve, heat_node_aft_valve, \
           heat_node_aft_hp


def print_results():
    # Print results
    if LpStatus[MODEL.status] == 'Optimal':
        # print("\n - - - - - OPTIMIZATION RESULTS - - - - - ")
        # print('LNCMI total heat production = {0} kWh.'.format(
        #     LNCMI.heat_production_unit.e_tot))
        # print('Total dissipation = {0} kWh.'.format(
        #     DISSIPATION.e_tot))
        # print('Heat pump total electricity consumption = {0} kWh.'.format(
        #     HEAT_PUMP.elec_consumption_unit.e_tot))
        # print('Heat pump total heat consumption = {0} kWh.'.format(
        #     HEAT_PUMP.thermal_consumption_unit.e_tot))
        # print('Heat pump total heat production = {0} kWh.'.format(
        #     HEAT_PUMP.heat_production_unit.e_tot))
        # print('District heat network total production = {0} kWh.'.format(
        #     HEAT_PRODUCTION.e_tot))
        # print('District total consumption = {0} kWh.'.format(
        #     DISTRICT_HEAT_LOAD.e_tot))

        # if hasattr(HEAT_PRODUCTION, 'exergy'):
        #     print('CCIAG OUTLET EXERGY = {0} kWh'.
        #            format(HEAT_PRODUCTION.exergy))
        # if hasattr(DISTRICT_HEAT_LOAD, 'exergy'):
        #     print('CONSO INLET EXERGY = {0} kWh'.
        #           format(DISTRICT_HEAT_LOAD.exergy))

        # print('  ')
        # print('--- DISSIPATION ---')
        # print('Dissipation power = {0}'.
        #       format(DISSIPATION.p))
        # if hasattr(DISSIPATION, 'exergy_dest_f'):
        #     print('Dissipation temperature = {0}'.
        #       format(DISSIPATION.t_heat))
        #     print('Dissipation exergy = {0}'.
        #       format(DISSIPATION.exergy))
        #     print('Dissipation exergy destruction = {0}'.
        #       format(DISSIPATION.exergy_dest))

        # print('  ')
        # print('--- HEAT PUMP CONSUMPTION ---')
        # print('HP_heat_cons power = {0}'.
        #       format(HEAT_PUMP.thermal_consumption_unit.p))
        # if hasattr(HEAT_PUMP, 'exergy_dest_f'):
        #     print('HP_heat_cons temperature = {0}'.
        #       format(HEAT_PUMP.thermal_consumption_unit.t_heat))
        #     print('HP_heat_cons exergy = {0}'.
        #           format(HEAT_PUMP.thermal_consumption_unit.exergy))
        #     print('HP_heat_cons ex_dest = {0}'.
        #           format(HEAT_PUMP.thermal_consumption_unit.exergy_dest))

        # print('  ')
        # print('--- HEAT PUMP PRODUCTION ---')
        # print('HP_heat_prod power = {0}'.
        #       format(HEAT_PUMP.heat_production_unit.p))
        # if hasattr(HEAT_PUMP.heat_production_unit, 't_heat'):
        #     print('HP_heat_prod temperature = {0}'.
        #           format(HEAT_PUMP.heat_production_unit.t_heat))
        # if hasattr(HEAT_PUMP, 'exergy_dest_f'):
        #     print('HP_heat_prod exergy = {0}'.
        #           format(HEAT_PUMP.heat_production_unit.exergy))
        #     print('HP_heat_prod ex_dest = {0}'.
        #           format(HEAT_PUMP.heat_production_unit.exergy_dest))

        # if hasattr(HEAT_PUMP, 'exergy_dest_f'):
        #     print('  ')
        #     print('--- HEAT PUMP GLOBAL ---')
        # print('HP_elec_cons_exergy = {0}'.
        #   format(HEAT_PUMP.elec_consumption_unit.exergy))
        # print('HP_heat_cons_exergy = {0}'.
        #   format(HEAT_PUMP.heat_consumption_unit.exergy))
        # print('HP_heat_prod_exergy = {0}'.
        #   format(HEAT_PUMP.heat_production_unit.exergy))
        # print('HP_ex_dest = {0}'.
        #   format(HEAT_PUMP.exergy_dest))

        # print('  ')
        # print('--- CCIAG ---')
        # print('CCIAG power = {0}'.format(HEAT_PRODUCTION.p))
        # if hasattr(HEAT_PRODUCTION, 't_heat'):
        #     print('CCIAG temperature = {0}'.format(HEAT_PRODUCTION.t_heat))
        # if hasattr(HEAT_PRODUCTION, 'exergy'):
        #     print('CCIAG exergy = {0}'.format(HEAT_PRODUCTION.exergy))
        # if hasattr(HEAT_PRODUCTION, 'exergy_dest'):
        #     print('CCIAG ex_dest = {0}'.format(HEAT_PRODUCTION.exergy_dest))

        # print('  ')
        # print('--- NODE 3 ---')
        # print('HP_heat_prod power = {0}'.
        #       format(HEAT_PUMP.heat_production_unit.p))
        # if hasattr(HEAT_PUMP.heat_production_unit, 't_heat'):
        #     print('HP_heat_prod temperature = {0}'.
        #           format(HEAT_PUMP.heat_production_unit.t_heat))
        # if hasattr(HEAT_PUMP.heat_production_unit, 'exergy'):
        #     print('HP_heat_prod exergy = {0}'.
        #           format(HEAT_PUMP.heat_production_unit.exergy))
        # print('CCIAG power = {0}'.format(HEAT_PRODUCTION.p))
        # if hasattr(HEAT_PRODUCTION, 't_heat'):
        #     print('CCIAG temperature = {0}'.format(HEAT_PRODUCTION.t_heat))
        # if hasattr(HEAT_PRODUCTION, 'exergy'):
        #         print('CCIAG exergy = {0}'.format(HEAT_PRODUCTION.exergy))
        # if hasattr(HEAT_NODE_AFT_HP, 'p_out'):
        #     print('NODE 3 OUTPUT POWER = {0} kWh'.format(
        #     HEAT_NODE_AFT_HP.p_out))
        # print('Conso power = {0}'.format(DISTRICT_HEAT_LOAD.p))
        # if hasattr(DISTRICT_HEAT_LOAD, 't_heat'):
        #     print('Conso temperature = {0}'.format(DISTRICT_HEAT_LOAD.t_heat))
        # if hasattr(DISTRICT_HEAT_LOAD, 'exergy'):
        #     print('Conso exergy = {0}'.format(DISTRICT_HEAT_LOAD.exergy))
        # if hasattr(HEAT_NODE_AFT_HP, 't_out'):
        #     print('NODE 3 OUTPUT TEMPERATURE = {0} °C'.format(
        #     HEAT_NODE_AFT_HP.t_out))
        # if hasattr(HEAT_NODE_AFT_HP, 'exergy'):
        #     print('NODE 3 EXERGY OUTLET = {0} kWh'.format(
        #           HEAT_NODE_AFT_HP.exergy))
        # if hasattr(HEAT_NODE_AFT_HP, 'exergy_dest'):
        #     print('NODE 3 EXERGY DEST = {0} kWh'.format(
        #            HEAT_NODE_AFT_HP.exergy_dest))

        # print('  ')
        # print('--- CONSO ---')
        # print('Conso power = {0}'.format(DISTRICT_HEAT_LOAD.p))
        # if hasattr(HEAT_NODE_AFT_HP, 't_out'):
        #     print('Conso temperature = {0}'.format(HEAT_NODE_AFT_HP.t_out))
        # if hasattr(DISTRICT_HEAT_LOAD, 'exergy'):
        #     print('Conso exergy = {0}'.format(DISTRICT_HEAT_LOAD.exergy))
        #     print('Conso ex_dest = {0}'.format(DISTRICT_HEAT_LOAD.exergy_dest))

        print('  ')
        print('--- OVERALL ENERGY BALANCE ---')
        print('DISSIPATION TOTAL HEAT CONSUMPTION = {0} GWh'.
              format(round(DISSIPATION.e_tot.value / 1e6, 2)))
        print('Industry heat exported = {0} GWh.'.format(
            round(sum(HEAT_NODE_BEF_VALVE.energy_export_to_heat_node_aft_valve
                      .value.values()) / 1e6, 2)))
        print('Total heat by-passed = {0} GWh.'.format(
            round(sum(HEAT_NODE_AFT_VALVE.energy_export_to_heat_node_aft_hp
                      .value.values()) / 1e6, 2)))
        # print('Low-grade heat bypassed = {0} kWh.'.format(
        #     sum(HEAT_NODE_AFT_VALVE.energy_export_to_heat_node_aft_hp
        #         .value.values())))
        print('HEAT PUMP TOTAL HEAT CONSUMPTION = {0} GWh'.
              format(
            round(HEAT_PUMP.thermal_consumption_unit.e_tot.value / 1e6, 2)))
        print('HEAT PUMP TOTAL ELECTRICITY CONSUMPTION = {0} GWh'.
              format(
            round(HEAT_PUMP.elec_consumption_unit.e_tot.value / 1e6, 2)))
        print('HEAT PUMP TOTAL HEAT PRODUCTION = {0} GWh'.
              format(
            round(HEAT_PUMP.thermal_production_unit.e_tot.value / 1e6, 2)))
        print('CCIAG TOTAL HEAT PRODUCTION = {0} GWh'.
              format(round(HEAT_PRODUCTION.e_tot.value / 1e6, 2)))
        print('CONSO TOTAL HEAT CONSUMPTION = {0} GWh'.
              format(round(DISTRICT_HEAT_LOAD.e_tot.value / 1e6, 2)))

        print('  ')
        print('--- OVERALL EXERGY DESTRUCTION BALANCE ---')
        exdtot = 0
        if hasattr(LNCMI, 'exd_tot'):
            exdtot = exdtot + LNCMI.exd_tot.value
            print('LNCMI TOTAL EXERGY DESTRUCTION = {0} GWh'.
                  format(round(LNCMI.exd_tot.value / 1e6, 2)))
        if hasattr(DISSIPATION, 'exd_tot'):
            exdtot = exdtot + DISSIPATION.exd_tot.value
            print('DISSIPATION TOTAL EXERGY DESTRUCTION = {0} GWh'.
                  format(round(DISSIPATION.exd_tot.value / 1e6, 2)))
        if hasattr(THERMAL_STORAGE, 'exd_tot'):
            exdtot = exdtot + THERMAL_STORAGE.exd_tot.value
            print('STORAGE TOTAL EXERGY DESTRUCTION = {0} GWh'.
                  format(round(THERMAL_STORAGE.exd_tot.value / 1e6, 5)))
        if hasattr(HEAT_PUMP, 'exd_tot'):
            exdtot = exdtot + HEAT_PUMP.exd_tot.value
            print('HEAT PUMP TOTAL EXERGY DESTRUCTION = {0} GWh'.
                  format(round(HEAT_PUMP.exd_tot.value / 1e6, 2)))
        if hasattr(HEAT_PRODUCTION, 'exd_tot'):
            exdtot = exdtot + HEAT_PRODUCTION.exd_tot.value
            print('CCIAG TOTAL EXERGY DESTRUCTION = {0} GWh'.
                  format(round(HEAT_PRODUCTION.exd_tot.value / 1e6, 2)))
        if hasattr(HEAT_NODE_AFT_HP, 'exd_tot'):
            exdtot = exdtot + HEAT_NODE_AFT_HP.exd_tot.value
            print('NODE 3 TOTAL EXERGY DESTRUCTION = {0} GWh'.
                  format(round(HEAT_NODE_AFT_HP.exd_tot.value / 1e6, 2)))
        if hasattr(DISTRICT_HEAT_LOAD, 'exd_tot'):
            exdtot = exdtot + DISTRICT_HEAT_LOAD.exd_tot.value
            print('CONSO TOTAL EXERGY DESTRUCTION = {0} GWh'.
                  format(round(DISTRICT_HEAT_LOAD.exd_tot.value / 1e6, 2)))
        print('OVERALL TOTAL EXERGY DESTRUCTION = {0} GWh'.
              format(round(exdtot / 1e6, 2)))
        # print('lncmi.e_max = {0} kWh.'.
        #       format(LNCMI.heat_production_unit.e_tot.ub))
        # print('dissipation.e_max = {0} kWh.'.format(DISSIPATION.e_tot.ub))
        # print('thermal_storage.e_max = {0} kWh.'.
        #     format(THERMAL_STORAGE.e_tot.ub))
        # print('HP_Qb.e_max = {0} kWh.'.
        #       format(HEAT_PUMP.heat_consumption_unit.e_tot.ub))
        # print('HP_Wel.e_max = {0} kWh.'.
        #       format(HEAT_PUMP.elec_consumption_unit.e_tot.ub))
        # print('HP_Qh.e_max = {0} kWh.'.
        #       format(HEAT_PUMP.heat_production_unit.e_tot.ub))
        # print('cciag.e_max = {0} kWh.'.format(HEAT_PRODUCTION.e_tot.ub))
        # print('district.e_max = {0} kWh.'.
        #       format(DISTRICT_HEAT_LOAD.e_tot.ub))
        # print("{0} % of the load coming from the industry".format(
        #     round(HEAT_PUMP.heat_consumption_unit.e_tot.value /
        #           DISTRICT_HEAT_LOAD.e_tot.value * 100)))

        fig1 = plt.figure(1)
        ax1 = plt.axes()
        plt.title('OVERALL EXERGY DESTRUCTION')
        plt.xlabel('Time [h]')
        plt.ylabel('Exergy [kW]')
        legend1 = []
        if hasattr(DISSIPATION, 'exergy_dest'):
            plot_quantity(TIME, DISSIPATION.exergy_dest, fig1, ax1)
            legend1 += ['Ex_D dissipation']
        if hasattr(THERMAL_STORAGE, 'exergy_dest'):
            plot_quantity(TIME, THERMAL_STORAGE.exergy_dest, fig1, ax1)
            legend1 += ['Ex_D thermal storage']
        if hasattr(HEAT_PUMP, 'exergy_dest'):
            plot_quantity(TIME, HEAT_PUMP.exergy_dest, fig1, ax1)
            legend1 += ['Ex_D heat pump']
        if hasattr(HEAT_PRODUCTION, 'exergy_dest'):
            plot_quantity(TIME, HEAT_PRODUCTION.exergy_dest, fig1, ax1)
            legend1 += ['Ex_D CCIAG']
        if hasattr(HEAT_NODE_AFT_HP, 'exergy_dest'):
            plot_quantity(TIME, HEAT_NODE_AFT_HP.exergy_dest, fig1, ax1)
            legend1 += ['Ex_D node 3']
        if hasattr(DISTRICT_HEAT_LOAD, 'exergy_dest'):
            plot_quantity(TIME, DISTRICT_HEAT_LOAD.exergy_dest, fig1, ax1)
            legend1 += ['Ex_D district heating']
        plt.legend(legend1)

        # if hasattr(HEAT_PUMP, 'exergy_dest_f'):
        #     fig3 = plt.figure(3)
        #     ax3 = plt.axes()
        #     plt.title('HEAT PUMP')
        #     plt.xlabel('time [h]')
        #     plt.ylabel('Energy or exergy [kW]')
        #     legend3 = []
        #     plot_quantity(TIME, HEAT_PUMP.heat_consumption_unit.exergy,
        #                   fig3, ax3, color='darkorange')
        #     legend3 += ['Thermal exergy consumption']
        #     plot_quantity(TIME, HEAT_PUMP.elec_consumption_unit.exergy,
        #                   fig3, ax3, color='gold')
        #     legend3 += ['Electrical exergy consumption']
        #     plot_quantity(TIME, HEAT_PUMP.heat_production_unit.exergy,
        #                   fig3, ax3, color='red')
        #     legend3 += ['Thermal exergy production']
        #     plot_quantity(TIME, HEAT_PUMP.exergy_dest,
        #                   fig3, ax3, color='black')
        #     legend3 += ['Exergy destruction']
        #     plt.legend(legend3)

        # if hasattr(HEAT_PRODUCTION, 'exergy_dest_f'):
        #     fig4 = plt.figure(4)
        #     ax4 = plt.axes()
        #     plt.title('CCIAG')
        #     plt.xlabel('time [h]')
        #     plt.ylabel('Energy [kW] or Exergy [kW]')
        #     legend4 = []
        #     if hasattr(HEAT_PRODUCTION, 'p'):
        #         plot_quantity(TIME, HEAT_PRODUCTION.p, fig4, ax4,
        #                       color='darkorange')
        #         legend4 += ['Thermal power']
        #     if hasattr(HEAT_PRODUCTION, 'exergy'):
        #         plot_quantity(TIME, HEAT_PRODUCTION.exergy, fig4, ax4,
        #                       color='red')
        #         legend4 += ['Exergy']
        #     if hasattr(HEAT_PRODUCTION, 'exergy_dest'):
        #         plot_quantity(TIME, HEAT_PRODUCTION.exergy_dest, fig4, ax4,
        #                       color='black')
        #         legend4 += ['Exergy destruction']
        #     plt.legend(legend4)

        # fig5 = plt.figure(5)
        # ax5 = plt.axes()
        # plt.title('HEAT NODE AFTER HEAT PUMP')
        # plt.xlabel('Time [h]')
        # plt.ylabel('Exergy [kW]')
        # legend5 = []
        # if hasattr(HEAT_NODE_AFT_HP, 't_out'):
        #     plot_quantity(TIME, HEAT_NODE_AFT_HP.t_out, fig5, ax5)
        #     legend5 += ['Outlet temperature']
        # if hasattr(HEAT_PUMP.heat_production_unit, 'exergy'):
        #     plot_quantity(TIME, HEAT_PUMP.heat_production_unit.exergy,
        #                   fig5, ax5)
        #     legend5 += ['Exergy from heat pump']
        # if hasattr(HEAT_PRODUCTION, 'exergy'):
        #     plot_quantity(TIME, HEAT_PRODUCTION.exergy, fig5, ax5)
        #     legend5 += ['Exergy from CCIAG']
        # if hasattr(HEAT_NODE_AFT_HP, 'exergy'):
        #     plot_quantity(TIME, HEAT_NODE_AFT_HP.exergy, fig5, ax5)
        #     legend5 += ['Exergy to district heating']
        # if hasattr(HEAT_NODE_AFT_HP, 'exergy_dest'):
        #     plot_quantity(TIME, HEAT_NODE_AFT_HP.exergy_dest, fig5, ax5)
        #     legend5 += ['Ex_D within node 3']
        # plt.legend(legend5)

        # fig6 = plt.figure(6)
        # ax6 = plt.axes()
        # plt.title('CONSO')
        # plt.xlabel('Temps [h]')
        # plt.ylabel('Power [kW], Exergy [kW] or Temperature [°C]')
        # legend6 = []
        # plot_quantity(TIME, DISTRICT_HEAT_LOAD.p, fig6, ax6)
        # legend6 += ['Power']
        # if hasattr(DISTRICT_HEAT_LOAD, 't_heat'):
        #     if isinstance(DISTRICT_HEAT_LOAD.t_heat, list):
        #         plot_quantity(TIME, DISTRICT_HEAT_LOAD.t_heat, fig6, ax6,
        #                       color='orange')
        #         legend6 += ['Temperature']
        # if hasattr(DISTRICT_HEAT_LOAD, 'exergy'):
        #     plot_quantity(TIME, DISTRICT_HEAT_LOAD.exergy, fig6, ax6,
        #                   color='red')
        #     legend6 += ['Exergy']
        # if hasattr(DISTRICT_HEAT_LOAD, 'exergy_dest'):
        #     plot_quantity(TIME, DISTRICT_HEAT_LOAD.exergy_dest, fig6, ax6,
        #                   color='black')
        #     legend6 += ['Exergy destruction']
        # plt.legend(legend6)

        fig7 = plt.figure(7)
        ax7 = plt.axes()
        plt.title('STORAGE')
        plt.xlabel('Time [h]')
        plt.ylabel('Energy [kWh]')
        legend7 = []
        plot_quantity(TIME, THERMAL_STORAGE.e, fig7, ax7)
        legend7 += ['Stored energy']
        if hasattr(THERMAL_STORAGE, 'exergy_dest_f'):
            plot_quantity(TIME, THERMAL_STORAGE.exergy, fig7, ax7)
            legend7 += ['Stored exergy']
            plot_quantity(TIME, THERMAL_STORAGE.exergy_dest, fig7, ax7)
            legend7 += ['Exergy destruction']
        plt.legend(legend7)

        # plot_node_energetic_flows(HEAT_NODE_BEF_VALVE)
        # plot_node_energetic_flows(HEAT_NODE_AFT_VALVE)
        plot_node_energetic_flows(HEAT_NODE_AFT_HP)
        plt.show()

    elif LpStatus[MODEL.status] == 'Infeasible':
        print("Sorry, the optimisation problem has no feasible solution !")
    elif LpStatus[MODEL.status] == 'Unbounded':
        print("The cost function of the optimisation problem is unbounded !")
    elif LpStatus[MODEL.status] == 'Undefined':
        print("Sorry, a feasible solution has not been found (but may exist). "
              "PuLP does not manage to interpret the solver's output, "
              "the infeasibility of the MILP problem may have been "
              "detected during presolve")
    else:
        print("Sorry, the optimisation problem has not been solved.")


if __name__ == "__main__":
    # *** OPTIMIZATION PARAMETERS *** #
    WORK_PATH = os.getcwd()
    ELEC_TO_HEAT_RATIO = 0.85
    CAPA_STORAGE = 30000  # Storage capacity (kWh)
    PC_MAX_STORAGE = CAPA_STORAGE / 3  # 6700
    PD_MAX_STORAGE = CAPA_STORAGE / 3  # 6700
    # PC_MIN_STORAGE = PD_MIN_STORAGE = 0.15 * PC_MAX_STORAGE
    PC_MIN_STORAGE = PD_MIN_STORAGE = 200
    SOC_0_STORAGE = 0  # Initial state of charge of 0%

    # Carrier LST 35 °C TO 85 °C
    # P_MAX_HP = 1260
    # COP = 3
    # WASTE_HEAT_TEMP = 35
    # STORAGE_LOSSES = 0.01/24  # %/day based on the energy stored currently
    # P_MAX_BYPASS = 0  # No Low-T by-pass
    # # P_MAX_BYPASS = 249.2 # Low-T by-pass to pre-heat DHW from 10 °C to 45 °C

    # -- Carrier LST from 50 °C TO 85 °C --
    # # P_MAX_HP = 766  # FOR Q_IN (50 °C) = Q_IN (35 °C)
    # # P_MAX_HP = 1260  # FOR P_MAX_HP (T_in = 50 °C) = P_MAX_HP (T_in = 35 °C)
    # P_MAX_HP = 881  # FOR Q_OUT (T_in = 50 °C) = Q_OUT (T_in = 35 °C)
    # COP = 4.29
    # WASTE_HEAT_TEMP = 50
    # STORAGE_LOSSES = 0.02 / 24  # %/day based on the energy stored currently
    # P_MAX_BYPASS = 0  # No Low-T by-pass
    # # P_MAX_BYPASS = 436.1  # Low-T by-pass to pre-heat DHW from 10 °C to 45 °C

    # No heat pump (Waste heat is at 85 °C)
    P_MAX_HP = 0
    COP = 1.5
    WASTE_HEAT_TEMP = 85
    STORAGE_LOSSES = 0.0433 / 24  # %/day based on the energy stored currently
    P_MAX_BYPASS = 50000  # Unlimited by-pass
    # P_MAX_BYPASS = 1260 * 4.29 # By-pass limited to Q_out_HP

    # *** RUN MAIN ***
    MODEL, TIME, LNCMI, DISTRICT_HEAT_LOAD, HEAT_PUMP, HEAT_PRODUCTION, \
    DISSIPATION, THERMAL_STORAGE, HEAT_NODE_BEF_VALVE, HEAT_NODE_AFT_VALVE, \
    HEAT_NODE_AFT_HP = main(
        work_path=WORK_PATH, elec2heat_ratio=ELEC_TO_HEAT_RATIO,
        pc_max=PC_MAX_STORAGE, self_disch_t=STORAGE_LOSSES,
        pd_max=PD_MAX_STORAGE, pc_min=PC_MIN_STORAGE,
        pd_min=PD_MIN_STORAGE, e_max=CAPA_STORAGE, cop_hp=COP,
        pmax_elec_hp=P_MAX_HP, storage_soc_0=SOC_0_STORAGE,
        temp_wh=WASTE_HEAT_TEMP, pmax_bypass=P_MAX_BYPASS)

    # *** SHOW THE RESULTS ***
    print_results()
