#! usr/bin/env python3
#  -*- coding: utf-8 -*-

from .exergy_unit import ExergyUnit
from ...general.optimisation.elements import Quantity, DynamicConstraint, \
    Constraint

__docformat__ = "restructuredtext en"


class ExergyProductionUnit(ExergyUnit):
    def __init__(self, time, name, energy_type=None, exergy_dest_f=None, t0=8,
                 t_heat=None, t_node=None):
        self.time = time
        self.name = name
        self.energy_type = energy_type
        self.exergy_dest = Quantity(name='exergy_dest', description=
                                    'Exergy destruction within this unit',
                                    lb=0, vlen=self.time.LEN, parent=self)
        self.exd_tot = Quantity(name='exd_tot', unit='kWh', parent=self,
                                description='total exergy destruction',
                                vlen=1)
        self.calc_exd_tot = Constraint(name='calc_exd_tot', parent=self,
                                       exp='{0}_exd_tot == time.DT * lpSum({0}_'
                                           'exergy_dest[t] for t in time.I)'
                                       .format(self.name))
        ExergyUnit.__init__(self, time=time, name=name,
                            energy_type=energy_type, t0=t0, t_heat=t_heat,
                            exergy_dest_f=exergy_dest_f)
        if t_node is not None:
            self.calc_exergy_dest = DynamicConstraint(
                name='calc_exergy_dest',
                exp_t='{0}_exergy_dest[t] == {0}_p[t] * '
                      '(({1}+273.15)/({2}+273.15)-({1}+273.15)/({3}+273.15))'
                      '+{0}_exergy[t]*{4}'
                      .format(self.name, t0, t_node, t_heat,
                              self.exergy_dest_f),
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
