"""
Abaqus Sets

Abaqus set are used to define coordinates and sets, and bounding boxes.

Hydrogen Storage for Civil Aviation
Victor Poorte, 2023
"""

from abc import abstractmethod
from naming_conventions.naming_conventions import NamingConventions
from naming_conventions.part_components import PartComponents


class Locator(object):
    pass


class Set(object):
    def __init__(self, name, locator):
        # type: (str, Locator) -> None
        """Base class to define sets in Abaqus.

        Args:
            name (str): Name of the set to be created.
            locator (Locator): Locator used to locate the set.
        """
        self.name = name
        self.locator = locator

    @property
    @abstractmethod
    def set_name_indicator(self):
        pass

    @property
    @abstractmethod
    def set_name(self):
        return NamingConventions.create_name([self.set_name_indicator, self.name])


class NodeSet(object):
    set_name_indicator = PartComponents.NODES


class SurfaceSet(Set):
    set_name_indicator = PartComponents.SURFACE


class EdgeSet(Set):
    set_name_indicator = PartComponents.EDGE

    def __init__(self, name, locator, seed_size=None, seed_number=None):
        # type: (str, Locator, float, int) -> None
        """Class to define an edge set.

        Args:
            name (str): Name of the edge.
            coordinates (Locator): Locator to locate the set. Used in
            its creation.
            seed_number (int): Seed number to define the number of elements to
            be created on the edge. Edges are often used in the model to seed
            the part.
        """
        self.seed_size = seed_size
        self.seed_number = seed_number
        super(EdgeSet, self).__init__(name, locator)


def main():
    pass


if __name__ == "__main__":
    main()


# End
