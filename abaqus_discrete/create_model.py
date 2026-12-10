from src.parts.discrete_loaded_parts.revolved_cylinder import (
    RevolvedSymmetryDiscreteLoadedCylinder,
)
from src.models.abaqus_model import AbaqusModel
from src.element_type_creators import S4RCreator


def create_model(
    tank_length,
    tank_radius,
    transverse_extraction_location,
    number_of_load_introduction_points,
    load_introduction_angle,
    total_axial_load,
    pressure,
    plies,
    materials,
    job_name,
):

    # Define plate properties
    part_name = "Tank"

    # Mesh properties
    element_types = S4RCreator().get_element_types()
    small_mesh = 8
    medium_mesh = 4
    large_mesh = 40
    mesh_sizes = [small_mesh, large_mesh]
    mesh_section_length = 72
    mesh_transition_length = 50

    # Convert loading inputs
    load_introduction_angle = tank_radius * load_introduction_angle
    load_per_section = total_axial_load / number_of_load_introduction_points

    """Create Abaqus Model"""

    # Model operation before the part can be created
    model = AbaqusModel()

    # Define materials
    for material in materials:
        model.create_material(material)

    """Part creation"""
    # part_type = RevolvedDiscreteLoadedCylinder
    plate = RevolvedSymmetryDiscreteLoadedCylinder(
        part_name,
        model.model,
        tank_length,
        load_introduction_angle,
        number_of_load_introduction_points,
        mesh_sizes,
        mesh_section_length,
        mesh_transition_length,
        transverse_extraction_location,
        tank_radius,
    )
    plate.create_part()
    plate.create_edge_sets()
    plate.create_surface_sets()
    plate.partition()
    plate.assign_section(plies)
    plate.create_mesh(element_types)
    plate.create_node_sets()

    """Model creation"""
    model.create_step()
    model.create_assembly([plate.name], [plate])
    model.define_outputs()
    boundaries = plate.create_boundary_conditions()
    loads = plate.create_loadings(load_per_section, pressure)
    model.apply_boundary_conditions(boundaries)
    model.apply_loading(loads)
    model.create_job(job_name)
    model.write_input_file()

    return model


# End
