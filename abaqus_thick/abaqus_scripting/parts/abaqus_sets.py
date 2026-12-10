"""
Abaqus Sets

Abaqus set are used to define coordinates and sets, and bounding boxes.

Hydrogen Storage for Civil Aviation
Victor Poorte, 2023
"""

NAMING_CONVENTION_CONNECTOR = "-"


class PartComponents:
    CONNECTOR = NAMING_CONVENTION_CONNECTOR
    SURFACE = "Surf"
    EDGE = "Edge"
    CELL = "Cell"
    NODES = "Nodes"


class Coordinates:
    def __init__(self, x, y, z):
        # type: (float, float, float) -> None
        """Define coordinates in Abaqus, used to find items in the model.

        Args:
            x (float): X coordinate.
            y (float): Y coordinate.
            z (float): Z coordinate.
        """
        self.x = x
        self.y = y
        self.z = z

    @property
    def tuple(self):
        # type: () -> tuple
        """Return the coordinates in the form of a tuple (x, y, z). This is the
        form often used in Abaqus.

        Returns:
            tuple: Tuple of the coordinates.
        """
        return (self.x, self.y, self.z)


class Set(object):
    def __init__(self, name, coordinates):
        # type: (str, Coordinates) -> None
        """Base class to define sets in Abaqus.

        Args:
            name (str): Name of the set to be created.
            coordinates (Coordinates): Coordinates used to locate the set.
        """
        self.name = name
        self.coordinates = coordinates

    @property
    def node_set_name(self):
        # type: () -> str
        """Nodes are attributed to a set. This method can be used to create or
        access the node set associated to the set.

        Returns:
            (str): Name of the node set associated to the set.
        """
        return PartComponents.CONNECTOR.join([PartComponents.NODES, self.name])


class EdgeSet(Set):
    def __init__(self, name, coordinates, seed_number):
        # type: (str, Coordinates, int) -> None
        """Class to define an edge set.

        Args:
            name (str): Name of the edge.
            coordinates (Coordinates): Coordinates to locate the set. Used in
            its creation.
            seed_number (int): Seed number to define the number of elements to
            be created on the edge. Edges are often used in the model to seed
            the part.
        """
        self.seed_number = seed_number
        super(EdgeSet, self).__init__(name, coordinates)

    @property
    def edge_set_name(self):
        # type: () -> str
        """Name of the set, under the form of the edge.

        Returns:
            (str): Name of the edge set.
        """
        return PartComponents.CONNECTOR.join([PartComponents.EDGE, self.name])


class SurfaceSet(Set):
    """Class to define the surface set.

    Args:
        name (str): Name of the set to be created.
        coordinates (Coordinates): Coordinates used to locate the set.
    """

    @property
    def surf_set_name(self):
        # type: () -> str
        """Name of the set, under the form of the surface.

        Returns:
            (str): Name of the surface set.
        """
        return PartComponents.CONNECTOR.join(
            [PartComponents.SURFACE, self.name]
        )


class BoundingBox:
    def __init__(self, x_min, y_min, z_min, x_max, y_max, z_max):
        # type: (float, float, float, float, float, float) -> None
        """Class to define a bounding box. Often used to create a set of nodes.

        Args:
            x_min (float): Minimum coordinate for the x direction
            y_min (float): Minimum coordinate for the y direction
            z_min (float): Minimum coordinate for the z direction
            x_max (float): Maximum coordinate for the x direction
            y_max (float): Maximum coordinate for the y direction
            z_max (float): Maximum coordinate for the z direction
        """
        self.x_min = x_min
        self.y_min = y_min
        self.z_min = z_min
        self.x_max = x_max
        self.y_max = y_max
        self.z_max = z_max

    @property
    def unpack(self):
        return [
            self.x_min,
            self.y_min,
            self.z_min,
            self.x_max,
            self.y_max,
            self.z_max,
        ]


def main():
    pass


if __name__ == "__main__":
    main()


# End
