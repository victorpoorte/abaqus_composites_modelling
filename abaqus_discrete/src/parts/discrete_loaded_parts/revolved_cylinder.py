import math

from src.abaqus_sets import EdgeSet
from src.naming_conventions.extraction_sets import ExtractionSets
from src.naming_conventions.part_components import PartComponents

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
    set_composite_reference_orientation,
)
from src.boundary_conditions import DisplacementBC
from src.loading import ConcentratedLoad

from src.locators import BoundingBox, Coordinates, ListOfLocators

from src.naming_conventions.naming_conventions import (
    ModelComponents,
    NamingConventions,
)
from src.parts.discrete_loaded_parts.discrete_loaded_plate import (
    DiscreteLoadedPlateBase,
    DiscreteLoadedPlateComponents,
    DiscreteLoadedPlateSets,
)


class RevolvedDiscreteLoadedCylinder(DiscreteLoadedPlateBase):

    def __init__(
        self,
        part_name,
        model,
        length,
        load_introduction_width,
        number_of_load_introduction_points,
        mesh_sizes,
        mesh_section_length,
        mesh_transition_length,
        traverse_load_extraction_location,
        radius,
    ):
        width = math.pi * radius
        super(RevolvedDiscreteLoadedCylinder, self).__init__(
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
        self.number_of_load_introduction_points = number_of_load_introduction_points
        self.radius = radius

    @property
    def node_sets(self):
        sets = [edge.set_name for edge in self.edges]
        sets.append(DiscreteLoadedPlateSets.LOAD_INTRODUCTION)
        sets.append(self.longitudinal_extraction_set_name)

        return sets

    @property
    def edges(self):
        return [self.loading_edge, self.boundary_edge, self.rotation_edge]

    @property
    def rotation_edge(self):
        return EdgeSet(
            DiscreteLoadedPlateComponents.ROTATION_LINE,
            self.lower_coordinates,
        )

    @property
    def longitudinal_extraction_set_names(self):
        return [
            NamingConventions.create_name(
                [
                    ExtractionSets.EXTRACTION,
                    DiscreteLoadedPlateSets.LONGITUDINAL,
                    str(i + 1),
                ]
            )
            for i in range(self.number_of_load_introduction_points)
        ]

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
            360,
            self.model,
        )
        create_cylindrical_coordinate_system(self.part, "Cylindrical-Coordinates")
        create_face_surface_set(self.part, "Surface", self.part.faces)

    @property
    def upper_coordinates(self):
        return Coordinates(
            self.radius * math.cos(self.rotation_angle),
            0,
            self.radius * math.sin(self.rotation_angle),
        )

    @property
    def lower_coordinates(self):
        return Coordinates(self.radius, 0, 0)

    @property
    def boundary_coordinates(self):
        return Coordinates(self.radius, self.length / 2, 0)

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
            # self.create_longitudinal_symmetry_partition,
            self.create_load_introduction_partition,
            # self.create_horizontal_line_sets,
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

    def create_longitudinal_line_sets(self):
        for i, longitudinal_coordinate in enumerate(
            self.longitudinal_coordinates[:-1], 1
        ):
            y = (longitudinal_coordinate + self.longitudinal_coordinates[i]) / 2
            coordinates = tuple(
                (
                    (
                        self.radius
                        * math.cos(angle + sign * self.load_introduction_angle / 2),
                        y,
                        self.radius
                        * math.sin(angle + sign * self.load_introduction_angle / 2),
                    ),
                )
                for angle in self.load_introduction_angles
                for sign in [-1, 0, 1]
            )
            name = DiscreteLoadedPlateSets.longitudinal_mesh_transition_line_name(i)
            create_edge_set_by_coordinates(self.part, name, coordinates)

    def create_xy_reference_plane(self):
        ref_plane_name = "Reference-Plane-XY"
        self.xy_ref_plane = create_plane_by_offset(self.part, ref_plane_name, 0, "xy")

        return self.xy_ref_plane

    def create_xy_partition(self):
        partition_face_by_plane(
            self.part, self.part.faces, self.part.datums[self.xy_ref_plane.id]
        )

    @property
    def angle_between_loading_points(self):
        return 2 * math.pi / self.number_of_load_introduction_points

    @property
    def load_introduction_angles(self):
        return [
            self.angle_between_loading_points * i
            for i in range(self.number_of_load_introduction_points)
        ]

    def create_load_introduction_planes(self):
        self.load_introduction_planes = [
            create_plane_by_rotation(
                self.part,
                DiscreteLoadedPlateSets.mid_load_introduction_plane_name(i),
                angle,
                self.part.datums[self.xy_ref_plane.id],
                self.rotation_axis,
            )
            for i, angle in enumerate(self.load_introduction_angles, 1)
        ]

        return self.load_introduction_planes

    def create_load_introduction_mid_partition(self):
        for angle, plane in zip(
            self.load_introduction_angles, self.load_introduction_planes
        ):
            if angle != 0 and angle != math.pi:
                x = self.radius * math.cos(angle)
                z = self.radius * math.sin(angle)
                coordinates = tuple(
                    ((x, (y_cord + self.longitudinal_coordinates[i]) / 2, z),)
                    for i, y_cord in enumerate(self.longitudinal_coordinates[:-1], 1)
                )
                faces = self.part.faces.findAt(*coordinates)
                partition_face_by_plane(self.part, faces, self.part.datums[plane.id])

        return None

    @property
    def load_introduction_width_signs(self):
        return [-1, 1]

    def create_load_introduction_width_planes(self):

        self.load_introduction_width_planes = [
            create_plane_by_rotation(
                self.part,
                "Load-Introduction-Plane-{num}-{sign}".format(
                    num=str(i), sign=("p" if sign == 1 else "n")
                ),
                sign * self.load_introduction_angle / 2.0,
                self.part.datums[plane.id],
                self.rotation_axis,
            )
            for i, plane in enumerate(self.load_introduction_planes)
            for sign in self.load_introduction_width_signs
        ]

        return self.load_introduction_width_planes

    def create_load_introduction_edge_set(self):
        coordinates = tuple(
            (
                (
                    self.radius
                    * math.cos(angle + sign * self.load_introduction_angle / 4.0),
                    self.left_coordinate,
                    self.radius
                    * math.sin(angle + sign * self.load_introduction_angle / 4.0),
                ),
            )
            for angle in self.load_introduction_angles
            for sign in [1, -1]
        )
        create_edge_set_by_coordinates(
            self.part, DiscreteLoadedPlateSets.LOAD_INTRODUCTION, coordinates
        )

        return None

    def create_load_introduction_width_partitions(self):
        j = 0
        for angle in self.load_introduction_angles:
            for sign in self.load_introduction_width_signs:
                loc_angle = angle + sign * self.load_introduction_angle / 2.0
                x = self.radius * math.cos(loc_angle)
                z = self.radius * math.sin(loc_angle)
                coordinates = tuple(
                    ((x, (long_coord + self.longitudinal_coordinates[i]) / 2.0, z),)
                    for i, long_coord in enumerate(
                        self.longitudinal_coordinates[:-1], 1
                    )
                )

                partition_face_by_plane(
                    self.part,
                    self.part.faces.findAt(*coordinates),
                    self.part.datums[self.load_introduction_width_planes[j].id],
                )
                j += 1

        return None

    def create_load_introduction_longitudinal_extraction_sets(self):
        for angle, name in zip(
            self.load_introduction_angles, self.longitudinal_extraction_set_names
        ):
            coordinates = tuple(
                (
                    (
                        self.radius * math.cos(angle),
                        (long_coord + self.longitudinal_coordinates[i]) / 2.0,
                        self.radius * math.sin(angle),
                    ),
                )
                for i, long_coord in enumerate(self.longitudinal_coordinates[:-1], 1)
            )
            create_edge_set_by_coordinates(self.part, name, coordinates)

        return None

    def create_load_introduction_partition(self):
        self.create_xy_reference_plane()
        self.create_xy_partition()
        self.create_load_introduction_planes()
        self.create_load_introduction_mid_partition()
        self.create_load_introduction_width_planes()
        self.create_load_introduction_width_partitions()
        self.create_load_introduction_edge_set()
        self.create_load_introduction_longitudinal_extraction_sets()
        self.create_longitudinal_line_sets()

    @property
    def traverse_extraction_node_set_box(self):
        node_locations = [
            i * self.mesh_sizes[0]
            for i in range(1, int(self.mesh_section_length // self.mesh_sizes[0]))
        ]
        if len(node_locations) == 0:
            node_location = self.mesh_sizes[0]
        else:
            node_location = min(
                node_locations,
                key=lambda x: abs(x - self.traverse_load_extraction_location),
            )
        bounding_box = BoundingBox(
            -self.radius,
            self.left_coordinate + node_location,
            0,
            self.radius,
            self.left_coordinate + node_location,
            self.radius,
        )
        return bounding_box

    @property
    def boundary_conditions_datum(self):
        return get_coordinate_system(
            self.model.rootAssembly.instances[self.name].datums
        )

    def create_loadings(self, concentrated_load, pressure, step_name="Loading"):
        return [
            ConcentratedLoad(
                NamingConventions.create_name(
                    [ModelComponents.CONCENTRATED, ModelComponents.LOAD]
                ),
                self.name,
                step_name,
                self.discrete_load_introduction_node_set_name,
                concentrated_load,
                "z",
                datum=self.boundary_conditions_datum,
            ),
        ]

    def create_boundary_conditions(self):
        return [self.sym_y_boundary, self.pin_node_boundary]

    @property
    def right_edge_boundary_conditions(self):
        return ["u3", "ur1", "ur2"]

    @property
    def symmetry_boundary_name(self):
        return "Symmetry-Y"

    @property
    def sym_y_boundary(self):
        return DisplacementBC(
            self.symmetry_boundary_name,
            self.name,
            self.right_boundary_edge_name,
            self.right_edge_boundary_conditions,
            datum=self.boundary_conditions_datum,
        )

    @property
    def pint_boundary_name(self):
        return "Pin"

    @property
    def pin_node_set_boundary_conditions(self):
        return ["u2", "u1"]

    @property
    def pin_node_boundary(self):
        return DisplacementBC(
            self.pint_boundary_name,
            self.name,
            self.pin_node_set_name,
            self.pin_node_set_boundary_conditions,
            datum=self.boundary_conditions_datum,
        )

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

    def assign_section(self, plies, laminate_name="Laminate"):
        composite = super(RevolvedDiscreteLoadedCylinder, self).assign_section(
            plies, laminate_name=laminate_name
        )

        set_composite_reference_orientation(
            composite, self.part.surfaces["Surface"], self.part.sets["Edge-Rotation"]
        )


class RevolvedSymmetryDiscreteLoadedCylinder(RevolvedDiscreteLoadedCylinder):

    @property
    def edges(self):
        return [
            self.loading_edge,
            self.boundary_edge,
            self.rotation_edge,
            self.rotation_symmetry_edges,
        ]

    @property
    def rotation_symmetry_edges(self):
        return EdgeSet(
            "Rotation-Lines",
            ListOfLocators([self.lower_coordinates, self.upper_coordinates]),
        )

    @property
    def rotation_angle(self):
        return math.pi * 2 / self.number_of_load_introduction_points

    @property
    def traverse_extraction_node_set_box(self):
        node_locations = [
            i * self.mesh_sizes[0]
            for i in range(1, int(self.mesh_section_length // self.mesh_sizes[0]))
        ]
        if len(node_locations) == 0:
            node_location = self.mesh_sizes[0]
        else:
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
    def boundary_coordinates(self):
        return Coordinates(
            self.radius * math.cos(self.rotation_angle / 2),
            self.length / 2,
            self.radius * math.sin(self.rotation_angle / 2),
        )

    def create_xy_partition(self):
        pass

    @property
    def load_introduction_angles(self):
        return [self.rotation_angle / 2]

    def create_boundary_conditions(self):
        return [
            self.sym_y_boundary,
            # self.pin_node_boundary,
            self.rotation_symmetry_boundary,
            # self.rotation_loading_edge,
        ]

    @property
    def rotation_boundary_conditions(self):
        return ["u2", "ur1", "ur3"]

    @property
    def rotation_symmetry_boundary_1_name(self):
        return NamingConventions.create_name(
            [
                PartComponents.NODES,
                PartComponents.EDGE,
                "Rotation-Lines",
            ]
        )

    @property
    def rotation_symmetry_boundary(self):
        return DisplacementBC(
            "Symmetry-Rotation",
            self.name,
            self.rotation_symmetry_boundary_1_name,
            self.rotation_boundary_conditions,
            datum=self.boundary_conditions_datum,
        )

    @property
    def rotation_loading_edge_boundary_name(self):
        return NamingConventions.create_name(
            [PartComponents.NODES, self.loading_edge.set_name]
        )

    @property
    def rotation_loading_edge(self):
        return DisplacementBC(
            "Loading-Edge-Rotation",
            self.name,
            self.rotation_loading_edge_boundary_name,
            ["ur2"],
            datum=self.boundary_conditions_datum,
        )


class RevolvedSuperSymmetryDiscreteLoadedCylinder(
    RevolvedSymmetryDiscreteLoadedCylinder
):

    @property
    def rotation_angle(self):
        return math.pi * 2 / self.number_of_load_introduction_points / 2

    @property
    def load_introduction_angles(self):
        return [0]

    @property
    def load_introduction_width_signs(self):
        return [1]

    def create_longitudinal_line_sets(self):
        for i, longitudinal_coordinate in enumerate(
            self.longitudinal_coordinates[:-1], 1
        ):
            y = (longitudinal_coordinate + self.longitudinal_coordinates[i]) / 2
            coordinates = tuple(
                (
                    (
                        self.radius * math.cos(angle),
                        y,
                        self.radius * math.sin(angle),
                    ),
                )
                for angle in [0, self.load_introduction_angle / 2, self.rotation_angle]
            )
            name = DiscreteLoadedPlateSets.longitudinal_mesh_transition_line_name(i)
            create_edge_set_by_coordinates(self.part, name, coordinates)

    def create_loadings(self, concentrated_load, pressure, step_name="Loading"):
        return [
            ConcentratedLoad(
                NamingConventions.create_name(
                    [ModelComponents.CONCENTRATED, ModelComponents.LOAD]
                ),
                self.name,
                step_name,
                self.discrete_load_introduction_node_set_name,
                concentrated_load / 2,  # Load is halved to respect symmetry
                "z",
                datum=self.boundary_conditions_datum,
            ),
        ]

    def create_boundary_conditions(self):
        return [
            self.sym_y_boundary,
            # self.pin_node_boundary,
            self.rotation_symmetry_boundary,
            # self.rotation_loading_edge,
        ]


def main():
    pass


if __name__ == "__main__":
    main()


# End
