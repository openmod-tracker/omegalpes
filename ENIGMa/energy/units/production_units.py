# -*- coding: utf-8 -*-

from pulp import *

from .energy_units import EnergyUnit
from ...energy.io.poles import Epole
from ...general.optim_elements import Quantity, Constraint, Objective, DynamicConstraint


class ProductionUnit(EnergyUnit):
    def __init__(self, time, name, p=None, energy_type=None, pmin=0, pmax=None, Peq=None, owner=None,
                 CO2_out=None, prod_price=None, selling_price=None, starting_cost=None, operating_cost=None):
        """

        :type CO2_out: int or float or list - CO2 emission in kg/kWh
        """
        EnergyUnit.__init__(self, time=time, name=name, energy_type=energy_type, p_out=p,
                            pmax_in=0, pmin_out=pmin, pmax_out=pmax, owner=owner, Peq_in=None, Peq_out=Peq)

        self.u = Quantity(name='u', description='The ProductionUnit is working :1 or not :0', vtype=LpBinary,
                          vlen=time.LEN, parent=self)

        # Power/energy limits - set if the production unit is working or not
        if pmin != 0:
            self.p_min = DynamicConstraint(name='p_min', exp_t='{0}_u[t] * {1} - {0}_p_out[t] <= 0'.
                                           format(self.name, self.pmin_out), t_range='for t in time.I')
        else:
            self.p_min = DynamicConstraint(name='p_min', exp_t='{0}_u[t] - {0}_p_out[t] <= 0'.
                                           format(self.name), t_range='for t in time.I')

        self.p_max = DynamicConstraint(name='p_max', exp_t='{0}_u[t] * {1} - {0}_p_out[t] >= 0'.
                                       format(self.name, pmax), t_range='for t in time.I')

        # Add CO2 emissions from production
        if CO2_out is not None:
            self._calc_CO2_emissions(CO2_out)

        # # Adding a selling price
        # if selling_price is not None:
        #     self.selling_price = StaticPricing(time, name='energy_sale', fix_part=0, variable_part=selling_price)
        #     self.add_energy_contract(self.selling_price, exchange_type='selling', other_player=None)
        #
        # # Adding a production price
        # if prod_price is not None:
        #     self.prod_price = StaticPricing(time, name='prod_price', fix_part=0, variable_part=prod_price)
        #     self.add_energy_contract(self.prod_price, exchange_type='buying', other_player=None)

        # Adding a starting cost
        if starting_cost is not None:
            self.calc_starting_cost(starting_cost)

        # Adding an operating cost
        if operating_cost is not None:
            self.calc_operating_cost(operating_cost)

        self.poles = {1: Epole(self.p_out, 'out', energy_type)}

    def calc_starting_cost(self, start_cost):
        self.starting_cost = Quantity(name='starting_cost', description='Dynamic cost for the start of production unit',
                                      lb=0, vlen=self.time.LEN, parent=self)

        self.calc_start_cost_1 = DynamicConstraint(name='calc_start_cost_1', exp_t='{0}_starting_cost[t+1] >= {1} * '
                                                                                   '({0}_u[t+1] - {0}_u[t])'
                                                   .format(self.name, start_cost), t_range='for t in time.I[:-1]')

        self.calc_start_cost_2 = DynamicConstraint(name='calc_start_cost_2', exp_t='{0}_starting_cost[t+1] <= {1} * 0.5'
                                                                                   ' * (1 + {0}_u[t+1] - {0}_u[t])'
                                                   .format(self.name, start_cost), t_range='for t in time.I[:-1]')

    def calc_operating_cost(self, op_tariff):
        self.operating_cost = Quantity(name='operating_cost', description='Dynamic cost for the operation of the '
                                                                          'production unit', lb=0,
                                       vlen=self.time.LEN, parent=self)

        if isinstance(op_tariff, (int, float)):
            self.calc_operating_cost = DynamicConstraint(name='calc_operating_cost',
                                                         exp_t='{0}_operating_cost[t] == {1} * '
                                                               '{0}_p_out[t]'.format(self.name,
                                                                                     op_tariff),
                                                         t_range='for t in time.I', parent=self)
        elif isinstance(op_tariff, list):
            if len(op_tariff) != self.time.LEN:
                raise IndexError("Your operating cost should be the size of the time period.")
            else:
                self.calc_operating_cost = DynamicConstraint(name='calc_operating_cost',
                                                             exp_t='{0}_operating_cost[t] == {1}[t] * '
                                                                   '{0}_p_out[t]'.format(self.name,
                                                                                         op_tariff),
                                                             t_range='for t in time.I', parent=self)

    def _calc_CO2_emissions(self, CO2_out):
        self.CO2_emission = Quantity(name='CO2_emission', vlen=self.time.LEN, parent=self)

        # CO2 emissions
        if isinstance(CO2_out, int) or isinstance(CO2_out, float):
            self.CO2_out = CO2_out
            self.calc_CO2_emission = Constraint(name='calc_CO2_emission',
                                                exp='{0}_CO2_emission[t] == {0}_p_out[t] * {1} for t in time.I'.
                                                format(self.name, self.CO2_out))
        elif isinstance(CO2_out, list):
            if len(CO2_out) == self.time.LEN:
                self.CO2_out = CO2_out

            else:
                self.CO2_out = self.time.select_data_on_period(CO2_out, average=True)

            self.calc_CO2_emission = Constraint(name='calc_CO2_emission',
                                                exp='{0}_CO2_emission[t] == {0}_p_out[t] * {1}[t] for t in time.I'.
                                                format(self.name, self.CO2_out))

    # OBJECTIVES #
    def minimize_starting_cost(self):
        self.min_start_cost = Objective(name='min_start_cost', exp='lpSum({0}_starting_cost[t] for t in time.I)'
                                        .format(self.name), parent=self)

    def minimize_operating_cost(self):
        self.min_operating_cost = Objective(name='min_operating_cost',
                                            exp='lpSum({0}_operating_cost[t] for t in time.I)'
                                            .format(self.name), parent=self)

    def minimize_costs(self):
        self.minimize_starting_cost()
        self.minimize_operating_cost()

    def minimize_production(self):
        self.min_production = Objective(name='min_production', exp='lpSum({0}_p_out[t] for t in time.I)'
                                        .format(self.name), parent=self)


