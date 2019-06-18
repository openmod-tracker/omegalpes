#! usr/bin/env python3
#  -*- coding: utf-8 -*-

from .exergy_unit import ExergyUnit
from ...general.optimisation.elements import Quantity, DynamicConstraint, \
    Objective, Constraint

__docformat__ = "restructuredtext en"


class ExergyConsumptionUnit(ExergyUnit):
    def __init__(self, time, name, energy_type=None, t0=8,
                 t_heat=None, exergy_dest_f=None, node_3_name=None
                 , p_ecs=None, t_ecs=None, t_chauf=None):
        if name is 'district_heat_load':
            if t_heat is None:
                self.exergy_dest_f = exergy_dest_f
                self.exergy = Quantity(name='exergy', vlen=time.LEN, unit='kW',
                                       description='Exergy content of the '
                                       'energy flow within this unit',
                                       parent=self)
                self.calc_exergy = DynamicConstraint(
                               name='calc_exergy',
                               exp_t='{0}_exergy[t] == {0}_p[t] * '
                                     '(1 -({1}+273.15)/({2}_t_out[t]+273.15))'
                                     '*time.DT'
                                     .format(self.name, t0, node_3_name),
                               t_range='for t in time.I', parent=self)
            else:
                ExergyUnit.__init__(self, time=time, name=name,
                                    energy_type=energy_type, t0=t0, t_heat=t_heat,
                                    exergy_dest_f=exergy_dest_f)
        else:
            ExergyUnit.__init__(self, time=time, name=name,
                                energy_type=energy_type, t0=t0, t_heat=t_heat,
                                exergy_dest_f=exergy_dest_f)
        self.time = time
        self.name = name
        if p_ecs is not None:
            self.p_ecs = Quantity(name='p_ecs', value=p_ecs, parent=self,
                                  vlen=self.time.LEN)
        self.exergy_dest = Quantity(name='exergy_dest', description=
                                    'Exergy destruction within this unit',
                                    lb=0, vlen=self.time.LEN, parent=self)
        self.exd_tot = Quantity(name='exd_tot', unit='kWh', parent=self,
                                description='total exergy destruction', vlen=1)
        self.calc_exd_tot = Constraint(name='calc_exd_tot', parent=self,
                                       exp='{0}_exd_tot == time.DT * lpSum({0}_'
                                           'exergy_dest[t] for t in time.I)'
                                           .format(self.name))

        """ Calculate exergy destruction within this unit """
        if exergy_dest_f is None:
            self.exergy_dest = None
        else:
            if p_ecs is not None:
                self.calc_exergy_dest = DynamicConstraint(
                        name='calc_exergy_dest',
                        exp_t='{0}_exergy_dest[t] == {0}_exergy[t] '
                        '-{0}_p_ecs[t]*(1-({1}+273.15)/({2}+273.15)) '
                        '-({0}_p[t]-{0}_p_ecs[t])*(1-({1}+273.15)/({3}+273.15))'
                        .format(self.name, t0, t_ecs, t_chauf),
                        t_range='for t in time.I', parent=self)
            else:
                if isinstance(exergy_dest_f, (int, float)):
                    self.calc_exergy_dest = DynamicConstraint(
                    name='calc_exergy_dest',
                    exp_t='{0}_exergy_dest[t] == {1} * {0}_exergy[t]'
                          .format(self.name, exergy_dest_f),
                    t_range='for t in time.I', parent=self)
                elif isinstance(exergy_dest_f, list):
                    if len(exergy_dest_f) != self.time.LEN:
                        raise IndexError('The exergy destruction factor vector'
                                     'should be the same size of the time'
                                     'vector.')
                    else:
                        self.calc_exergy_dest = DynamicConstraint(
                        name='calc_exergy_dest',
                        exp_t='{0}_exergy_dest[t] == {1}[t] * {0}_exergy[t]'
                              .format(self.name, exergy_dest_f),
                        t_range='for t in time.I', parent=self)
                else:
                    raise TypeError('The exergy destruction factor is a {0} but it'
                                'should be an int, a float or a list.'.format(
                                    type(exergy_dest_f)))

    def minimize_exergy(self, weight=1):
        """ This is the main objective of any exergetic optimization."""
        if self.exergy_dest_f is not None:
            self.min_exergy = Objective(name='min_exergy',
                                        exp='lpSum({0}_exergy[t] '
                                            'for t in time.I)'.
                                        format(self.name), weight=weight,
                                        parent=self)
        else:
            raise ValueError("You should specify a factor of exergy destruction"
                             "before trying to minimize exergy destruction.")

    def minimize_exergy_destruction(self, weight=1):
        """ This is the main objective of any exergetic optimization."""
        if self.exergy_dest_f is not None:
            self.min_exergy_dest = Objective(name='min_exergy_destruction',
                                             exp='lpSum({0}_exergy_dest[t] '
                                                 'for t in time.I)'.
                                             format(self.name), weight=weight,
                                             parent=self)
        else:
            raise ValueError("You should specify a factor of exergy destruction"
                             "before trying to minimize exergy destruction.")
