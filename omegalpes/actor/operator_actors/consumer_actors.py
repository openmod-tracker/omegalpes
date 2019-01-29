#! usr/bin/env python3
# -*- coding: utf-8 -*-

"""
** This module describes the Consumer actor **

..

    Copyright 2018 G2Elab / MAGE

    Licensed under the Apache License, Version 2.0 (the "License");
    you may not use this file except in compliance with the License.
    You may obtain a copy of the License at

         http://www.apache.org/licenses/LICENSE-2.0

    Unless required by applicable law or agreed to in writing, software
    distributed under the License is distributed on an "AS IS" BASIS,
    WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
    See the License for the specific language governing permissions and
    limitations under the License.
"""

from .operator_actors import OperatorActor
from ...general.optimisation.elements import Constraint, Objective
from ...energy.units.consumption_units import ConsumptionUnit
from ...energy.energy_nodes import EnergyNode

__docformat__ = "restructuredtext en"


class Consumer(OperatorActor):
    """
    **Description**
        Consumer class inherits from the the class OperatorActor. It enables
        one to model a consumer actor.
    """

    def __init__(self, name, operated_unit_list):
        OperatorActor.__init__(self, name=name,
                               operated_unit_type_tuple=(ConsumptionUnit,
                                                         EnergyNode),
                               operated_unit_list=operated_unit_list)

    # OBJECTIVES #
    # Energy objectives
    def minimize_consumption(self, obj_operated_unit_list, weight=1):
        """
        To create the objective in order to minimize the consumption of the
        consumer's units (all or part of them).
        :param obj_operated_unit_list: List of units on which the
        objective will be applied. Might be empty.
        :param weight: Weight coefficient for the objective
        """
        final_operated_unit_list = self._check_operated_unit_list(
            obj_operated_unit_list)
        for operated_unit in final_operated_unit_list:
            operated_unit.minimize_consumption(weight=weight)

    def maximize_consumption(self, obj_operated_unit_list, weight=1):
        """
        To create the objective in order to maximize the consumption of the
        consumer's units (all or part of them).
        :param obj_operated_unit_list: List of units on which the objective
        will be applied. Might be empty.
        :param weight: Weight coefficient for the objective
        """
        final_operated_unit_list = self._check_operated_unit_list(
            obj_operated_unit_list)
        for operated_unit in final_operated_unit_list:
            operated_unit.maximize_consumption(weight=weight)

    # Economic objectives
    def minimize_consumption_cost(self, obj_operated_unit_list, weight=1):
        """
        To create the objective in order to minimize the expenses due to the
        consumer's units (all or part of them).
        :param obj_operated_unit_list: List of units on which the objective
        will be applied. Might be empty.
        :param weight: Weight coefficient for the objective
        """
        final_operated_unit_list = self._check_operated_unit_list(
            obj_operated_unit_list)
        for operated_unit in final_operated_unit_list:
            operated_unit.minimize_consumption_cost(weight=weight)

    # CO2 objectives
    def minimize_co2_consumption(self, obj_operated_unit_list, weight=1):
        """
        To create the objective in order to minimize the co2 emissions due to
        the consumer's units (all or part of them).
        :param obj_operated_unit_list: List of units on which the objective
        will be applied. Might be empty.
        :param weight: Weight coefficient for the objective
        """
        final_operated_unit_list = self._check_operated_unit_list(
            obj_operated_unit_list)
        for operated_unit in final_operated_unit_list:
            self.min_co2_consumption = Objective(name='min_co2_consumption{}'
                                                 .format(operated_unit.name),
                                                 exp='lpSum('
                                                     '{}_consumption_co2[t] '
                                                     'for t in time.I)'
                                                 .format(operated_unit.name),
                                                 weight=weight,
                                                 parent=self)
