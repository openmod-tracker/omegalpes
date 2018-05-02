# coding=utf-8 #

"""
    To fill
"""

from pulp import *
from ENIGMa.general.optim_models import OptimisationModel
from ENIGMa.general.optim_elements import ExternalConstraint
from ENIGMa.general.time import TimeUnit
from ENIGMa.energy.units.consumption_units import FixedConsumptionUnit, VariableConsumptionUnit
from ENIGMa.energy.units.storage_units import ThermoclineStorage
from ENIGMa.energy.units.conversion_units import ConversionUnit, HeatPump
from ENIGMa.energy.units.production_units import ProductionUnit
from ENIGMa.energy.energy_nodes import EnergyNode
from ENIGMa.general.optim_models import DynamicConstraint, Objective
from .load_forecast.load_forecast import consumption_forecast


## PARAMETERS ##
storage_config = 1

lncmi_pmax = 24000
e_lncmi = 1400
max_dissip_power = 12000


# Create an empty model
model = OptimisationModel(name='lncmi_model')
time = TimeUnit(TBEG='16/04', TEND='22/04', step='hour', year=2018)

# Create the LNCMI
lncmi = ConversionUnit(time, 'lncmi', pmax_in=lncmi_pmax, energy_type_in='Electrical', energy_type_out='Heat',
                       efficiency=0.85)
lncmi.set_energy_limits_on_time_period(e_min=e_lncmi, e_max=e_lncmi, sens='in')

# Create units for heat dissipation and export from the LNCMI
dissipation = VariableConsumptionUnit(time, 'dissipation', pmax=max_dissip_power, energy_type='Heat')
export = VariableConsumptionUnit(time, 'export', energy_type='Heat')

# Create the district heat load
heat_load = consumption_forecast()

district_heat_load = FixedConsumptionUnit(time, 'district_heat_load', p=heat_load, energy_type='Heat')

# Storage configurations
if storage_config == 1:
    pc_max = 2000
    emax = 10000
elif storage_config == 2:
    pc_max = 5000
    emax = 20000
elif storage_config == 3:
    pc_max = 10000
    emax = 30000
else:
    raise ValueError("The storage configuration should be 1, 2 or 3 and is set to {0}".format(storage_config))

# Create the thermocline storage
thermocline_storage = ThermoclineStorage(time, 'thermocline_storage', pc_max=pc_max, pd_max=pc_max, emax=emax,
                                         high_SOC=0.8)

# Create the heat pump
heat_pump = HeatPump(time, 'Heat_pump', COP=3.25, pmax_in=3638*2/3.25)
# heat_pump._setattr('export_through_heat_pump', DynamicConstraint('Heat_pump_p_out[t] == export_p_in[t]'))

# Create the heat production plants
heat_production = ProductionUnit(time, name='heat_production', energy_type='Heat')

# Create the heat node for the energy flows
heat_node_before_heat_pump = EnergyNode(time, 'heat_node_before_hp', energy_type='Heat')
heat_node_after_heat_pump = EnergyNode(time, 'heat_node_after_hp', energy_type='Heat')

# Add the energy node to the model
heat_node_before_heat_pump.connect_units(lncmi, thermocline_storage, dissipation, export)
heat_node_after_heat_pump.connect_units(heat_production, heat_pump, district_heat_load)
model.addNode(time, heat_node_before_heat_pump, heat_node_after_heat_pump)

# Constraints :
# Definition of the Isere temperature constraint :
#TODO : définir le vecteur T_Drac, les constantes m_flow_Drac et Cp_H2O, et les différentes puissances impliquées.
isere_temp_constr = ExternalConstraint(name='isere_temp_constr',
                                    exp_t='T_Drac+(P_LNCMI_OUT[t]-P_PAC_in_th[t]-P_sto_in[t])/(m_flow_Drac*Cp_H2O)<=29',
                                    t_range='for t in time.I[:-1]', parent=None)
# Objective : Minimize the part of the heat load covered by the heat production plants
model.setObjective(Objective("heat_production_e_out"))

# Optimization process
model.writeLP('optim_models\lncmi_study_case.lp')
print("\n - - - - - RUN OPTIMIZATION - - - - - ")
model.solve()
model.updateUnits()

# Print results
if LpStatus[model.status] == 'Optimal':
    print("\n - - - - - OPTIMIZATION RESULTS - - - - - ")
    print("{0} % of the load comes from the LNCMI".format(export.e_in/district_heat_load.e_in*100))

elif LpStatus[model.status] == 'Infeasible':
    print("Sorry, the problem is infeasible !")