from abc import abstractmethod

from src.abaqus_support_functions import (
    assign_element_type,
    create_edge_set_by_coordinates,
    create_edge_surface,
    create_laminate,
    create_node_set_bounding_box,
    create_plate_partition,
    seed_edges,
    create_nodes_set_from_set,
)


class PartBaseClass(object):
    def __init__(self, part_name, model):
        """Partial implementation of the PartBaseClass. This has some support
        methods for the base methods. The class also defines more abstract
        methods which are to be defined in child classes.

        Args:
            part_name (str): Name of the part.
            model (Abaqus Model): AbaqusModel.

        Returns:
            None
        """
        self.model = model
        self.name = part_name

        self.sets = dict()
        return None

    @property
    def part(self):
        # type: () -> object
        """Attribute to access the part in the Abaqus model tree."""
        return self.model.parts[self.name]

    @abstractmethod
    def create_part(self):
        # type: () -> None
        """Method to create an instance of the part. This includes drawing the
        initial sketch and creating the instance, shell or solid.
        """
        pass

    """Partition the Part"""

    @property
    @abstractmethod
    def partitions(self):
        pass

    def partition(self):
        for partition in self.partitions:
            partition()

    """Create Sets of the Part"""

    def create_part_sets(self):
        # type: () -> None
        """Method to create all the part related sets required for the model,
        this may include faces, edges, or surfaces. Note this does not include
        mesh sets, as the mesh is created later.
        """
        self.create_part_set()
        self.create_edge_sets()
        self.create_surface_sets()

        return None

    @abstractmethod
    def create_part_set(self):
        # type: () -> None
        """Method to create the part set, to select the whole instance."""
        pass

    @property
    @abstractmethod
    def edges(self):
        """Edges of te parts, required for set creation."""
        pass

    def create_edge_sets(self):
        """Method to create a set out of all the edges."""
        for edge in self.edges:
            create_edge_set_by_coordinates(
                self.part, edge.set_name, edge.locator.unpack
            )

        return None

    @property
    @abstractmethod
    def surfaces(self):
        """Faces of te parts, required for set creation."""
        pass

    def create_surface_sets(self):
        """Method to cerate a set from all surfaces."""
        for surface in self.surfaces:
            create_edge_surface(self.part, surface.set_name, surface.locator.unpack)

        return None

    """Mesh Preparation and Generation"""

    def create_mesh(self, element_types):
        self.seed_edges()
        self.assign_element_type(element_types)
        self.assign_element_stack_direction()
        self.generate_mesh()

        return None

    def assign_section(self, plies, laminate_name="Laminate"):
        return create_laminate(self.part, laminate_name, plies)

    @property
    @abstractmethod
    def edges_to_seed(self):
        pass

    def seed_edges(self):
        for names, size in self.edges_to_seed:
            seed_edges(self.part, names, size)

    @property
    @abstractmethod
    def element_type_region(self):
        """
        Attribute to define the element type region. This is needed to
        distinguish between shells and solids.
        """
        pass

    def assign_element_type(self, element_types):
        # type: (tuple) -> None
        """Method to assign the element type to the part.

        Args:
            element_types (tuple): Tuple with element types, which are created with the designated factory.

        Returns:
            None
        """
        assign_element_type(self.part, self.element_type_region, element_types)

        return None

    @abstractmethod
    def create_mesh_sets(self):
        # type: () -> None
        """Method to create all the part related sets required for the model,
        this may include node sets, but also extraction elements, for data
        elaboration.
        """
        pass

    def create_node_sets(self):
        self.create_set_node_sets()
        self.create_bounding_box_node_sets()

    @property
    @abstractmethod
    def node_sets(self):
        pass

    def create_set_node_sets(self):
        for node_set in self.node_sets:
            create_nodes_set_from_set(self.part, node_set)

    @property
    @abstractmethod
    def bounding_box_node_sets(self):
        pass

    def create_bounding_box_node_sets(self):

        for set_name, bounding_box in self.bounding_box_node_sets:
            create_node_set_bounding_box(self.part, set_name, bounding_box.unpack)

    def assign_element_stack_direction(self, *args, **kwargs):
        pass

    def generate_mesh(self):
        """Method to generate the mesh, does not include preparation."""
        self.part.generateMesh()

        return None

    """Supporting Methods"""

    def create_partition_and_set(
        self, mesh_line_coordinates, reference_edge_name, line_names
    ):
        create_plate_partition(
            self.model,
            self.part,
            reference_edge_name,
            mesh_line_coordinates,
        )
        self.name_partitioned_section(mesh_line_coordinates, line_names)

    def name_partitioned_section(self, mesh_line_coordinates, names):
        for coordinates, name in zip(mesh_line_coordinates, names):
            cord = (
                (coordinates[0][0] + coordinates[1][0]) / 2,
                (coordinates[0][1] + coordinates[1][1]) / 2,
                0,
            )
            create_edge_set_by_coordinates(self.part, name, cord)


def main():
    pass


if __name__ == "__main__":
    main()


# End
