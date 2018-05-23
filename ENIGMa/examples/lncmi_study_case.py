# coding=utf-8 #

"""
    To fill
"""

from pulp import *

from ENIGMa.energy.energy_nodes import EnergyNode
from ENIGMa.energy.units.consumption_units import FixedConsumptionUnit, VariableConsumptionUnit
from ENIGMa.energy.units.conversion_units_new import ElectricalToHeatConversionUnit, HeatPump
from ENIGMa.energy.units.production_units import ProductionUnit
from ENIGMa.energy.units.storage_units import ThermoclineStorage
from ENIGMa.examples.load_forecast.load_forecast import consumption_forecast
from ENIGMa.general.optim_models import OptimisationModel
from ENIGMa.general.time import TimeUnit
from ENIGMa.general.utils import plotQuantity, plt

## PARAMETERS ##
storage_config = 1
ILL_ON = True # ILL in operation or not
lncmi_pmax = 24000
e_lncmi = 14000000 / 52 # énergie fatale produite par le LNCMI sur une semaine (par an /52)
cciag_pmax = 2000 # quelle limite pour la CCIAG?

# Creating an empty model
model = OptimisationModel(name='lncmi_model')
time = TimeUnit(TBEG='16/04', TEND='22/04', step='hour', year=2018)

# LNCMI CREATION
# Create the LNCMI unit
lncmi = ElectricalToHeatConversionUnit(time, 'lncmi', pmax_in_elec=24000, pmax_in_heat=1, elec_to_heat_ratio=0.85)
lncmi.elec_consumption_unit.set_energy_on_time_period(e_value=e_lncmi, sens='in')

# Creating units for heat dissipation and exporting from the LNCMI

# TODO : Change the text file with temperatures of the Drac river, change the value of flow and check equations
drac_temp_file = open("data/drac_temp", "r")  # Import Drac temperatures (hourly temperatures from 16/04/18 to 22/04/18)
isere_max_temp = 29
rho = 998.30  # Water density at 20 °C [kg·m-3]
cp = 4185.5  # Water specific heat at 15°C [J·kg-1·K-1]
cp /= 3600  # Water specific heat at 15°C [Wh·kg-1·K-1]
max_flow_ILL_ON = 0.5  # Maximum water flow [m3.s-1] when the ILL is in operation (about 4 months a year)
max_flow_ILL_OFF = 0.556 # Maximum water flow [m3.s-1] when the ILL is not in operation.
max_flow=max_flow_ILL_ON if ILL_ON else max_flow_ILL_OFF
# magnet_temp = 35      # Temperature of water out of lncmi magnets [°C]

max_dissip_power = [rho * cp * max_flow * (isere_max_temp - float(temp)) for temp in drac_temp_file]
dissipation = VariableConsumptionUnit(time, 'dissipation', pmax=max_dissip_power, energy_type='Heat')

# STORAGE SYSTEMS CREATION
# Storage configurations
if storage_config == 1:
    pc_max_1 = 2000
    pd_max_1 = pc_max_1
    emax_1 = 10000

    pc_max_2 = 2000
    pd_max_2 = pc_max_2
    emax_2 = 10000

elif storage_config == 2:
    pc_max_1 = 5000
    pd_max_1 = pc_max_1
    emax_1 = 20000

    pc_max_2 = 2000
    pd_max_2 = pc_max_2
    emax_2 = 10000

elif storage_config == 3:
    pc_max_1 = 10000
    pd_max_1 = pc_max_1
    emax_1 = 30000

    pc_max_2 = 2000
    pd_max_2 = pc_max_2
    emax_2 = 10000

else:
    raise ValueError("The storage configuration should be 1, 2 or 3 and is set to {0}".format(storage_config))

# Create the first Thermocline storage (LNCMI side)
thermocline_storage_1 = ThermoclineStorage(time, 'thermocline_storage_1', pc_max=pc_max_1, pd_max=pd_max_1, emax=emax_1)

# Create the second Thermocline storage (consumption side)
thermocline_storage_2 = ThermoclineStorage(time, 'thermocline_storage_2', pc_max=pc_max_2, pd_max=pd_max_2, emax=emax_2)

