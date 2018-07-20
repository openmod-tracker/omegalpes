#! usr/bin/env python3
#  -*- coding: utf-8 -*-

from .elements import Quantity, Constraint, Objective


class Unit(object):
    """
    **Description**
            Unit class is used as an "abstract class", i.e. it defines some
            general attributes and methods but doesn't contain variable,
            constraint nor objective. In the OMEGALPES package, all the
            subsystem models are represented by a unit. A model is then
            generated adding Unit to it.
            Variable, objective and constraints declarations are usually done
            using the __init__ method of the Unit class.

        **Attributes**
            - name
            - description

        **Methods**
            - get_name

        .. note::
            The Unit class shouldn't be instantiated in a python script,
            except if
            you want to create your own model from the beginning. In this
            case, one
            should consider creating a new class NewModel(Unit).
    """

    def __init__(self, name='U0', description="General unit"):
        self.name = name
        self.description = description
        self._quantitiesList = []
        self._constraintsList = []
        self._objectivesList = []

        print(("Creating the {0}.".format(name)))

    def __str__(self):
        import numpy
        var = {}
        cst = {}
        cstr = {}
        obj = {}
        exp = '<OMEGALPES.general.units.Unit: \nname: {0} \ndescription: {' \
              '1}\n'.format(
            self.name, self.description)
        for key in list(self.__dict__.keys()):
            kk = getattr(self, key)
            if isinstance(kk, Quantity):
                if isinstance(kk.opt, bool):
                    if kk.opt:
                        var[key] = kk
                    else:
                        cst[key] = kk
                elif isinstance(kk.opt, dict):
                    if numpy.array(list(kk.opt.values())).all():
                        var[key] = kk
                    else:
                        cst[key] = kk
                elif isinstance(kk.opt, numpy.ndarray):
                    if kk.opt.all():
                        var[key] = kk
                    else:
                        cst[key] = kk
            elif isinstance(kk, Constraint):
                cstr[key] = kk
            elif isinstance(kk, Objective):
                obj[key] = kk
        exp += '\nOptimization variables:\n'
        for key in list(var.keys()):
            exp += 'name: ' + getattr(self, key).name + '\n'
        exp += '\nConstants:\n'
        for key in list(cst.keys()):
            exp += 'name: ' + \
                   getattr(self, key).name + ',  value: ' + \
                   str(getattr(self, key).value) + '\n'
        exp += '\nConstraints:\n'
        for key in list(cstr.keys()):
            exp += '[' + str(
                getattr(self, key).active) + ']' + ' name: ' + getattr(
                self, key).name + ' exp: ' + str(getattr(self, key).exp) + '\n'
        exp += '\nObjective:\n'
        for key in list(obj.keys()):
            exp += '[' + str(
                getattr(self, key).active) + ']' + 'name: ' + getattr(
                self, key).name + ' exp: ' + str(getattr(self, key).exp) + '\n'
        return exp

    def __repr__(self):
        return "<OMEGALPES.general.optimisation.units.Unit: name:\'{" \
               "0}\'>".format(
            self.name)

    def _setattr(self, nomAttr, valAttr):

        object.__setattr__(self, nomAttr, valAttr)

    def __setattr__(self, nomAttr, valAttr):

        object.__setattr__(self, nomAttr, valAttr)

    def get_name(self):
        return self.name
