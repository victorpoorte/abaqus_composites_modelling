from abc import abstractmethod

from src.abaqus_support_functions import (
    create_edge_set_by_coordinates,
    partition_face_by_plane,
    create_plane_by_offset,
    partition_face_by_plane,
)


from src.boundary_conditions import DisplacementBC
from src.naming_conventions.naming_conventions import (
    ModelComponents,
    NamingConventions,
)


from src.parts.abaqus_base_part import PartBaseClass
from src.abaqus_sets import EdgeSet, SurfaceSet
from src.naming_conventions.extraction_sets import ExtractionSets
from src.naming_conventions.part_components import PartComponents


class DiscreteLoadedPlateComponents(PartComponents):
    TRANSITION = "Transition"
    HORIZONTAL = "Horizontal"
    SYMMETRY = "Symmetry"
    UPPER = "Upper"
    LOWER = "Lower"
    LOADING = "Loading"
    BOUNDARY = "Boundary"
    ROTATION_LINE = "Rotation"


class DiscreteLoadedPlateSets(ExtractionSets):
    LONGITUDINAL = "Longitudinal"
    TRAVERSE = "Traverse"
    PIN = "Pin"
    LOAD_INTRODUCTION = NamingConventions.create_name(["Load", "Introduction"])

    @classmethod
    def traverse_mesh_transition_line_name(cls, line_number):
        return NamingConventions.create_name(
            [
                cls.TRAVERSE,
                PartComponents.MESH,
                DiscreteLoadedPlateComponents.TRANSITION,
                PartComponents.LINE,
                str(line_number),
            ]
        )

    @classmethod
    def longitudinal_mesh_transition_line_name(cls, line_number):
        return NamingConventions.create_name(
            [
                cls.LONGITUDINAL,
                PartComponents.MESH,
                DiscreteLoadedPlateComponents.TRANSITION,
                PartComponents.LINE,
                str(line_number),
            ]
        )

    @classmethod
    def longitudinal_plane_name(cls, plane_number):
        return NamingConventions.create_name(
            [
                DiscreteLoadedPlateComponents.TRANSITION,
                PartComponents.PLANE,
                str(plane_number),
            ]
        )

    @staticmethod
    def mid_load_introduction_plane_name(i):
        return "Load-Introduction-Plane-{num}-Mid".format(num=str(i))


