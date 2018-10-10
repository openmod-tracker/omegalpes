#! usr/bin/env python3
#  -*- coding: utf-8 -*-

"""
** This module defines the production units**

 The production_units module defines various kinds of production units with
 associated attributes and methods. It includes :
    - ProductionUnit : simple production unit inheriting from EnergyUnit and
 with an outer flow direction. The outside CO2 emissions, the starting cost,
 the operating cost, the minimal operating time, the minimal non-operating time,
 the maximal increasing ramp and the maximal decreasing ramp can be filled.

        3 Objectives are also available :
            * minimize starting cost, operating cost or production.

    - FixedProductionUnit : Production unit with a fixed production profile.
    - VariableProductionUnit : Production unit with a variation of power between
     pmin et pmax.

"""

from pulp import LpBinary
from .energy_units import EnergyUnit
from ...general.optimisation.elements import Constraint, DynamicConstraint
from ...general.optimisation.elements import Quantity
from ...general.optimisation.elements import Objective


class ProductionUnit(EnergyUnit):
    """
     **Description**
        Simple Production unit

    **Attributes**
        * CO2_out: outside CO2 emissions
        * starting_cost: the starting cost
        * operating_cost: the operating cost
        * min_time_on : the minimal operating time
        * min_time_off : the minimal non-operating time
        * max_ramp_up : the  maximal increasing ramp
        * max_ramp_down ; the maximal decreasing ramp
    """

    def __init__(self, time, name, p=None, p_min=1e-5, p_max=1e+5, CO2_out=None,
                 starting_cost=None, operating_cost=None, min_time_on=None,
                 min_time_off=None, max_ramp_up=None, max_ramp_down=None,
                 availability_hours=None, energy_type=None, owner=None):

        EnergyUnit.__init__(self, time, name, flow_direction='out', p=p,
                            p_min=p_min, p_max=p_max, e_min=0,
                            energy_type=energy_type, owner=owner)

        if starting_cost is not None or min_time_on is not None or \
                        min_time_off is not None:
            # Add a variable for start/switch off
            self.start_up = Quantity(name='start_up',
                                     description='The ProductionUnit is '
                                                 'starting :1'
                                                 ' or not :0',
                                     vtype=LpBinary, vlen=time.LEN, parent=self)

            self.switch_off = Quantity(name='switch_off',
                                       description='The ProductionUnit is '
                                                   'switching'
                                                   ' off :1 or not :0',
                                       vtype=LpBinary, vlen=time.LEN,
                                       parent=self)

            # When u[t] = 0 and u[t+1] = 1, start_up[t+1] = 1
            self.def_start_up = DynamicConstraint(
                exp_t='{0}_u[t+1] - {0}_u[t] <= {0}_start_up[t+1]'
                    .format(self.name), t_range='for t in time.I[:-1]',
                name='def_start_up')

            # Else start_up[t+1] = 0
            self.def_no_start_up = DynamicConstraint(
                exp_t='{0}_start_up[t+1] <= ({0}_u[t+1] - {0}_u[t]'
                      ' + 1)/2'.format(self.name),
                t_range='for t in time.I[:-1]',
                name='def_no_start_up')

            # When u[t} = 1 and u[t+1] = 0, switch_off[t+1] = 0
            self.def_switch_off = DynamicConstraint(
                exp_t='{0}_switch_off[t+1] == {0}_start_up[t+1] '
                      '+ {0}_u[t] - {0}_u[t+1]'.format(self.name),
                t_range='for t in time.I[:-1]',
                name='def_switch_off')

            # Def initial start_up
            self.def_init_start_up = Constraint(
                exp='{0}_start_up[0] == {0}_u[0]'.format(self.name),
                name='def_init_start_up', parent=self)

            # Set initial switch_off to 0
            self.def_init_switch_off = Constraint(
                exp='{0}_switch_off[0] == 0'.format(self.name),
                name='def_init_switch_off', parent=self)

        if CO2_out is not None:
            self._calc_CO2_emissions(
                CO2_out)  # Add CO2 emissions from production

        if max_ramp_up is not None:
            self.set_max_ramp_up(max_ramp_up)  # Adding a maximal ramp up

        if max_ramp_down is not None:
            self.set_max_ramp_down(max_ramp_down)  # Adding a maximal ramp down

        if min_time_on is not None:
            self.set_min_up_time(min_time_on)  # Adding a minimum operating time

        if min_time_off is not None:
            self.set_min_down_time(
                min_time_off)  # Adding a minimum non-operating time

        if starting_cost is not None:
            self.calc_starting_cost(starting_cost)  # Adding a starting cost

        if operating_cost is not None:
            self.calc_operating_cost(operating_cost)  # Adding an operating cost

        if availability_hours is not None:
            self.set_av_hours(availability_hours)

    def set_av_hours(self, av_hours):
        # The units is available during a number of hours during the time period
        self.set_availability = Constraint(
            exp='lpSum({dt} * {name}_u[t] for t in time.I) <= {av_h}'
                .format(dt=self.time.DT, name=self.name, av_h=av_hours),
            name='set_availability', parent=self)

    def set_min_up_time(self, min_time_on):
        # When the unit starts, it should be on during min_time_on
        self.set_min_up_time = DynamicConstraint(
            exp_t='{0}_u[t] >= lpSum({0}_start_up[i] for i in range('
                  'max(t - {1} + 1, 0), t))'.format(self.name, min_time_on),
            t_range='for t in time.I', name='set_min_up_time')

    def set_min_down_time(self, min_time_off):
        # When the unit switches off, it should be off during min_time_off
        self.set_min_down_time = DynamicConstraint(
            exp_t='1 - {0}_u[t] >= lpSum({0}_switch_off[i] for i in range('
                  'max(t - {1} + 1, 0), t))'.format(self.name, min_time_off),
            t_range='for t in time.I', name='set_min_down_time')

    def set_max_ramp_up(self, max_ramp_up):
        # When the unit increases its power, this increase is limited to
        # max_ramp_up
        self.set_max_ramp_up = DynamicConstraint(
            exp_t='{0}_p[t+1] - {0}_p[t] <= {1}'.format(self.name, max_ramp_up),
            t_range='for t in time.I[:-1]', name='set_max_ramp_up')

    def set_max_ramp_down(self, max_ramp_down):
        # When the unit decreases its power, this decrease is limited to
        # max_ramp_down
        self.set_max_ramp_down = DynamicConstraint(
            exp_t='{0}_p[t] - {0}_p[t+1] <= {1}'.format(self.name,
                                                        max_ramp_down),
            t_range='for t in time.I[:-1]', name='set_max_ramp_down')

    def calc_starting_cost(self, start_cost):
        self.starting_cost = Quantity(name='starting_cost',
                                      description='Dynamic cost for the start'
                                                  ' of production unit',
                                      lb=0, vlen=self.time.LEN, parent=self)

        self.calc_start_cost = DynamicConstraint(
            exp_t='{0}_starting_cost[t] == {1} * {0}_start_up[t]'.format(
                self.name, start_cost),
            t_range='for t in time.I[:-1]', name='calc_start_cost')

    def calc_operating_cost(self, op_tariff):
        self.operating_cost = Quantity(name='operating_cost',
                                       description='Dynamic cost for the '
                                                   'operation '
                                                   'of the production unit',
                                       lb=0,
                                       vlen=self.time.LEN, parent=self)

        if isinstance(op_tariff, (int, float)):
            self.calc_operating_cost = DynamicConstraint(
                name='calc_operating_cost',
                exp_t='{0}_operating_cost[t] == {1} * '
                      '{0}_p[t] * time.DT'.format(self.name,
                                                  op_tariff),
                t_range='for t in time.I', parent=self)
        elif isinstance(op_tariff, list):
            if len(op_tariff) != self.time.LEN:
                raise IndexError(
                    "Your operating cost should be the size of the time "
                    "period.")
            else:
                self.calc_operating_cost = DynamicConstraint(
                    name='calc_operating_cost',
                    exp_t='{0}_operating_cost[t] == {1}[t] * '
                          '{0}_p[t] * time.DT'.format(self.name,
                                                      op_tariff),
                    t_range='for t in time.I', parent=self)

    # OBJECTIVES #
    def minimize_starting_cost(self, coef=1):
        """

        :param coef: Weight coefficient for the objective
        """
        self.min_start_cost = Objective(name='min_start_cost',
                                        exp='lpSum({0}_starting_cost[t] for t '
                                            'in time.I)'
                                        .format(self.name), coef=coef,
                                        parent=self)

    def minimize_operating_cost(self, coef=1):
        """

        :param coef: Weight coefficient for the objective
        """
        self.min_operating_cost = Objective(name='min_operating_cost',
                                            exp='lpSum({0}_operating_cost[t] '
                                                'for t in time.I)'
                                            .format(self.name), coef=coef,
                                            parent=self)

    def minimize_costs(self, coef=1):
        """

        :param coef: Weight coefficient for the objective
        """
        try:
            self.starting_cost
            self.minimize_starting_cost(coef)
        except NameError or AttributeError:  # TODO : Check if it is
            # NameError or AttributeError
            pass

        try:
            self.operating_cost
            self.minimize_operating_cost(coef)
        except NameError or AttributeError:  # TODO : Check if it is
            # NameError or AttributeError
            pass

    def minimize_production(self, coef=1):
        """

        :param coef: Weight coefficient for the objective
        """
        self.min_production = Objective(name='min_production',
                                        exp='lpSum({0}_p[t] for t in time.I)'
                                        .format(self.name), coef=coef,
                                        parent=self)

    def minimize_time_of_use(self, coef=1):
        """

        :param coef: Weight coefficient for the objective
        """
        self.min_time_of_use = Objective(name='min_time_of_use',
                                         exp='lpSum({0}_u[t] for t in time.I)'
                                         .format(self.name), coef=coef,
                                         parent=self)


