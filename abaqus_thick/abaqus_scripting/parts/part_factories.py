"""
Part Factories

Module which is to be used to create parts. This includes pressure vessels, 
which can be shell or (layered) solid.

Hydrogen Storage for Civil Aviation
Victor Poorte, 2023
"""


from imp import reload

import shell_tubes
import solid_tubes

import parts

reload(solid_tubes)
reload(shell_tubes)


class TubeTypes(object):
    """Class which defines the available part types. This is used to define the
    key entries in the factories."""

    SHELL = "shell"
    SOLID = "solid"
    LAYERED_SOLID = "layered_solid"


class TubeFactory(object):
    def get_initializer(self, tube_type):
        # type: (str) -> parts.Part
        """Method to get the part initialiser. Note: This does not return an
        instance of the class part, rather the un-initialised class, which
        is than used to actually initialise the part.

        For now the implemented tubes are the shell tube, solid tube, and the
        layered solid tube.

        Args:
            tube_type (str): String representing the desired type of tube. This
            is to be specified using the TubeTypes class.

        Returns:
            Part: Initialiser for the tubes. Thus the tube is still to be
            initialised.
        """
        tube_types = {
            TubeTypes.SHELL: shell_tubes.ShellTube,
            TubeTypes.SOLID: solid_tubes.SolidTube,
            TubeTypes.LAYERED_SOLID: solid_tubes.ThickLayeredTube,
        }
        return tube_types.get(tube_type)


def main():
    pass


if __name__ == "__main__":
    main()


# End