class FixedProductionUnit(ProductionUnit):
    """
    **Description**

        Production unit with a fixed production profile.

    **Attributs**

        * p : instantaneous power production known by advance (kW)
        * energy_type : type of energy ('Electrical', 'Heat', ...)
        * owner : stakeholder how owns the production unit

    """

    def __init__(self, time, name='FPU1', p=None, energy_type=None, owner=None, starting_cost=None,
                 operating_cost=None):
        ProductionUnit.__init__(self, time=time, name=name, energy_type=energy_type, p=p, owner=owner,
                                starting_cost=starting_cost, operating_cost=operating_cost)

        if p is None:
            raise ValueError("You have to define the production profile (p) for the FixedProductionUnit !")


class VariableProductionUnit(ProductionUnit):
    """
    **Description**

        Production unit with a variation of power between pmin et pmax.

    **Attributs**

        * pmax : maximal instantaneous power production (kW)
        * pmin : minimal instantaneous power production (kW)
        * energy_type : type of energy ('Electrical', 'Heat', ...)
        * owner : stakeholder how owns the production unit
        * Peq : equivalent operating power during a day for a daily step

    """

    def __init__(self, time, name='VPU1', pmin=0, pmax=None, energy_type=None, owner=None, starting_cost=None,
                 operating_cost=None):
        ProductionUnit.__init__(self, time=time, name=name, pmin=pmin, pmax=pmax, energy_type=energy_type,
                                owner=owner, starting_cost=starting_cost, operating_cost=operating_cost)


