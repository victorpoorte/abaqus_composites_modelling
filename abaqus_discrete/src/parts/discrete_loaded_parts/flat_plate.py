# import discrete_loaded_plate
#
# reload(discrete_loaded_plate)

from new_src.abaqus_support_functions import (
    create_edge_set_by_coordinates,
    create_plane_by_offset,
    create_plate,
    create_plate_partition,
)

from new_src.loading import ConcentratedLoad, LineLoad
from new_src.locators import BoundingBox, Coordinates
from new_src.naming_conventions.naming_conventions import (
    ModelComponents,
    NamingConventions,
)
from new_src.naming_conventions.part_components import PartComponents


from discrete_loaded_plate import (
    DiscreteLoadedPlateBase,
    DiscreteLoadedPlateComponents,
    DiscreteLoadedPlateSets,
)


class FlatDiscreteLoadedPlate(DiscreteLoadedPlateBase):

    def create_part(self):
        create_plate(self.name, self.width, self.length, self.model)

    @property
    def upper_coordinates(self):
        return Coordinates(0, self.upper_coordinate, 0)

    @property
    def lower_coordinates(self):
        return Coordinates(0, self.lower_coordinate, 0)

    @property
    def boundary_coordinates(self):
        return Coordinates(self.right_coordinate, 0, 0)

    @property
    def load_introduction_coordinates(self):
        return Coordinates(self.left_coordinate, 0, 0)

    @property
    def reference_edge_name(self):
        return NamingConventions.create_name(
            [PartComponents.EDGE, self.boundary_edge.name]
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
    def traverse_coordinates(self):
        lines = [self.lower_coordinate]
        lines += [sign * self.load_introduction_width / 2 for sign in [-1, 0, 1]]
        lines.append(self.upper_coordinate)
        return lines

    @property
    def partitions(self):
        return [
            self.create_mesh_transition_partitions,
            self.create_longitudinal_symmetry_partition,
            self.create_load_introduction_partition,
            self.create_horizontal_line_sets,
        ]

    def create_longitudinal_symmetry_plane(self):
        ref_plane = "Symmetry-Plane"
        return create_plane_by_offset(self.part, ref_plane, 0, "xz")

    def create_load_introduction_partition(self):
        # Create plate load introduction partitions
        line_coordinates = [
            tuple(
                (x_cord, sign * self.load_introduction_width / 2)
                for x_cord in self.longitudinal_coordinates[:2]
            )
            for sign in [-1, 1]
        ]
        create_plate_partition(
            self.model, self.part, self.reference_edge_name, line_coordinates
        )
        coordinates = tuple(
            ((self.left_coordinate, sign * self.load_introduction_width / 4, 0),)
            for sign in [1, -1]
        )
        create_edge_set_by_coordinates(
            self.part, DiscreteLoadedPlateSets.LOAD_INTRODUCTION, coordinates
        )

    def create_horizontal_line_sets(self):
        for i, (x_line, name) in enumerate(
            zip(self.longitudinal_coordinates[:-1], self.longitudinal_mesh_transition_line_names), 1
        ):
            x = (x_line + self.longitudinal_coordinates[i]) / 2
            coordinates = tuple(((x, y, 0),) for y in self.traverse_coordinates)
            create_edge_set_by_coordinates(self.part, name, coordinates)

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
            -self.length / 2 + node_location,
            -self.width / 2,
            0,
            -self.length / 2 + node_location,
            self.width / 2,
            0,
        )

        return bounding_box

    @property
    def pin_node_set_box(self):
        return BoundingBox(*(2 * self.boundary_coordinates.unpack))

    @property
    def discrete_load_introduction_node_set(self):
        bounding_box = BoundingBox(
            self.left_coordinate,
            -self.load_introduction_width / 2,
            0,
            self.left_coordinate,
            self.load_introduction_width / 2,
            0,
        )
        return self.discrete_load_introduction_node_set_name, bounding_box

    def create_loadings(
        self, concentrated_load, traverse_load, longitudinal_load, step_name="Loading"
    ):
        return [
            LineLoad(
                NamingConventions.create_name(
                    [ModelComponents.LOAD, DiscreteLoadedPlateComponents.UPPER]
                ),
                self.name,
                step_name,
                self.upper_surface.set_name,
                traverse_load,
            ),
            LineLoad(
                NamingConventions.create_name(
                    [ModelComponents.LOAD, DiscreteLoadedPlateComponents.LOWER]
                ),
                self.name,
                step_name,
                self.lower_surface.set_name,
                traverse_load,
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
            ConcentratedLoad(
                NamingConventions.create_name(
                    [ModelComponents.CONCENTRATED, ModelComponents.LOAD]
                ),
                self.name,
                step_name,
                self.discrete_load_introduction_node_set_name,
                concentrated_load,
                "x",
                datum=self.boundary_conditions_datum,
            ),
        ]

    @property
    def longitudinal_sections_reference_plane(self):
        return "yz"

    def create_longitudinal_coordinates(self, lengthwise_coordinate):
        return (lengthwise_coordinate, 0, 0)


def main():
    pass


if __name__ == "__main__":
    main()


# End
