OMEGAlpes structure
====================

The models are bases on **general**, **energy** and **actor** classes.
The structure of the library is described on the following class diagram:

.. figure::  images/class_diagram.png
   :align:   center
   :scale:   40%

   *Figure: OMEGAlpes class diagram*


The units inherit from the :class:`~omegalpes.energy.units.energy_units.EnergyUnit` object which
itself inherit from the :class:`~omegalpes.general.optimisation.units.Unit` object.

.. toctree::
   :maxdepth: 2

   api/energy

The **actor classes** enable to build the energy model considering pre-defined
stakeholders' constraints and objectives

.. toctree::
   :maxdepth: 2

   api/actor

The **general classes** helps to build the units, the model and to plot the results

.. toctree::
   :maxdepth: 2

   api/general