class PeriodicalProductionUnit(VariableProductionUnit):
    """
    **Description**
        - Variable production unit producing by cycles

    **Example**
        - A production unit always produces during 5 consecutive hours and works 10 times during the time period
            * period_length = 5
            * period_nb = 10
    """

    def __init__(self, time, name='PPU1', pmin=0, pmax=None, period_length=1, period_nb_min=1, period_nb_max=None,
                 energy_type=None, owner=None, starting_cost=None, operating_cost=None):

        VariableProductionUnit.__init__(self, time, name, pmin, pmax, energy_type, owner, starting_cost, operating_cost)

        # Values according to time steps
        if time.step == 'hour':
            time_window = 'range(t, t + {0})'.format(period_length)
            time_window_large = 'range(t, t + 1 + {0})'.format(period_length)
            period_length = period_length
        else:
            # TODO : Adapt for other time steps
            pass

        # Add a binary variable "is_a_period", 0: not a period start, 1: a period start
        self.is_a_period = Quantity(name='is_a_period', vlen=time.LEN, vtype=LpBinary, parent=self)

        # Add constraint(s) to fix the number of periods
        self.set_min_periods_nb = Constraint(exp='lpSum({0}_is_a_period[t] for t in time.I) >= {1}'
                                             .format(self.name, period_nb_min), name='set_min_periods_nb')

        # Add a constraint for the minimal operation time
        self.set_min_operation_time = Constraint(exp='lpSum({0}_u[t] for t in time.I) >= lpSum({0}_is_a_period[t] '
                                                     'for t in time.I) * {1}'.format(self.name, period_length),
                                                 name='set_min_operation_time')

        if period_nb_max:
            self.set_max_periods_nb = Constraint(exp='lpSum({0}_is_a_period[t] for t in time.I) <= {1}'
                                                 .format(self.name, period_nb_max), name='set_max_periods_nb')

            # Add a constraint for the maximal operation time
            self.set_max_operation_time = Constraint(exp='lpSum({0}_u[t] for t in time.I) <= lpSum({0}_is_a_period[t] '
                                                         'for t in time.I)* {1} '.format(self.name, period_length),
                                                     name='set_max_operation_time')

        # Add constraint to define when is_a_period has to be set to 0
        self.def_is_a_period = DynamicConstraint(exp_t='{0} * {1}_is_a_period[t] <= lpSum({1}_u[k] for k in '
                                                 .format(period_length, self.name) + time_window + ')',
                                                 t_range='for t in time.I[:-{0}+1]'.format(period_length),
                                                 name='def_is_a_period', parent=self)

        self.def_is_not_a_period = DynamicConstraint(exp_t='{0}_is_a_period[t] == 0'.format(self.name),
                                                     t_range='for t in time.I[-{0}+1:]'.format(period_length),
                                                     name='def_is_not_a_period', parent=self)

        # Add constraint to define when is_a_period has to be set to 1
        self.def_is_a_period_2 = DynamicConstraint(exp_t='{0} * {1}_is_a_period[t] >= lpSum({1}_u[k] for k in '
                                                   .format(period_length, self.name) + time_window + ') - {0} + 1 '
                                                   .format(period_length),
                                                   t_range='for t in time.I[:-{0}+1]'.format(period_length),
                                                   name='def_is_a_period_2', parent=self)

        # Add a constraint to avoid periods longer than period_length
        self.no_longer_period = DynamicConstraint(exp_t='{0} >= lpSum({1}_u[k] for k in '.format(period_length,
                                                                                                 self.name) +
                                                        time_window_large + ')', t_range='for t in time.I[:-{0}]'
                                                  .format(period_length), name='no_longer_period', parent=self)


class SquareProductionUnit(PeriodicalProductionUnit):
    def __init__(self, time, name='SqPU1', pmax=None, period_length=1, period_nb_min=1, period_nb_max=None,
                 energy_type=None, owner=None, starting_cost=None, operating_cost=None):
        PeriodicalProductionUnit.__init__(self, time, name, pmax, pmax, period_length, period_nb_min, period_nb_max,
                                          energy_type, owner, starting_cost, operating_cost)


class HeatProdUnit(ProductionUnit):
    def __init__(self, time, name, p=None, pmin=0, pmax=None, Peq=None, owner=None, CO2_out=0.5,
                 selling_price=None, supply_price=None, T_out=120):
        ProductionUnit.__init__(self, time, name, p, 'Heat', pmin, pmax, Peq, owner, CO2_out, supply_price,
                                selling_price)


class ElecProdUnit(ProductionUnit):
    def __init__(self, time, name, p=None, pmin=0, pmax=None, Peq=None, owner=None, CO2_out=0.073,
                 selling_price=None, supply_price=None):
        ProductionUnit.__init__(self, time, name, p, 'Electrical', pmin, pmax, Peq, owner, CO2_out, supply_price,
                                selling_price)


class GasProdUnit(ProductionUnit):
    def __init__(self, time, name, p=None, pmin=0, pmax=None, Peq=None, owner=None, CO2_out=0.5,
                 selling_price=None, supply_price=None):
        ProductionUnit.__init__(self, time, name, p, 'Gas', pmin, pmax, Peq, owner, CO2_out, supply_price,
                                selling_price)


