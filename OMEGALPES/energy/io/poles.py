#! usr/bin/env python3
#  -*- coding: utf-8 -*-


"""
    Description to do
"""


class FlowPole(dict):
    """
    Interface for basics flux poles
    """

    def __init__(self, flow='flow', direction='in'):
        """

        :param flow:
        :type flow:
        :param direction:
        :type direction:
        """
        self.flow = flow
        self.direction = direction


class Epole(FlowPole):
    """
    ** Description **
    Definition of an energetic pole, power and power
    flow direction convention 'in' or 'out'
    """

    def __init__(self, p, direction, energy_type=None):
        FlowPole.__init__(self, flow='p', direction='direction')
        self.energy_type = energy_type
        self.update({self.flow: p, self.direction: direction})