class DiscreteLoadedPlateBase(PartBaseClass):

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
    ):
        super(DiscreteLoadedPlateBase, self).__init__(part_name, model)
        self.width = width
        self.length = length
        self.load_introduction_width = load_introduction_width
        self.mesh_sizes = mesh_sizes
        self.mesh_section_length = mesh_section_length
        self.mesh_transition_length = mesh_transition_length
        self.traverse_load_extraction_location = traverse_load_extraction_location

    @property
    @abstractmethod
    def upper_coordinates(self):
        pass

    @property
    @abstractmethod
    def lower_coordinates(self):
        pass

    @property
    @abstractmethod
    def load_introduction_coordinates(self):
        pass

    @property
    @abstractmethod
    def boundary_coordinates(self):
        pass

    @property
    def upper_edge(self):
        return EdgeSet(
            DiscreteLoadedPlateComponents.UPPER,
            self.upper_coordinates,
        )

    @property
    def lower_edge(self):
        return EdgeSet(DiscreteLoadedPlateComponents.LOWER, self.lower_coordinates)

    @property
    def loading_edge(self):
        return EdgeSet(
            DiscreteLoadedPlateComponents.LOADING, self.load_introduction_coordinates
        )

    @property
    def boundary_edge(self):
        return EdgeSet(
            DiscreteLoadedPlateComponents.BOUNDARY,
            self.boundary_coordinates,
        )

    @property
    def edges(self):
        return [
            self.upper_edge,
            self.lower_edge,
            self.loading_edge,
            self.boundary_edge,
        ]

    @property
    @abstractmethod
    def traverse_extraction_node_set_box(self):
        pass

    @property
    def traverse_extraction_node_set(self):
        return (
            self.traverse_extraction_node_set_name,
            self.traverse_extraction_node_set_box,
        )

    @property
    def traverse_extraction_node_set_name(self):
        return NamingConventions.create_name(
            [
                PartComponents.NODES,
                ExtractionSets.EXTRACTION,
                DiscreteLoadedPlateSets.TRAVERSE,
            ]
        )

    @property
    def pin_node_set(self):
        return self.pin_node_set_name, self.pin_node_set_box

    @property
    def pin_node_set_name(self):
        return NamingConventions.create_name(
            [
                PartComponents.NODES,
                DiscreteLoadedPlateSets.PIN,
            ]
        )

    @property
    @abstractmethod
    def pin_node_set_box(self):
        pass

    @property
    def upper_surface(self):
        return SurfaceSet(
            DiscreteLoadedPlateComponents.UPPER,
            self.upper_coordinates,
        )

    @property
    def lower_surface(self):
        return SurfaceSet(
            DiscreteLoadedPlateComponents.LOWER,
            self.lower_coordinates,
        )

    @property
    def left_surface(self):
        return SurfaceSet(
            DiscreteLoadedPlateComponents.LOADING, self.load_introduction_coordinates
        )

    @property
    def right_surface(self):
        return SurfaceSet(
            DiscreteLoadedPlateComponents.BOUNDARY,
            self.boundary_coordinates,
        )

    @property
    def surfaces(self):
        return [
            self.upper_surface,
            self.lower_surface,
            self.left_surface,
            self.right_surface,
        ]

    @property
    def upper_coordinate(self):
        return self.width / 2

    @property
    def lower_coordinate(self):
        return -self.width / 2

    @property
    def right_coordinate(self):
        return self.length / 2

    @property
    def left_coordinate(self):
        return -self.length / 2

    @property
    def mesh_transitions(self):
        return len(self.mesh_sizes) - 1

    @property
    def longitudinal_extraction_set_name(self):
        return NamingConventions.create_name(
            [ExtractionSets.EXTRACTION, DiscreteLoadedPlateSets.LONGITUDINAL, "1"]
        )

    @property
    def edges_to_seed(self):
        edges = list()
        edges += self.seed_vertical_edges
        edges += self.seed_horizontal_edges
        return edges

    @property
    def seed_vertical_edges(self):
        return [
            ([name, self.vertical_line_names[i * 2 + 1]], size)
            for i, (name, size) in enumerate(
                zip(self.vertical_line_names[::2], self.mesh_sizes)
            )
        ]

    @property
    def seed_horizontal_edges(self):
        return [
            ([name], size)
            for name, size in zip(
                self.longitudinal_mesh_transition_line_names[::2], self.mesh_sizes
            )
        ]

    @property
    @abstractmethod
    def longitudinal_coordinates(self):
        pass

    @property
    def longitudinal_mesh_transition_line_names(self):
        return [
            DiscreteLoadedPlateSets.longitudinal_mesh_transition_line_name(i)
            for i, _ in enumerate(self.longitudinal_coordinates, 1)
        ]

    @property
    def vertical_line_names(self):
        names = [self.loading_edge.set_name]
        names += self.traverse_mesh_transition_line_names
        names.append(self.boundary_edge.set_name)
        return names

    @property
    def traverse_mesh_transition_line_names(self):
        return [
            DiscreteLoadedPlateSets.traverse_mesh_transition_line_name(i)
            for i, _ in enumerate(self.longitudinal_coordinates[1:-1], 1)
        ]

    @property
    def element_type_region(self):
        return (self.part.faces[:],)

    @property
    def node_sets(self):
        sets = [edge.set_name for edge in self.edges]
        sets += [
            self.longitudinal_extraction_set_name,
            DiscreteLoadedPlateSets.LOAD_INTRODUCTION,
        ]
        return sets

    @property
    def bounding_box_node_sets(self):
        return [
            self.traverse_extraction_node_set,
            self.pin_node_set,
        ]

    def create_boundary_conditions(self):
        return [
            DisplacementBC(
                NamingConventions.create_name(
                    [
                        ModelComponents.PIN,
                        DiscreteLoadedPlateComponents.BOUNDARY,
                        ModelComponents.XZ,
                    ]
                ),
                self.name,
                self.right_boundary_edge_name,
                self.right_edge_boundary_conditions,
                datum=self.boundary_conditions_datum,
            ),
            DisplacementBC(
                NamingConventions.create_name(
                    [
                        ModelComponents.PIN,
                        DiscreteLoadedPlateComponents.BOUNDARY,
                        ModelComponents.Y,
                    ]
                ),
                self.name,
                self.pin_node_set_name,
                self.pin_node_set_boundary_conditions,
                datum=self.boundary_conditions_datum,
            ),
        ]

    @property
    def right_boundary_edge_name(self):
        return NamingConventions.create_name(
            [
                PartComponents.NODES,
                PartComponents.EDGE,
                DiscreteLoadedPlateComponents.BOUNDARY,
            ]
        )

    @property
    def left_boundary_edge_name(self):
        return NamingConventions.create_name(
            [
                PartComponents.NODES,
                PartComponents.EDGE,
                DiscreteLoadedPlateComponents.LOADING,
            ]
        )

    @property
    def boundary_conditions_datum(self):
        return None

    @property
    def right_edge_boundary_conditions(self):
        return ["u1", "u3"]

    @property
    def pin_node_set_boundary_conditions(self):
        return ["u2"]

    @property
    def discrete_load_introduction_node_set_name(self):
        return NamingConventions.create_name(
            [
                PartComponents.NODES,
                DiscreteLoadedPlateSets.LOAD_INTRODUCTION,
            ]
        )

    @property
    @abstractmethod
    def longitudinal_sections_reference_plane(self):
        pass

    def create_mesh_transition_partitions(self):
        for i, offset in enumerate(self.longitudinal_coordinates[1:-1], 1):
            plane = create_plane_by_offset(
                self.part,
                DiscreteLoadedPlateSets.longitudinal_plane_name(i),
                offset,
                self.longitudinal_sections_reference_plane,
            )
            partition_face_by_plane(
                self.part, self.part.faces, self.part.datums[plane.id]
            )
            create_edge_set_by_coordinates(
                self.part,
                self.traverse_mesh_transition_line_names[i - 1],
                self.create_longitudinal_coordinates(offset),
            )

    @abstractmethod
    def create_longitudinal_coordinates(self, lengthwise_coordinate):
        pass

    @property
    def rotation_angle(self):
        return 0

    def create_longitudinal_symmetry_partition(self):
        plane = self.create_longitudinal_symmetry_plane()
        partition_face_by_plane(self.part, self.part.faces, self.part.datums[plane.id])
        coordinates = tuple(
            (
                self.create_longitudinal_coordinates(
                    (y_line + self.longitudinal_coordinates[i]) / 2
                ),
            )
            for i, y_line in enumerate(self.longitudinal_coordinates[:-1], 1)
        )
        create_edge_set_by_coordinates(
            self.part,
            self.longitudinal_extraction_set_name,
            coordinates,
        )

    @abstractmethod
    def create_longitudinal_symmetry_plane(self):
        pass


def main():
    pass


if __name__ == "__main__":
    main()


# End