class FixedProductionUnit(ProductionUnit):
    """
    **Description**

        Production unit with a fixed production profile.

    **Attributs**

        * p : instantaneous power production known by advance (kW)
        * energy_type : type of energy ('Electrical', 'Heat', ...)
        * owner : stakeholder how owns the production unit

    """

    def __init__(self, time, name: str = 'FPU1', p: list = None, CO2_out=None,
                 starting_cost=None, operating_cost=None, min_time_on=None,
                 min_time_off=None, max_ramp_up=None, max_ramp_down=None,
                 energy_type=None, owner=None):
        ProductionUnit.__init__(self, time=time, name=name, p=p,
                                CO2_out=CO2_out, starting_cost=starting_cost,
                                operating_cost=operating_cost,
                                min_time_on=min_time_on,
                                min_time_off=min_time_off,
                                max_ramp_up=max_ramp_up,
                                max_ramp_down=max_ramp_down,
                                energy_type=energy_type, owner=owner)

        if p is None:
            raise ValueError(
                "You have to define the production profile (p) for the "
                "FixedProductionUnit !")


class VariableProductionUnit(ProductionUnit):
    """
    **Description**

        Production unit with a variation of power between pmin et pmax.

    **Attributs**

        * pmax : maximal instantaneous power production (kW)
        * pmin : minimal instantaneous power production (kW)
        * energy_type : type of energy ('Electrical', 'Heat', ...)
        * owner : stakeholder how owns the production unit

    """

    def __init__(self, time, name='VPU1', pmin=1e-5, pmax=1e+5, CO2_out=None,
                 starting_cost=None, operating_cost=None, min_time_on=None,
                 min_time_off=None, max_ramp_up=None, max_ramp_down=None,
                 energy_type=None, owner=None):
        ProductionUnit.__init__(self, time=time, name=name, p_min=pmin,
                                p_max=pmax, CO2_out=CO2_out,
                                starting_cost=starting_cost,
                                operating_cost=operating_cost,
                                min_time_on=min_time_on,
                                min_time_off=min_time_off,
                                max_ramp_up=max_ramp_up,
                                max_ramp_down=max_ramp_down,
                                energy_type=energy_type, owner=owner)


