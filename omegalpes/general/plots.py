#! usr/bin/env python3
#  -*- coding: utf-8 -*-

"""
**Description**
    This  module includes the display tools
"""

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
from ..energy.energy_nodes import EnergyNode
from ..energy.units.production_units import ProductionUnit
from ..energy.units.storage_units import StorageUnit


def plot_node_energetic_flows(node):
    """
    ** Description **
        This function allows to plot the energy flows through an EnergyNode
        The display is realized :
            - with histograms for production and storage flow
            - with dashed curve for consumption flow

    :param node: EnergyNode
    """
    matplotlib.style.use('seaborn')

    if not isinstance(node, EnergyNode):
        raise TypeError('The element {0} should be an EnergyNode.'.format(node))
    energy_fig = plt.figure()

    print(
        "\nPreparing to plot the energetic flows through the node {0}.".format(
            node.name))

    cons = energy_fig.add_subplot(111)
    previous_energy_production = [
                                     0] * node.time.LEN  # Build the base to
    # the bar graph

    # For all production units connected to the node
    prod_colors = ['tomato', 'orange', 'gold', 'coral', 'chocolate', 'maroon',
                   'salmon', 'saddlebrown', 'crimson',
                   'mediumvioletred']
    color_nb = 0
    flows = node.get_flows()
    for flow in flows:
        print(("\tAdd power from {0}.".format(flow.parent.name)))
        if isinstance(flow.parent,
                      (ProductionUnit, StorageUnit)) or node.is_import_flow(
                flow):
            energy_prod = list(
                flow.value.values())  # Get the energy production profiles
            label = flow.parent.name

            if isinstance(flow.parent, StorageUnit):
                energy_prod = list(max(-1 * p, 0) for p in flow.value.values())
                label = flow.parent.name + ' discharge'
            try:
                plt.bar(node.time.I, energy_prod,
                        bottom=[previous_energy_production[t] for t
                                in range(node.time.LEN)],
                        label=label, color=prod_colors[color_nb])
                color_nb += 1

            except IndexError:
                plt.bar(node.time.I, energy_prod,
                        bottom=[previous_energy_production[t] for t
                                in range(node.time.LEN)],
                        label=flow.parent.name)

            for t in range(node.time.LEN):
                previous_energy_production[t] += energy_prod[t]

            if isinstance(flow.parent, StorageUnit):
                energy_cons = list(min(-1 * p, 0) for p in flow.value.values())
                plt.bar(node.time.I, energy_cons,
                        label=flow.parent.name + ' charge',
                        color=prod_colors[color_nb])
                color_nb += 1
        else:
            if isinstance(flow.value, list):
                energy_cons = flow.value
            elif isinstance(flow.value, dict):
                energy_cons = list(
                    flow.value.values())  # Get the energy
                # consumption/storage profiles
            cons.plot(energy_cons, marker='.', label=flow.parent.name,
                      linewidth=0.8,
                      color=prod_colors[color_nb], linestyle='--')
            color_nb += 1

    # for flow in node._exports:
    #     export = list(flow.value.values())
    #     cons.plot(export, marker='x', label='export')

    plt.title(
        'Power flow for the units connected to the node {0}'.format(node.name))
    if node.time.DT == 1:
        plt.xlabel('Time (hours)')
        plt.ylabel("Hourly mean power (kW)")
    elif node.time.DT == 24:
        plt.xlabel('Time (days)')
        plt.ylabel("Daily total energy (kWh)")

    plt.legend()
    return plt



def plot_energy_mix(node):
    if not isinstance(node, EnergyNode):
        raise TypeError('The element {0} should be an EnergyNode.'.format(node))
    data = []
    legend = []

    fig, ax = plt.subplots()
    plt.axis('equal')  # Should be a circle

    flows = node.get_flows()
    for flow in flows:
        if isinstance(flow.parent, ProductionUnit):
            energy_prod = sum(flow.value.values())
            data.append(energy_prod)
            legend.append(flow.parent.name)

    ax.pie(data, labels=legend, autopct='%1.1f%%')

    plt.title('Energy mix of the node {0}'.format(node.name))


def plot_quantity(time, q, fig=None, ax=None, color=None):
    """
    **Description**
        Function that plots a OMEGALPES.general.optimisation.elements.Quantity

    **Attributes**
        - q is the Quantity
        - fig could be None, a matplotlib.pyplot.Figure or Axes for multiple
        plots

    **Returns**
        - arg1 the matplotlib.pyplot.Figure handle object
        - arg2 the matplotlib.pyplot.Axes handle object
        - arg3 the matplotlib.pyplot.Line2D handle object
    """

    v = getattr(q, 'value')

    if fig is None:
        fig = plt.figure()
        ax = fig.add_subplot(111)

    if isinstance(fig, plt.Figure):
        if ax is None:
            ax = fig.add_subplot(111)
        elif not isinstance(ax, plt.Axes):
            raise ValueError(
                'ax should be either NoneType or matplotlib.pyplot.Axes')

    if isinstance(v, list) or isinstance(v, np.ndarray):
        try:
            ld = ax.plot(time.I, v, 'x-', color=color)
            fig.canvas.draw()

        except ValueError:
            ld = ax.plot(np.arange(0, len(v) * time.DT, time.DT), v, 'x-',
                         color=color)

    elif isinstance(v, dict):
        ind = list(v.keys())
        val = list(v.values())
        lst = np.array([ind, val]).transpose()
        # lst = np.array([ind, val], ndmin=2)
        lst = lst[lst[:, 0].argsort()]
        ind = lst[:, 0]
        val = lst[:, 1]
        ld = ax.plot(ind * time.DT, val, 'x-', color=color)

    else:
        raise TypeError(
            'Type {0} is not supported for the plot'.format(
                type(v)))

    return ld, ax, fig
