from abc import abstractmethod


BOUNDING_BOX_DELTA = 0.1


class Locator(object):

    @property
    @abstractmethod
    def unpack(self):
        pass


class ListOfLocators(Locator):
    def __init__(self, locators):
        # type: (list[Locator]) -> None
        """Define coordinates in Abaqus, used to find items in the model.

        Args:
            locators (list[Locator]): list of locators
        """
        self.locators = locators

    @property
    def unpack(self):
        return [((locator.unpack),) for locator in self.locators]


class Coordinates(Locator):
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
    def unpack(self):
        # type: () -> tuple
        """Return the coordinates in the form of a tuple (x, y, z). This is the
        form often used in Abaqus.

        Returns:
            tuple: Tuple of the coordinates.
        """
        return (self.x, self.y, self.z)


class BoundingBox(Locator):
    def __init__(
        self, x_min, y_min, z_min, x_max, y_max, z_max, delta=BOUNDING_BOX_DELTA
    ):
        # type: (float, float, float, float, float, float, float) -> None
        """Class to define a bounding box. Often used to create a set of nodes.

        Args:
            x_min (float): Minimum coordinate for the x direction
            y_min (float): Minimum coordinate for the y direction
            z_min (float): Minimum coordinate for the z direction
            x_max (float): Maximum coordinate for the x direction
            y_max (float): Maximum coordinate for the y direction
            z_max (float): Maximum coordinate for the z direction
            bounding_box_delta (float): Used to take a small margin to enlarge
            the bounding box, as elements on the edges are not taken.
        """
        self.delta = delta
        self.x_min = x_min - self.delta
        self.y_min = y_min - self.delta
        self.z_min = z_min - self.delta
        self.x_max = x_max + self.delta
        self.y_max = y_max + self.delta
        self.z_max = z_max + self.delta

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