class ShiftableProductionUnit(VariableProductionUnit):
    def __init__(self, time, name: str, power_values, mandatory=True,
                 CO2_out=None, starting_cost=None, operating_cost=None,
                 energy_type=None, owner=None):

        VariableProductionUnit.__init__(self, time=time, name=name,
                                        pmin=1e-5, pmax=max(power_values),
                                        CO2_out=CO2_out,
                                        starting_cost=starting_cost,
                                        operating_cost=operating_cost,
                                        min_time_on=len(power_values),
                                        min_time_off=None,
                                        max_ramp_up=None,
                                        max_ramp_down=None,
                                        energy_type=energy_type,
                                        owner=owner)

        e_max = sum(power_values)

        if mandatory:
            self.duration = Constraint(exp='lpSum({0}_u[t] for t in time.I) '
                                           '== {1}'.format(self.name,
                                                           len(power_values)),
                                       name='duration', parent=self)
            e_min = e_max

        else:
            self.duration = Constraint(exp='lpSum({0}_u[t] for t in time.I) '
                                           '<= {1}'.format(self.name,
                                                           len(power_values)),
                                       name='duration', parent=self)
            e_min = 0

        self.set_energy_limits_on_time_period(e_min=e_min, e_max=e_max)

        self.power_values = Quantity(name='power_values', opt=False,
                                     value=power_values,
                                     parent=self)
        d = len(power_values)

        for i in range(d):
            cst_name = 'def_{}_power_value'.format(i)

            cmd = 'self.' + cst_name + '  = DynamicConstraint(''name="' + \
                  cst_name + '", exp_t="{0}_p[t] >= {0}_power_values[' + str(i)\
                  + '] * {0}_start_up[t-' + str(i) + ']".format(self.name), ' \
                             't_range="for t in time.I[' + str(i) + ':-1]", ' \
                             'parent=self)'.format(list=list)

            exec(cmd)


