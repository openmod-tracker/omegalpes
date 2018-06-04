#! usr/bin/env python3
#  -*- coding: utf-8 -*-

"""
**This  module includes the Utils, display and linearizing tools**
"""

import matplotlib.pyplot as plt
import numpy as np

from ..energy.energy_nodes import EnergyNode


def draw_pareto(obj_1, obj_2):
    # Sort the list in ascending order of obj_1
    obj_values = sorted([[obj_1[i], obj_2[i]] for i in range(len(obj_1))])

    # Start the Pareto frontier with the first value in the sorted list
    p_front = [obj_values[0]]

    # Loop through the sorted list
    for pair in obj_values[1:]:
        if pair[1] <= p_front[-1][1]:  # Look for lower values of Y…
            p_front.append(pair)  # … and add them to the Pareto frontier

    # Turn resulting pairs back into a list of obj_1 and obj_2
    p_frontX = [pair[0] for pair in p_front]  # obj_1 on the X-axis
    p_frontY = [pair[1] for pair in p_front]  # obj_2 on the Y-axis

    # Plot a scatter graph of all results
    plt.scatter(obj_1, obj_2)

    # Then plot the Pareto frontier on the bottom
    plt.plot(p_frontX, p_frontY)
    plt.title('Pareto front')
    plt.show()


def plot_quantity(time, q, fig=None, ax=None):
    """
    **Description**
        function that plots a ENIGMa.general.optim_elements.Quantity

    **Attributes**
        - q is the Quantity
        - f could be None, a matplotlib.pyplot.Figure or Axes for multiple plots

    **Returns**
        - arg1 the matplotlib.pyplot.Figure handle object
        - arg2 the matplotlib.pyplot.Axes handle object
        - arg3 the matplotlib.pyplot.Line2D handle object

    **Examples**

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
            ld = ax.plot(time.I, v, 'x-')
            fig.canvas.draw()

        except ValueError:
            ld = ax.plot(np.arange(0, len(v) * time.DT, time.DT), v, 'x-')

    elif isinstance(v, dict):
        ind = list(v.keys())
        val = list(v.values())
        lst = np.array([ind, val]).transpose()
        # lst = np.array([ind, val], ndmin=2)
        lst = lst[lst[:, 0].argsort()]
        ind = lst[:, 0]
        val = lst[:, 1]
        # ind = np.fromiter(lst[:, 0], dtype = float)
        # val = np.fromiter(lst[:, 1], dtype=float)
        ld = ax.plot(ind * time.DT, val, 'x-')

    else:
        raise TypeError(
            'Type {0} is not supported for the plot'.format(
                type(v)))

    return ld, ax, fig


def plot_energetic_flows(node):
    if not isinstance(node, EnergyNode):
        raise TypeError('The element {0} should be an EnergyNode.'.format(node))
    energy_fig = plt.figure()

    print(("\nPreparing to plot the energetic flows through the node {0}.").format(node.name))

    cons = energy_fig.add_subplot(111)
    previous_energy_production = [0] * node.time.LEN  # Build the base to the bar graph

    # For all production units connected to the node
    for flux in node.flux:
        print(("\tAdd power from {0}.".format(flux.parent.name)))
        if flux in node._production_flux:
            energy_prod = list(flux.value.values())  # Get the energy production profiles
            plt.bar(node.time.I, energy_prod, bottom=[previous_energy_production[t] for t in range(node.time.LEN)],
                    label=flux.parent.name)

            for t in range(node.time.LEN):
                previous_energy_production[t] += energy_prod[t]

        else:
            if isinstance(flux.value, list):
                energy_cons = flux.value
            elif isinstance(flux.value, dict):
                energy_cons = list(flux.value.values())  # Get the energy consumption/storage profiles
            cons.plot(energy_cons, marker='.', label=flux.parent.name)

    for flux in node._imports:
        import_flux = list(flux.value.values())
        plt.bar(node.time.I, import_flux, bottom=[previous_energy_production[t] for t in range(node.time.LEN)],
                label=flux.name)

        for t in range(node.time.LEN):
            previous_energy_production[t] += import_flux[t]

    for flux in node._exports:
        export = list(flux.value.values())
        cons.plot(export, marker='x', label='export')

    plt.title('Power flux for the units connected to the node {0}'.format(node.name))
    if node.time.step == 'hour':
        plt.xlabel('Time (hours)')
        plt.ylabel("Hourly mean power (kW)")
    elif node.time.step == 'day':
        plt.xlabel('Time (days)')
        plt.ylabel("Daily total energy (kWh)")

    plt.legend()
    plt.show()


def plot_energy_mix(node):
    if not isinstance(node, EnergyNode):
        raise TypeError('The element {0} should be an EnergyNode.'.format(node))
    data = []
    legend = []

    fig, ax = plt.subplots()
    plt.axis('equal')  # Should be a circle

    for prod_flux in node._production_flux:
        energy_prod = sum(prod_flux.value.values())
        data.append(energy_prod)
        legend.append(prod_flux.parent.name)

    ax.pie(data, labels=legend, autopct='%1.1f%%')

    plt.title('Energy mix of the node {0}'.format(node.name))
    plt.show()


def plot_operating_unit(node, *units):
    if not isinstance(node, EnergyNode):
        raise TypeError('The element {0} should be an EnergyNode.'.format(node))
    # TODO : See if useful to display without debug tests
    op_fig = plt.figure()

    previous_operation = [0] * node.time.LEN  # Building the base of the bar graph

    for unit in units:
        operating = list(unit.u.value.values())  # Getting the energy production profiles
        plt.bar(node.time.I, operating, bottom=[previous_operation[t] for t in range(node.time.LEN)],
                label=unit.name)

        for t in range(node.time.LEN):
            previous_operation[t] += operating[t]

    plt.title('Operating units'.format(node.name))
    if node.time.step == 'hour':
        plt.xlabel('Time (hours)')
        plt.ylabel("Operation")
    elif node.time.step == 'day':
        plt.xlabel('Time (days)')
        plt.ylabel("Daily total energy (kWh)")

    plt.legend()
    plt.show()