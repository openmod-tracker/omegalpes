# -*- coding: utf-8 -*-

from pulp import *

from ...general.optim_elements import Quantity, Constraint, DynamicConstraint, Objective
from .energy_units import EnergyUnit
from ..io.poles import Epole


class ConversionUnit(EnergyUnit):
    def __init__(self, time, name, p_out=None, p_in=None, energy_type_out=None, energy_type_in=None, efficiency=1,
                 owner=None, pmin_in=0, pmax_in=None, pmin_out=0, pmax_out=None, Peq_in=None,
                 Peq_out=None, CO2_in=0.5):

        if Peq_out is None and Peq_in is not None:
            Peq_out = efficiency * Peq_in
        elif Peq_out is not None and Peq_in is None:
            Peq_in = Peq_out / efficiency

        EnergyUnit.__init__(self, time=time, name=name, energy_type=(energy_type_out, energy_type_in), owner=owner,
                            pmin_in=pmin_in, pmax_in=pmax_in, pmin_out=pmin_out, pmax_out=pmax_out, Peq_in=Peq_in,
                            Peq_out=Peq_out)

        if p_out is not None and p_in is None:
            self.set_p_out(p_out)

        elif p_in is not None and p_out is None:
            self.set_p_in(p_in)

        elif p_in is not None and p_out is not None:
            raise ValueError('You cannot impose p_in and p_out. Here p_in is set to {0} and p_out to {1}'
                             .format(p_in, p_out))

        else:
            pass  # TODO : When no p_in and no p_out

        # Energy conversion between consumption and production
        self.efficiency = Quantity(name='efficiency', opt=False, value=efficiency, parent=self)

        if isinstance(efficiency, int) or isinstance(efficiency, float):
            self.conversion = DynamicConstraint(name='conversion', exp_t='{0}_p_out[t] == {0}_efficiency * {0}_p_in[t]'
                                                .format(self.name), t_range='for t in time.I')
        elif len(efficiency) == self.time_length:
            self.conversion = DynamicConstraint(name='conversion', exp_t='{0}_p_out[t] == {0}_efficiency[t] * '
                                                                         '{0}_p_in[t]'.format(self.name),
                                                t_range='for t in time.I')
        else:
            raise IndexError("Efficiency should be a mean value or a vector for each time period !")

        # CO2 emissions
        self.CO2_emission = Quantity(name='CO2_emission', vlen=time.LEN, parent=self)

        if isinstance(CO2_in, int) or isinstance(CO2_in, float):
            self.calc_CO2_emission = DynamicConstraint(name='calc_CO2_emission',
                                                       exp_t='{0}_CO2_emission[t] == {0}_p_in[t] * {1}'.
                                                       format(self.name, CO2_in), t_range='for t in time.I')
        elif isinstance(CO2_in, list) and len(CO2_in) == time.LEN:
            self.calc_CO2_emission = DynamicConstraint(name='calc_CO2_emission',
                                                       exp_t='{0}_CO2_emission[t] == {0}_p_in[t] * {1}[t]'.
                                                       format(self.name, CO2_in), t_range='for t in time.I')

        self.poles = {1: Epole(self.p_out, 'out', energy_type_out), 2: Epole(self.p_in, 'in', energy_type_in)}


class HeatPump(ConversionUnit):
    def __init__(self, time, name, COP=3, p_in=None, p_out=None, owner=None, pmin_in=0, pmax_in=None, Peq_in=None,
                 Peq_out=None):
        self.COP = COP

        ConversionUnit.__init__(self, time, name, p_out=p_out, p_in=p_in, energy_type_out='Heat',
                                energy_type_in='Electrical', efficiency=COP, owner=owner, pmin_in=pmin_in,
                                pmax_in=pmax_in, pmin_out=0, pmax_out=None, Peq_in=Peq_in, Peq_out=Peq_out)


    # sink / source