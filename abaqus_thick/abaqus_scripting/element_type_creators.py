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

import parts.part_factories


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


class ElementTypeCreatorFactory:
    """
    Factory to get the desired element type creators, or simply directly
    the element types.
    """

    def get_element_types(self, element_type):
        # type: (str) -> tuple
        """Method to get the element types, to be used in the element assignment
        in an Abaqus model.

        Args:
            element_type (str): Desired element type.

        Returns:
            tuple: Tuple with possible element types in the Abaqus model.
        """
        element_type_creators = {
            ElementTypes.SHELL: S4RCreator(),
            ElementTypes.SOLID: C3D8RCreator(),
        }

        return element_type_creators.get(
            element_type, ValueError("Invalid element type..")
        ).get_element_types()

    def get_element_type_from_tube_type(self, tube_type):
        # type: (str) -> str
        """Method to get the viable element type for the provided tube type.

        Note: This is not the element type to be used in the element assignment
        if the part. This method return the string of the element type.
        To actually get the tuple with element types, use the method
        'get_element_types'.

        Args:
            tube_type (str): Type of tube (shell, solid, etc...)

        Returns:
            (str): type of element associated with the tube type.
        """
        if (
            tube_type == parts.part_factories.TubeTypes.SOLID
            or tube_type == parts.part_factories.TubeTypes.LAYERED_SOLID
        ):
            return ElementTypes.SOLID
        if tube_type == parts.part_factories.TubeTypes.SHELL:
            return ElementTypes.SHELL
        raise ValueError("Invalid tube type...")


ELEMENT_TYPE_FACTORY = ElementTypeCreatorFactory()


def main():
    pass


if __name__ == "__main__":
    main()

# End
