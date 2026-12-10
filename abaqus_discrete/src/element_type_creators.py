"""
Element Type Creators

This module is to be used to cerate element types, to be used in the meshing of
a part. The Module contains different element creators, which are to be used
depending on the type of part, either shell or solid. To actually use the 
creators, it is suggested to used the ElementTypeCreatorFactory, which can be 
used to return the shell types, based on the desired element. type.

Hydrogen Storage in Civil Aviation
Victor Poorte, 2023
"""

from abc import abstractmethod

import mesh  # type: ignore
from mesh import (  # type: ignore
    AVERAGE_STRAIN,
    C3D4,
    C3D6,
    C3D8R,
    DEFAULT,
    OFF,
    S3,
    S4R,
    STANDARD,
)


class ElementTypes:
    """Class to select the desired element type, depending on part model."""

    SHELL = "S4R"
    SOLID = "C3D8R"


class ElementTypeCreator:
    """Base class for element creators, which is to be specified for different
    element types.
    """

    @abstractmethod
    def get_element_types(self):
        # type: () -> tuple
        """Method to get the element types, which are to be inserted into
        element type assignment in the part. The mesh assignment in Abaqus
        requires a tuple of possible element types. The entries of the tuple
        are created by separate methods.
        """
        pass


class S4RCreator(ElementTypeCreator):
    """Class to create the element types for a shell model."""

    def get_element_types(self):
        return self.get_element_type_1(), self.get_element_type_2()

    def get_element_type_1(self):
        return mesh.ElemType(
            elemCode=S4R,
            elemLibrary=STANDARD,
            secondOrderAccuracy=OFF,
            hourglassControl=DEFAULT,
        )

    def get_element_type_2(self):
        return mesh.ElemType(elemCode=S3, elemLibrary=STANDARD)


class C3D8RCreator(ElementTypeCreator):
    """Class to create the element types for a solid model."""

    def get_element_types(self):
        return (
            self.get_element_type_1(),
            self.get_element_type_2(),
            self.get_element_type_3(),
        )

    def get_element_type_1(self):
        return mesh.ElemType(
            elemCode=C3D8R,
            elemLibrary=STANDARD,
            kinematicSplit=AVERAGE_STRAIN,
            secondOrderAccuracy=OFF,
            hourglassControl=DEFAULT,
            distortionControl=DEFAULT,
        )

    def get_element_type_2(self):
        return mesh.ElemType(elemCode=C3D6, elemLibrary=STANDARD)

    def get_element_type_3(self):
        return mesh.ElemType(elemCode=C3D4, elemLibrary=STANDARD)


def main():
    pass


if __name__ == "__main__":
    main()

# End
