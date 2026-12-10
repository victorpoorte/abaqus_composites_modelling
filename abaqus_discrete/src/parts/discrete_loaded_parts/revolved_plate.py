import math
from src.abaqus_support_functions import (
    create_cylindrical_coordinate_system,
    create_edge_set_by_coordinates,
    create_face_surface_set,
    create_plane_by_offset,
    create_plane_by_rotation,
    create_revolved_plate,
    get_coordinate_system,
    get_rotation_axis,
    partition_face_by_plane,
)

from src.boundary_conditions import DisplacementBC
from src.loading import ConcentratedLoad, LineLoad, Pressure
from src.locators import BoundingBox, Coordinates
from src.naming_conventions.naming_conventions import (
    ModelComponents,
    NamingConventions,
)
from src.parts.discrete_loaded_parts.discrete_loaded_plate import (
    DiscreteLoadedPlateBase,
    DiscreteLoadedPlateComponents,
    DiscreteLoadedPlateSets,
)


class RevolvedDiscreteLoadedPlate(DiscreteLoadedPlateBase):

    def __init__(
        self,
        part_name,
        model,
        width,
        length,
        load_introduction_width,
        mesh_sizes,
        mesh_section_length,
        mesh_transition_length,
        traverse_load_extraction_location,
        radius,
    ):
        super(RevolvedDiscreteLoadedPlate, self).__init__(
            part_name,
            model,
            width,
            length,
            load_introduction_width,
            mesh_sizes,
            mesh_section_length,
            mesh_transition_length,
            traverse_load_extraction_location,
        )
        self.radius = radius

    @property
    def rotation_angle(self):
        return self.compute_rotation_angle(self.width, self.radius)

    @property
    def load_introduction_angle(self):
        return self.compute_rotation_angle(self.load_introduction_width, self.radius)

    @staticmethod
    def compute_rotation_angle(width, radius):
        # 2pi : 2pir = alpha : width
        return width * math.pi * 2 / (2 * math.pi * radius)

    def create_part(self):
        create_revolved_plate(
            self.name,
            self.length,
            self.radius,
            math.degrees(self.rotation_angle),
            self.model,
        )
        create_cylindrical_coordinate_system(self.part, "Cylindrical-Coordinates")
        create_face_surface_set(self.part, "Surface", self.part.faces)

    @property
    def upper_coordinates(self):
        return Coordinates(
            math.cos(self.rotation_angle) * self.radius,
            0,
            self.radius * math.sin(self.rotation_angle),
        )

    @property
    def lower_coordinates(self):
        return Coordinates(self.radius, 0, 0)

    @property
    def boundary_coordinates(self):
        return Coordinates(
            self.radius * math.cos(self.rotation_angle / 2),
            self.length / 2,
            self.radius * math.sin(self.rotation_angle / 2),
        )

    @property
    def load_introduction_coordinates(self):
        return Coordinates(
            self.radius * math.cos(self.rotation_angle / 2),
            -self.length / 2,
            self.radius * math.sin(self.rotation_angle / 2),
        )

    @property
    def longitudinal_coordinates(self):
        lines = [self.left_coordinate]
        for _ in range(self.mesh_transitions):
            lines += [
                lines[-1] + self.mesh_section_length,
                lines[-1] + self.mesh_section_length + self.mesh_transition_length,
            ]
        lines.append(self.right_coordinate)
        return lines

    @property
    def rotation_axis(self):
        return get_rotation_axis(self.part)

    @property
    def partitions(self):
        return [
            self.create_mesh_transition_partitions,
            self.create_longitudinal_symmetry_partition,
            self.create_load_introduction_partition,
            self.create_horizontal_line_sets,
        ]

    @property
    def longitudinal_sections_reference_plane(self):
        return "xz"

    def create_longitudinal_coordinates(self, lengthwise_coordinate):
        return (
            self.radius * math.cos(self.rotation_angle / 2),
            lengthwise_coordinate,
            self.radius * math.sin(self.rotation_angle / 2),
        )

    def create_longitudinal_symmetry_plane(self):
        ref_plane = "xy-ref-plane"
        ref_plane = create_plane_by_offset(self.part, ref_plane, 0, "xy")
        name = "Symmetry-Plane"
        rotated_plane = create_plane_by_rotation(
            self.part,
            name,
            self.rotation_angle / 2,
            self.part.datums[ref_plane.id],
            self.rotation_axis,
        )

        return rotated_plane

    def create_horizontal_line_sets(self):
        for i, longitudinal_coordinate in enumerate(
            self.longitudinal_coordinates[:-1], 1
        ):
            y = (longitudinal_coordinate + self.longitudinal_coordinates[i]) / 2
            introduction_angle = self.compute_rotation_angle(
                self.load_introduction_width / 2, self.radius
            )
            angles = [
                0,
                self.rotation_angle / 2 - introduction_angle,
                self.rotation_angle / 2,
                self.rotation_angle / 2 + introduction_angle,
                self.rotation_angle,
            ]
            coordinates = tuple(
                ((self.radius * math.cos(angle), y, self.radius * math.sin(angle)),)
                for angle in angles
            )
            name = "Mesh-Line-Horizontal-{num}".format(num=str(i))
            create_edge_set_by_coordinates(self.part, name, coordinates)

    def create_load_introduction_partition(self):
        load_introduction_angle = self.compute_rotation_angle(
            self.load_introduction_width / 2, self.radius
        )

        ref_plane = self.part.features["Symmetry-Plane"]
        for i, sign in enumerate([1, -1], 1):
            plane = create_plane_by_rotation(
                self.part,
                "Load-Introduction-Plane-{num}".format(num=str(i)),
                sign * load_introduction_angle,
                self.part.datums[ref_plane.id],
                self.rotation_axis,
            )

            loc_angle = self.rotation_angle * (1.0 / 2.0 + sign / 4.0)
            x = self.radius * math.cos(loc_angle)
            y = sum(self.longitudinal_coordinates[:2]) / 2
            z = self.radius * math.sin(loc_angle)
            faces = self.part.faces.findAt(((x, y, z),))
            partition_face_by_plane(self.part, faces, self.part.datums[plane.id])

        coordinates = tuple(
            (
                (
                    self.radius
                    * math.cos(
                        self.rotation_angle / 2
                        + sign * self.load_introduction_angle / 4
                    ),
                    self.left_coordinate,
                    self.radius
                    * math.sin(
                        self.rotation_angle / 2
                        + sign * self.load_introduction_angle / 4
                    ),
                ),
            )
            for sign in [1, -1]
        )
        create_edge_set_by_coordinates(
            self.part, DiscreteLoadedPlateSets.LOAD_INTRODUCTION, coordinates
        )

    @property
    def traverse_extraction_node_set_box(self):
        node_locations = [
            i * self.mesh_sizes[0]
            for i in range(1, self.mesh_section_length // self.mesh_sizes[0])
        ]
        node_location = min(
            node_locations,
            key=lambda x: abs(x - self.traverse_load_extraction_location),
        )
        bounding_box = BoundingBox(
            self.radius * math.cos(self.rotation_angle),
            self.left_coordinate + node_location,
            0,
            self.radius,
            self.left_coordinate + node_location,
            self.radius * math.sin(self.rotation_angle),
        )

        return bounding_box

    @property
    def right_edge_boundary_conditions(self):
        return ["u3"]

    @property
    def pin_node_set_boundary_conditions(self):
        return ["u2"]

    @property
    def boundary_conditions_datum(self):
        return get_coordinate_system(
            self.model.rootAssembly.instances[self.name].datums
        )

    def create_loadings(self, concentrated_load, pressure, step_name="Loading"):
        print("Check the line load of the pressure")
        longitudinal_load = -pressure / (2 * self.radius)
        return [
            ConcentratedLoad(
                NamingConventions.create_name(
                    [ModelComponents.CONCENTRATED, ModelComponents.LOAD]
                ),
                self.name,
                step_name,
                self.discrete_load_introduction_node_set_name,
                -concentrated_load,
                "z",
                datum=self.boundary_conditions_datum,
            ),
            Pressure(
                ModelComponents.PRESSURE, self.name, step_name, "Surface", pressure
            ),
            LineLoad(
                NamingConventions.create_name(
                    [ModelComponents.LOAD, DiscreteLoadedPlateComponents.LOADING]
                ),
                self.name,
                step_name,
                self.left_surface.set_name,
                longitudinal_load,
            ),
        ]

    def create_boundary_conditions(self):
        bcs = super(RevolvedDiscreteLoadedPlate, self).create_boundary_conditions()
        bcs += [
            DisplacementBC(
                NamingConventions.create_name(
                    [
                        ModelComponents.SYMMETRY,
                        DiscreteLoadedPlateComponents.UPPER,
                    ]
                ),
                self.name,
                self.upper_edge.set_name,
                ["ur3"],
                datum=self.boundary_conditions_datum,
            ),
            DisplacementBC(
                NamingConventions.create_name(
                    [
                        ModelComponents.SYMMETRY,
                        DiscreteLoadedPlateComponents.LOWER,
                    ]
                ),
                self.name,
                self.lower_edge.set_name,
                ["ur3"],
                datum=self.boundary_conditions_datum,
            ),
        ]
        return bcs

    @property
    def pin_node_set_box(self):
        return BoundingBox(
            self.radius * math.cos(self.rotation_angle / 2),
            self.right_coordinate,
            self.radius * math.sin(self.rotation_angle / 2),
            self.radius * math.cos(self.rotation_angle / 2),
            self.right_coordinate,
            self.radius * math.sin(self.rotation_angle / 2),
        )


def main():
    pass


if __name__ == "__main__":
    main()


# End
