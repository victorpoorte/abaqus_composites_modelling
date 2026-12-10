"""
Create Input File

Create Abaqus input files for pressure vessel.

Hydrogen Storage for Civil Aviation
Victor Poorte, 2023
"""

from abc import ABCMeta, abstractmethod
from imp import reload

import models
import parts.part_factories
import parts.solid_tubes
import element_type_creators
from element_type_creators import ELEMENT_TYPE_FACTORY

reload(models)
reload(parts.part_factories)
reload(parts.solid_tubes)
reload(element_type_creators)


class Laminate(ABCMeta):
    @property
    @abstractmethod
    def thickness(self):
        # type: () -> float
        pass


class Material(ABCMeta):
    pass


class Loading(ABCMeta):
    pass


def determine_tube_thickness(laminate):
    # type: (list | Laminate) -> float
    """Quick function to determine the thickness of the tube. This is needed
    when a list of laminates is fed to the function, of which the total
    thickness needs to be computed.

    Args:
        laminate (Laminate | list[Laminate]): Laminate or list of laminates fed to the tube.

    Returns:
        float: Thickness of the tube.
    """
    if not isinstance(laminate, list):
        return laminate.thickness
    return sum(lam.thickness for lam in laminate)


def create_input_file(
    inner_radius,
    length,
    laminate,
    materials,
    loading,
    tube_type,
    length_seed=20,
    circ_seed=20,
):
    # type: (float, float, Laminate, Material, Loading, str, int, int) -> None
    """Function to create the input file for Abaqus.

    Args:
        inner_radius (float): Inner radius of the tube
        length (float): Length of the tube.
        laminate (Laminate): Laminate of the tube. This can be a single
        laminate or needs to be a list of laminates, should the tube be layered.
        materials (Material): Material of the tube. This can be a single
        material or can be a list of materials, should these be needed in the
        laminate(s).
        loading (Loading): Loading of the pressure vessel.
        tube_type (str): Type of model for the tube. (shell, solid, etc..)
        length_seed (int, optional): Seed along the length of the tube.
        Defaults to 10.
        circ_seed (int, optional): Seed along the circumference of the tube.
        Defaults to 20.
    """
    tube_initializer = parts.part_factories.TubeFactory().get_initializer(
        tube_type
    )
    tube_thickness = determine_tube_thickness(laminate)
    tube = tube_initializer(
        inner_radius,
        length,
        tube_thickness,
        circ_seed,
        length_seed,
    )
    tube.create_part()
    tube.create_part_sets()

    # Create model
    my_model = models.TubeModelCylindricalCoordinates(tube)

    # Define lamina and layup
    if not isinstance(materials, list):
        materials = [materials]
    for material in materials:
        my_model.define_lamina(material)
        my_model.add_thermal_expansion_properties(material)

    # Define the laminate(s) of the tube
    tube.create_laminate(laminate)

    # Create mesh and its sets
    element_type = ELEMENT_TYPE_FACTORY.get_element_type_from_tube_type(
        tube_type
    )
    element_types = ELEMENT_TYPE_FACTORY.get_element_types(element_type)
    tube.create_mesh(element_types)
    tube.create_mesh_sets()

    # Finalize the model and create input file
    my_model.create_assembly()
    my_model.define_interactions()
    my_model.define_boundary_conditions()
    my_model.define_loading(loading)
    my_model.define_outputs()
    my_model.create_job()
    my_model.create_input_file()


def main():
    pass


if __name__ == "__main__":
    main()


# End