class CoalHeatProdUnit(HeatProdUnit):
    def __init__(self, time, name, p=None, pmin=0, pmax=None, Peq=None, owner=None, selling_price=None,
                 supply_price=0.03311, T_out=120):
        HeatProdUnit.__init__(self, time, name, p, pmin, pmax, Peq, owner, CO2_out=0.384, selling_price=selling_price,
                              supply_price=supply_price, T_out=T_out)


class FuelHeatProdUnit(HeatProdUnit):
    def __init__(self, time, name, p=None, pmin=0, pmax=None, Peq=None, owner=None, selling_price=None,
                 supply_price=0.09986, T_out=120):
        HeatProdUnit.__init__(self, time, name, p, pmin, pmax, Peq, owner, CO2_out=0.3, selling_price=selling_price,
                              supply_price=supply_price, T_out=T_out)


class NaturalGasHeatProdUnit(HeatProdUnit):
    def __init__(self, time, name, p=None, pmin=0, pmax=None, Peq=None, owner=None, selling_price=None,
                 supply_price=0.090, T_out=120):
        HeatProdUnit.__init__(self, time, name, p, pmin, pmax, Peq, owner, CO2_out=0.234, selling_price=selling_price,
                              supply_price=supply_price, T_out=T_out)


class WoodHeatProdUnit(HeatProdUnit):
    def __init__(self, time, name, p=None, pmin=0, pmax=None, Peq=None, owner=None, selling_price=None,
                 supply_price=0.03273, T_out=120):
        HeatProdUnit.__init__(self, time, name, p, pmin, pmax, Peq, owner, CO2_out=0.013, selling_price=selling_price,
                              supply_price=supply_price, T_out=T_out)


class GasHeatProdUnit(HeatProdUnit):
    def __init__(self, time, name, p=None, pmin=0, pmax=None, Peq=None, owner=None, selling_price=None,
                 supply_price=None, T_out=120):
        HeatProdUnit.__init__(self, time, name, p, pmin, pmax, Peq, owner, CO2_out=0.274, selling_price=selling_price,
                              supply_price=supply_price, T_out=T_out)


class OtherFossilHeatProdUnit(HeatProdUnit):
    def __init__(self, time, name, p=None, pmin=0, pmax=None, Peq=None, owner=None, selling_price=None,
                 supply_price=None, T_out=120):
        HeatProdUnit.__init__(self, time, name, p, pmin, pmax, Peq, owner, CO2_out=0.32, selling_price=selling_price,
                              supply_price=supply_price, T_out=T_out)


class WasteHeatProdUnit(HeatProdUnit):
    def __init__(self, time, name, p=None, pmin=0, pmax=None, Peq=None, owner=None, selling_price=None,
                 supply_price=0.025, T_out=120):
        HeatProdUnit.__init__(self, time, name, p, pmin, pmax, Peq, owner, CO2_out=0.051, selling_price=selling_price,
                              supply_price=supply_price, T_out=T_out)


class FrenchElecProdUnit(ElecProdUnit):
    def __init__(self, time, name="French_elec_prod_unit"):
        CO2_emission_file = open("./environmental/data/2015_french_electrical_CO2_emissions.txt",
                                 "r")  # TODO : .. instead of .
        # CO2 emission from 2015 electrical production - calculated by RTE
        # http://www.rte-france.com/fr/eco2mix/eco2mix-co2

        annual_CO2_emission_profile = [float(i) for i in CO2_emission_file]
        CO2_emission_profile = time.select_data_on_period(annual_CO2_emission_profile, average=True)

        ElecProdUnit.__init__(self, time, name, CO2_out=CO2_emission_profile)


class PVPanels(ProductionUnit):
    """ This class containts the PV Panels models """

    def __init__(self, time, name='PV1', description='PV Panels always connected to the grid'):
        p = None  # TODO : Create the expression of p for PV panels

        ProductionUnit.__init__(self, time=time, name=name, p=p)
        self.description = description


class WindTurbine(ProductionUnit):
    """ This class contains the Wind Turbine models """

    def __init__(self, time, name='WT1', description='Wind Turbine always connected to the grid'):
        p = None  # # TODO : Create the expression of p for Wind Turbines

        ProductionUnit.__init__(self, name=name, p=p)
        self.description = description
