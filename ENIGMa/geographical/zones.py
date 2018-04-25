# -*- coding: utf-8 -*-

"""
    This class has to be created
        - Only the French public holidays' names are used for now
"""

class GeographicalZone:
    """ This class represents a geographical area"""

    def __init__(self, name):
        self.name = name  # TODO : name should be a str


class Country(GeographicalZone):
    """ This class represents a country """

    def __init__(self, name):
        GeographicalZone.__init__(self, name)

        self.norms = []
        self.regulations = []
        self.databases = []
        self.public_holidays = []
        self.cities = []

    def add_norm(self, norm):
        """Adding a norm"""
        if isinstance(norm, Norm):
            self.norms.append(norm)

    def add_regulation(self, regulation):
        """Adding a regulation"""
        if isinstance(regulation, Regulation):
            self.regulations.append(regulation)

    def add_database(self, database):
        """Adding a database"""
        if isinstance(database, Database):
            self.databases.append(database)

    def add_city(self, city):
        """Adding a city"""
        if isinstance(city, City):
            self.cities.append(city)

    def remove_norm(self, norm):
        """Removing a norm"""
        if isinstance(norm, Norm):
            for elem in self.norms:
                try:
                    self.norms.remove(elem)
                    print(("The norm {0} has been removed from the country {1}.".format(norm.name, self.name)))
                except:
                    print(("The norm {0} wasn't found into the norm list of the country {1}.".format(norm.name,
                                                                                                    self.name)))

    def remove_regulation(self, regulation):
        """Removing a regulation"""
        if isinstance(regulation, Regulation):
            try:
                self.regulations.remove(regulation)
                print(("The regulation {0} has been removed from the country {1}.".format(regulation.name, self.name)))
            except:
                print(("The regulation {0} wasn't found into the regulation list of the country {1}." \
                    .format(regulation.name, self.name)))

    def remove_database(self, database):
        """"Removing a database"""
        if isinstance(database, Database):
            try:
                self.databases.remove(database)
                print(("The database {0} has been removed from the country {1}.".format(database.name, self.name)))
            except:
                print(("The database {0} wasn't found into the database list of the country {1}." \
                    .format(database.name, self.name)))

    def remove_city(self, city):
        """Removing a city"""
        if isinstance(city, City):
            try:
                self.cities.remove(city)
                print(("The city of {0} has been removed from the country {1}.".format(city.name, self.name)))
            except:
                print(("The city of {0} wasn't found into the city list of the country {1}.".format(city.name, self.name)))


class France(Country):
    def __init__(self):
        Country.__init__(self, 'France')

    public_holidays = ["New year", "Easter monday", "French working holiday", "1945 Allied victory", "Ascension day",
                       "Pentecost", "French national day", "Assumption", "All saints day", "1918 Armistice",
                       "Christmas"]