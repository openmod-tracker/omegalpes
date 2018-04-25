# -*- coding: utf-8 -*-

"""
    Description to fill
"""

from .optim_elements import Quantity, Constraint, Objective


class Unit(object):
    """
    **Description**
        Unit class is used as an "abstract class", i.e. it defines some general
        attributes and methods but doesn't contain variable, constraint nor
        objective. In the ENIGMa package, all the subsystem models are
        represented by a unit. A model is then generated adding Unit to it.
        Variable, objective and constraints declarations are usually done
        using the __init__ method of the Unit class.

    **Attributes**
        - name
        - description

    **Methods**
        - checkPhysics : TODO
        - getName

    .. note::
        The Unit class shouldn't be instantiated in a python script, except if
        you want to create your own model from the beginning. In this case, one
        should consider creating a new class NewModel(Unit).
    """

    def __init__(self, name='U0', description="General unit"):
        self.name = name
        self.description = description
        self.poles = {}
        self._quantitiesList = []
        self._constraintsList = []
        self._objectivesList = []

        self.print_unit_creation(name)

    def getName(self):
        return self.name

    def checkPhysics(self):
        for key in list(self.__dict__.keys()):
            attr = getattr(self, key)
            if isinstance(attr, Objective) or isinstance(attr, Constraint):
                # verifier que c'est uns chaine de caractère..
                if not isinstance(attr.exp, str):
                    print(('Warning : attribute exp should be a string, ' \
                          'but is actually a {0}'.format(str(type(attr.exp)))))

            elif isinstance(attr, Quantity):
                # verifier que la valeur et la taille sont cohérente seulement
                # si c'est une constante
                try:
                    if not attr.opt and getattr(attr, 'vlen') != len(getattr(attr, 'value')):
                        print(('Warning : attribut {2}_vlen should be equal to {0}, but is actually a {1}'.format(
                            str(getattr(attr, 'vlen')), str(len(getattr(attr, 'value'))), getattr(attr, 'name'))))
                except:
                    pass

    def _getConstraintsList(self):
        self._constraintsList = []
        for key in list(self.__dict__.keys()):
            attr = getattr(self, key)
            if isinstance(attr, Constraint):
                self._constraintsList.append(getattr(attr, 'name'))
        return self._constraintsList

    def getConstraintsList(self):
        return self._constraintsList

    def _getQuantitiesList(self):
        self._quantitiesList = []
        for key in list(self.__dict__.keys()):
            attr = getattr(self, key)
            if isinstance(attr, Quantity):
                self._quantitiesList.append(getattr(attr, 'name'))
        return self._quantitiesList

    def getQuantitiesList(self):
        return self._quantitiesList

    def _getObjectivesList(self):
        self._objectivesList = []
        for key in list(self.__dict__.keys()):
            attr = getattr(self, key)
            if isinstance(attr, Objective):
                self._objectivesList.append(getattr(attr, 'name'))
        return self._objectivesList

    def getObjectivesList(self):
        return self._objectivesList

    def parseExp(self, exp):
        """
        Parsing of an expression, recognizing defined variables of the unit and
        adding the correct prefix.
        This function then splits the expression to add it to the unit

        **Example** :
            '>>> u = Unit(name = 'U0', ...
            '>>> u.a1 = Quantity(name = 'a1'...

            >>> exp = '''
            >>> a1[t] = u1*b1[t] + v1*c1[t]
            >>> a2[t] = u2*b2[t] + v2*c2[t] '''
            >>> exp2 = u.parseExp(exp)
            >>> exp2
            '{0}_a1[t] = {0}_u1*{0}_b1[t] + {0}_v1*{0}_c1[t]
             {0}_a2[t] = {0}_u2*{0}_b2[t] + {0}_v2*{0}_c2[t]'

        """
        import re
        lines = exp.split('\n')
        exp2 = ''
        for l in lines:
            l2 = l
            for q in self.getQuantitiesList():
                reg = '(?<![A-Za-z0-9_])' + q + '(?![A-Za-z0-9_])'
                l2 = re.sub(reg, self.name + '_' + q, l2)
            l2 = re.sub('[ ]+', ' ', l2)
            if l2 != '':
                exp2 += l2 + '\n'
        exp2 = exp2[:-1]
        return exp2

    def addListOfConstraints(self, exp, name='c'):
        """
        Automatically adding an expression made with different expression \
        separated with CRLF. argument exp should be of the form :

        >>> exp = ''' ...
        >>> a1[t] = u1*b1[t] + v1*c1[t] ...
        >>> a2[t] = u2*b2[t] + v2*c2[t] '''

        .. note::
            Mind that used variable should be defined before calling \
        this function.
        """
        self._getQuantitiesList()
        exp = self.parseExp(exp)
        exp = exp.split('\n')
        i = 0
        for c in exp:
            if c != '' and c != ' ':
                setattr(self, name + str(i),
                        Constraint(name=name + str(i), exp=c, parent=self))
                i += 1

    def __str__(self):
        import numpy
        var = {}
        cst = {}
        cstr = {}
        obj = {}
        exp = '<ENIGMa.general.units.Unit: \nname: {0} \ndescription: {1}\n'.format(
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
            exp += '[' + str(getattr(self, key).active) + ']' + ' name: ' + getattr(
                self, key).name + ' exp: ' + str(getattr(self, key).exp) + '\n'
        exp += '\nObjective:\n'
        for key in list(obj.keys()):
            exp += '[' + str(getattr(self, key).active) + ']' + 'name: ' + getattr(
                self, key).name + ' exp: ' + str(getattr(self, key).exp) + '\n'
        return exp

    def __repr__(self):
        return "<ENIGMa.general.units.Unit: name:\'{0}\'>".format(self.name)

    def _setattr(self, nomAttr, valAttr):

        object.__setattr__(self, nomAttr, valAttr)

    def __setattr__(self, nomAttr, valAttr):

        object.__setattr__(self, nomAttr, valAttr)

    def addSubUnit(self, subUnit, pre=''):
        """
        Funtion that copies constraints, quantities and objectives from a unit
        to another. One can add a prefix 'pre' if several units of the same
        type are added to one bigger unit. For example see DoublePipe object
        in pipes.
        """
        import re

        if pre is not '':
            pre = pre + '_'
        for s in dir(subUnit):
            q = getattr(subUnit, s)
            if isinstance(q, Quantity):
                oldQ = q
                newQ = q
                newQ.name = pre + q.name
                newQ.parent = self
                setattr(self, newQ.name, newQ)
            elif isinstance(q, Constraint) or isinstance(q, Objective):
                oldQ = q
                newQ = q
                newQ.exp = re.sub(q.parent.name + '_',
                                  self.name + '_' + pre, q.exp)
                newQ.name = pre + q.name
                newQ.parent = self
                setattr(self, newQ.name, newQ)
        NewPoles = {}
        for k in list(subUnit.poles.keys()):
            NewPoles.update({pre + str(k): subUnit.poles[k]})
        self.poles.update(NewPoles)

    def print_unit_creation(self, name):
        print(("Creating the {0}.".format(name)))
