#! usr/bin/env python3
#  -*- coding: utf-8 -*-

"""
This module defines all classes, methods, equations and parameters necessary
for exergy evaluation of conversion units.
"""

from ...general.optimisation.elements import Quantity, DynamicConstraint, \
    Objective, Constraint

__docformat__ = "restructuredtext en"


class ExergyHeatPump:
    """Exergetic evaluation of a Heat Pump. """
    def __init__(self, time, name, heat_in=None, elect_in=None, heat_out=None,
                 exergy_dest_f=None):
        self.name = name
        self.time = time
        self.exergy_dest_f = exergy_dest_f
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

        if exergy_dest_f is not None:
            self.calc_exergy_dest = DynamicConstraint(
                name='calc_exergy_dest',
                exp_t='{0}_exergy_dest[t] == {1}_exergy[t] + {2}_exergy[t] '
                      '- {3}_exergy[t]'.format(self.name, heat_in.name,
                                               elect_in.name, heat_out.name),
                t_range='for t in time.I', parent=self)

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
