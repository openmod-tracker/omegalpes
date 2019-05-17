#! usr/bin/env python3
#  -*- coding: utf-8 -*-

"""
This module defines all classes, methods, equations and parameters necessary
for exergy evaluation of conversion units.
"""

from ...general.optimisation.elements import Quantity, DynamicConstraint, \
    Objective
from .exergy_unit import ExergyUnit

__docformat__ = "restructuredtext en"


class ExergyHeatPump:
    """Exergetic evaluation of a Heat Pump. """
    def __init__(self, time, name, heat_in=None, elect_in=None, heat_out=None,
                 t0=20, t_low=None, t_high=None, exergy_dest_f=None):
        self.name = name
        self.time = time
        self.exergy_dest_f = exergy_dest_f
        self.exergy_dest = Quantity(name='exergy_dest', description=
                                    'Exergy destruction within this unit',
                                    lb=0, vlen=self.time.LEN, parent=self)
        self.thex_cons_unit = ExergyUnit(time, name + '_thex_cons_unit',
                                         p=heat_in.p, t0=t0, t_heat=t_low,
                                         energy_type=heat_in.energy_type,
                                         exergy_dest_f=exergy_dest_f)
        self.elex_cons_unit = ExergyUnit(time, name + '_elex_cons_unit',
                                         p=elect_in.p,
                                         energy_type=elect_in.energy_type,
                                         exergy_dest_f=exergy_dest_f)
        self.thex_prod_unit = ExergyUnit(time, name + '_thex_prod_unit',
                                         p=heat_out.p, t0=t0, t_heat=t_high,
                                         energy_type=heat_out.energy_type,
                                         exergy_dest_f=exergy_dest_f)
        if exergy_dest_f is not None:
            self.calc_exergy_dest = DynamicConstraint(
                name='calc_exergy_dest',
                exp_t='{0}_exergy_dest[t] == {1}_exergy[t] + {2}_exergy[t] '
                      '- {3}_exergy[t]'.
                    format(self.name, self.thex_cons_unit.name,
                           self.elex_cons_unit.name,
                           self.thex_prod_unit.name),
                t_range='for t in time.I', parent=self)
        else:
            pass

    def minimize_exergy_destruction(self, weight=1):
        """ Objective: to minimize exergy destruction within this unit."""
        if self.exergy_dest_f is not None:
            self.min_exergy_dest = Objective(name='min_exergy_destruction',
                                             exp='lpSum({0}_exergy_dest[t] '
                                                 'for t in time.I)'.
                                             format(self.name), weight=weight,
                                             parent=self)
        else:
            raise ValueError("You should specify a factor of exergy destruction"
                             "before trying to minimize exergy destruction.")