class TriangleProduction2(ShiftableProductionUnit):
    """
    **Description**

        Triangle production unit with fixed peak power, time of peak and
        duration.
            >> Only the time of beginning can be modified
            >> Operation can be mandatory or not

    **Attributs**

        * p_peak : maximal power production (kW)
        * t_peak : ratio to indicate when peak appends [0;1]
        * duration : duration of the power delivery (hours)
        * mandatory : indicates if the power delivery is mandatory or not
        * energy_type : type of energy ('Electrical', 'Heat', ...)
        * owner : stakeholder how owns the production unit

    """

    def __init__(self, time, name, p_peak, t_peak, duration, mandatory=True,
                 CO2_out=None, starting_cost=None, operating_cost=None,
                 energy_type=None, owner=None):

        e_max = p_peak * duration / 2
        duration /= time.DT

        if duration < 3:
            raise ValueError('The duration of operation of the '
                             'TriangleProductionUnit should be at least '
                             '3 times longer than the time step.')

        if duration % (1 / t_peak) != 1e-10:
            # FIXME : Allow a pic not on a time step
            raise ValueError('For now, you cannot have a peak not on a time '
                             'step.')

        a_ramp_up = p_peak / (t_peak * duration)
        a_ramp_down = - p_peak / ((1 - t_peak) * duration)

        power_values = []

        for i in range(int(duration * t_peak)):
            power_values.append(a_ramp_up * (0.5 + i))

        for i in range(int(duration * t_peak), int(duration)):
            power_values.append(a_ramp_down * (0.5 + i - duration))

        ShiftableProductionUnit.__init__(self, time=time, name=name,
                                         power_values=power_values,
                                         mandatory=mandatory, CO2_out=CO2_out,
                                         starting_cost=starting_cost,
                                         operating_cost=operating_cost,
                                         energy_type=energy_type, owner=owner)


class SawtoothProduction2(ShiftableProductionUnit):
    """
    **Description**

        Sawtooth production unit with fixed peak power, time, duration and
        number of peaks. No off-time between triangles.
            >> Only the time of beginning can be modified
            >> Operation can be mandatory or not

    **Attributs**

        * p_peak : maximal power production (kW)
        * t_peak : ratio to indicate when peak appends [0;1]
        * duration : duration of the power delivery during a single peak (hours)
        * n_peaks : number of triangles composing the sawtooth profile
        * mandatory : indicates if the power delivery is mandatory or not
        * energy_type : type of energy ('Electrical', 'Heat', ...)
        * owner : stakeholder how owns the production unit

    """

    def __init__(self, time, name, p_peak, t_peak, duration, n_peaks,
                 mandatory=True, CO2_out=None, starting_cost=None,
                 operating_cost=None, energy_type=None, owner=None):

        e_max = n_peaks * p_peak * duration / 2
        duration /= time.DT

        if duration < 3:
            raise ValueError('The duration of operation of the '
                             'TriangleProductionUnit should be at least '
                             '3 times longer than the time step.')

        if duration % (1 / t_peak) >= 1e-10:
            # FIXME : Allow a pic not on a time step
            raise ValueError('For now, you cannot have a peak not on a time '
                             'step.')

        a_ramp_up = p_peak / (t_peak * duration)
        a_ramp_down = - p_peak / ((1 - t_peak) * duration)

        power_values = []

        for i in range(int(duration * t_peak)):
            power_values.append(a_ramp_up * (0.5 + i))

        for i in range(int(duration * t_peak), int(duration)):
            power_values.append(a_ramp_down * (0.5 + i - duration))

        power_values *= n_peaks

        ShiftableProductionUnit.__init__(self, time=time, name=name,
                                         power_values=power_values,
                                         mandatory=mandatory, CO2_out=CO2_out,
                                         starting_cost=starting_cost,
                                         operating_cost=operating_cost,
                                         energy_type=energy_type, owner=owner)