# HEAT PUMP CREATION
# Create the heat pump
heat_pump = HeatPump(time, 'heat_pump', COP=3.25, pmax_in_elec=3638 * 2 / 3.25)

# DISTRICT HEAT LOAD CREATION
# Create the district heat load
heat_load = consumption_forecast()
district_heat_load = FixedConsumptionUnit(time, 'district_heat_load', p=heat_load, energy_type='Heat')

# CCIAG PRODUCTION CREATION
# Create the heat production plants
heat_production = ProductionUnit(time, name='heat_production', energy_type='Heat', pmax=cciag_pmax)

# HEAT NODES CREATION
# Create the heat node for the energy flows
heat_node_bef_valve_1 = EnergyNode(time, 'heat_node_bef_valve_1', energy_type='Heat')
heat_node_aft_valve_1 = EnergyNode(time, 'heat_node_aft_valve_1', energy_type='Heat')
heat_node_bef_valve_2 = EnergyNode(time, 'heat_node_bef_valve_2', energy_type='Heat')
heat_node_aft_valve_2 = EnergyNode(time, 'heat_node_aft_valve_2', energy_type='Heat')

# Connect units to the nodes
heat_node_bef_valve_1.connect_units(lncmi.heat_production_unit, dissipation)
heat_node_bef_valve_1.export_to_node(heat_node_aft_valve_1)  # Export after the valve 1
heat_node_aft_valve_1.connect_units(thermocline_storage_1, heat_pump.heat_consumption_unit)

heat_node_bef_valve_2.connect_units(heat_pump.heat_production_unit, thermocline_storage_2)
heat_node_bef_valve_2.export_to_node(heat_node_aft_valve_2)  # Export after the valve 2
heat_node_aft_valve_2.connect_units(heat_production, district_heat_load)

# OBJECTIVE CREATION
# Objective : Minimize the part of the heat load covered by the heat production plants
heat_production.minimize_production()

# ADD ALL UNITS TO THE OPTIMIZATION MODEL
model.addUnit(time, lncmi, heat_pump)
model.addNode(time, heat_node_bef_valve_1, heat_node_aft_valve_1, heat_node_bef_valve_2, heat_node_aft_valve_2)

# Constraints :
#TODO : contraintes P>10MW pour valorisation
# RUN OPTIMIZATION
# Optimization process
model.writeLP('optim_models\lncmi_study_case.lp')
print("\n - - - - - RUN OPTIMIZATION - - - - - ")
model.solve()
model.updateUnits()

# Print results
if LpStatus[model.status] == 'Optimal':
    print("\n - - - - - OPTIMIZATION RESULTS - - - - - ")
    print('District consumption during the year = ', district_heat_load.e_in, 'kWh.')
    print('LNMCI consumption = ', lncmi.elec_consumption_unit.e_in)
    print('CCIAG production = ', heat_production.e_out)
    print("{0} % of the load comes from the LNCMI".format(round(lncmi.heat_production_unit.e_out.value /
                                                                district_heat_load.e_in.value * 100)))

    # Show the graph
    fig = plt.figure()
    ax = plt.axes()
    legend = []

    plotQuantity(time, district_heat_load.p_in, fig, ax)
    legend += ['District heat consumption']

    plotQuantity(time, heat_production.p_out, fig, ax)
    legend += ['CCIAG heat production']

    # plotQuantity(time, heat_pump.heat_production_unit.p_out, fig, ax)
    # legend += ['Heat delivered by the heat pump']

    plotQuantity(time, thermocline_storage_1.p, fig, ax)
    legend += ['Thermocline 1']

    plotQuantity(time, thermocline_storage_2.p, fig, ax)
    legend += ['Thermocline 2']

    # plotQuantity(time, heat_node_bef_valve_1.energy_export_to_heat_node_aft_valve_1, fig, ax)
    # legend += ['Recycled heat from the LNCMI']

    plotQuantity(time, lncmi.heat_production_unit.p_out, fig, ax)
    legend += ['LNCMI heat production']

    plt.legend(legend)
    plt.show()

elif LpStatus[model.status] == 'Infeasible':
    print("Sorry, the problem is infeasible !")