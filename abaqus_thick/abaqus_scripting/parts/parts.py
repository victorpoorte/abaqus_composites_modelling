"""
Parts

The parts module and with it the part class preset the basis for part 
definitions. Here the PartBaseClass class represents the basis for other 
part definitions, with the methods required for the models creation in other
modules. The Part class already has some implementations which 
can be useful in other parts and are only used by the part instance itself.

Hydrogen Storage in Civil Aviation
Victor Poorte, 2023
"""

from abc import abstractmethod, ABCMeta

from abaqus import mdb  # type: ignore
from abaqusConstants import (  # type: ignore
    FIXED,
    AXIS_1,
    AXIS_3,
    DISCRETE,
    EDGE,
    ROTATION_ANGLE,
    ROTATION_NONE,
    STACK_3,
    SURFACE,
    SPECIFY_THICKNESS,
    SPECIFY_ORIENT,
)

import abaqus_sets


MODEL_NAME = "Model-1"


class Material(ABCMeta):
    @property
    @abstractmethod
    def name(self):
        # type: () -> str
        pass


class Ply(ABCMeta):
    @property
    @abstractmethod
    def material(self):
        # type: () -> Material
        pass

    @property
    @abstractmethod
    def thickness(self):
        # type: () -> float
        pass

    @property
    @abstractmethod
    def orientation(self):
        # type: () -> float
        pass


class Laminate(ABCMeta):
    pass


class PartComponents(abaqus_sets.PartComponents):
    LAYUP = "Layup"
    LAMINA = "Lam"


class PartBaseClass(object):
    def __init__(self):
        pass

    @abstractmethod
    def create_part(self):
        # type: () -> None
        """Method to create an instance of the part. This includes drawing the
        initial sketch and creating the instance, shell or solid.
        """
        pass

    @abstractmethod
    def create_part_sets(self):
        # type: () -> None
        """Method to create all the part related sets required for the model,
        this may include faces, edges, or surfaces.
        """
        pass

    @abstractmethod
    def create_laminate(self, laminate):
        # type: (Laminate | list[Laminate]) -> None
        """Method to assign the laminate to the part. In the case of shells and
        simple solids this creates a single laminate. In the case of layered
        solids, this creates all the laminates through the thickness.

        Note: This set-up assumes that composite parts are to be created.

        Args:
            laminate (Laminate | list[Laminate]): Laminate or list of laminates to be assigned to the part.
        """
        pass

    @abstractmethod
    def create_mesh(self, element_types):
        # type: (tuple) -> None
        """Method to create the mesh of the part. This includes seeding,
        assigning stack direction, and assigning element type.

        Args:
            element_types (tuple): The element types are to be created with the element type factory. The factory returns a tuple with possible element types, which are abaqus specific instances.
        """
        pass

    @abstractmethod
    def create_mesh_sets(self):
        # type: () -> None
        """Method to create all the part related sets required for the model,
        this may include node sets, but also extraction elements, for data
        elaboration.
        """
        pass


class Part(PartBaseClass):
    def __init__(self, part_name, model_name=MODEL_NAME):
        # type: (str, str) -> None
        """Partial implementation of the PartBaseClass. This has some support
        methods for the base methods. The class also defines more abstract
        methods which are to be defined in child classes.

        Args:
            part_name (str): Name of the part.
            model_name (str, optional): Name of the model. Defaults to MODEL_NAME.

        Returns:
            None
        """
        # super(Part, self).__init__()
        self.model_name = model_name
        self.name = part_name

        self.sets = dict()
        return None

    @property
    def model(self):
        """Attribute to access the Abaqus model tree"""
        return mdb.models[self.model_name]

    @property
    def part(self):
        # type: () -> object
        """Attribute to access the part in the Abaqus model tree."""
        return mdb.models[self.model_name].parts[self.name]

    @property
    @abstractmethod
    def edges(self):
        # type: () -> list[abaqus_sets.Edge]
        """Edges of te parts, required for set creation."""
        pass

    @property
    @abstractmethod
    def faces(self):
        # type: () -> list[abaqus_sets.Surface]
        """Faces of te parts, required for set creation."""
        pass

    def assign_element_stack_direction(self):
        # type: () -> None
        """
        Method to assign the stack direction of the part.

        Note: Method is defined as empty. Should it be needed, this method
        needs to be implemented.
        """
        pass

    def create_mesh(self, element_types):
        self.seed_edges()
        self.assign_element_type(element_types)
        self.generate_mesh()
        self.assign_element_stack_direction()

        return None

    @abstractmethod
    def create_extraction_element_sets(self):
        """Method to create a set of elements for result extraction."""
        pass

    def create_part_sets(self):
        self.create_part_set()
        self.create_edge_sets()
        self.create_surface_sets()

        return None

    @abstractmethod
    def create_part_set(self):
        # type: () -> None
        """Method to create the part set, to select the whole instance."""
        pass

    def create_edge_set(self, set_name, coordinates):
        # type: (str, abaqus_sets.Coordinates) -> None
        """Method to create an edge set.

        Args:
            set_name (str): Name of the created set.
            coordinates (abaqus_sets.Coordinates): Coordinates to locate the edge.

        Returns:
            None
        """
        edges = self.part.edges
        my_edge = edges.findAt(coordinates.tuple)
        edge = ((edges[my_edge.index : my_edge.index + 1]),)
        self.sets[set_name] = self.part.Set(edges=edge, name=set_name)

        return None

    def create_edge_sets(self):
        """Method to create a set out of all the edges."""
        for edge in self.edges:
            self.create_edge_set(edge.edge_set_name, edge.coordinates)

        return None

    def create_face_set(self, set_name, coordinates):
        # type: (str, abaqus_sets.Coordinates) -> None
        """Method to create a set from a face.

        Note: There is a distinction between faces and surfaces.

        Args:
            set_name (str): Name of the created set.
            coordinates (abaqus_coordinates.Coordinates): Coordinates to locate the face.

        Returns:
            None
        """
        faces = self.part.faces
        my_face = faces.findAt(coordinates.tuple)
        self.sets[set_name] = self.part.Set(
            faces=((faces[my_face.index : my_face.index + 1]),), name=set_name
        )

        return None

    def create_surface_set(self, face_name, coordinates):
        # type: (str, abaqus_sets.Coordinates) -> None
        """Method to create a set from a surface.

        Note: There is a distinction between faces and surfaces.

        Args:
            set_name (str): Name of the created set.
            coordinates (abaqus_coordinates.Coordinates): Coordinates to locate the surface.

        Returns:
            None
        """
        surfaces = self.part.faces
        my_face = surfaces.findAt(coordinates.tuple)
        self.sets[face_name] = self.part.Surface(
            side1Faces=((surfaces[my_face.index : my_face.index + 1]),),
            name=face_name,
        )

        return None

    def create_surface_sets(self):
        """Method to cerate a set from all surfaces."""
        for surface in self.faces:
            self.create_surface_set(surface.surf_set_name, surface.coordinates)

        return None

    def seed_edge(self, edge):
        # type: (abaqus_sets.Edge) -> None
        """Method to seed an edge.

        Args:
            edge (abaqus_sets.Edge): Edge to be seeded.

        Returns:
            None
        """
        my_edge = self.part.edges.findAt(edge.coordinates.tuple)
        self.part.seedEdgeByNumber(
            edges=(my_edge,), number=edge.seed_number, constraint=FIXED
        )

        return None

    def seed_edges(self):
        # type: () -> None
        """Method to seed all the edges."""
        for edge in self.edges:
            self.seed_edge(edge)

        return None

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
        self.part.setElementType(
            regions=self.element_type_region, elemTypes=element_types
        )

        return None

    def generate_mesh(self):
        """Method to generate the mesh, does not include preparation."""
        self.part.generateMesh()

        return None

    def create_element_set(self, set_name, bounding_box):
        # type: (str, abaqus_sets.BoundingBox) -> None
        """Method to create an element set using the bounding box.

        Args:
            set_name (str): Name of the created set.
            bounding_box (abaqus_sets.BoundingBox): Bounding box to select the elements.

        Returns:
            None
        """
        elements = self.part.elements.getByBoundingBox(
            bounding_box.x_min,
            bounding_box.y_min,
            bounding_box.z_min,
            bounding_box.x_max,
            bounding_box.y_max,
            bounding_box.z_max,
        )
        self.part.Set(elements=elements, name=set_name)

        return None

    def create_node_set_from_edge_set(self, edge):
        # type: (abaqus_sets.Edge) -> None
        """Method to create a node set from an edge.

        Args:
            edge (abaqus_sets.Edge): Edge from which the node set is to be created.

        Returns:
            None
        """
        nodes = self.part.edges.findAt(edge.coordinates.tuple).getNodes()
        self.part.Set(nodes=nodes, name=edge.node_set_name)

        return None

    def create_node_set_from_face(self, face):
        # type: (abaqus_sets.Face) -> None
        """Method to create a node set from a face.

        Args:
            edge (abaqus_sets.face): Face from which the node set is to be created.

        Returns:
            None
        """
        nodes = self.part.surfaces[face.surf_set_name].nodes
        self.part.Set(nodes=nodes, name=face.node_set_name)

        return None

    def create_node_set_from_bounding_box(self, name, bounding_box):
        nodes = self.part.nodes.getByBoundingBox(*bounding_box.unpack)
        self.part.Set(nodes=nodes, name=name)

    def set_composite_reference_orientation(
        self, composite_layup, surface_name, reference_edge_name
    ):
        # type: (object, str, str) -> None
        """Method to set the reference orientation of a composite. This is
        to define the reference coordinate system, by means of a reference
        surface and reference edge.

        Args:
            composite_layup (object): Abaqus composite layup object.
            surface_name (str): Name of the reference surface, should be a defined surface.
            reference_edge_name (str): Name of the reference edge, should be a defined set.

        Returns:
            None
        """
        composite_layup.ReferenceOrientation(
            orientationType=DISCRETE,
            localCsys=None,
            additionalRotationType=ROTATION_ANGLE,
            angle=0.0,
            additionalRotationField="",
            axis=AXIS_3,
            stackDirection=STACK_3,
            normalAxisDefinition=SURFACE,
            normalAxisRegion=self.part.surfaces[surface_name],
            normalAxisDirection=AXIS_3,
            flipNormalDirection=False,
            primaryAxisDefinition=EDGE,
            primaryAxisRegion=self.part.sets[reference_edge_name],
            primaryAxisDirection=AXIS_1,
            flipPrimaryDirection=False,
        )

        return None

    @staticmethod
    def create_ply(composite_layup, ply, region, ply_name):
        # type: (object, Ply, object, str) -> None
        """Static method to create a ply for the composite layup.

        Args:
            composite_layup (object): Abaqus instance of the layup.
            ply (Ply): Ply to be created.
            region (object): Region where the ply is to be assigned to.
            ply_name (str): Name of the ply.
        """
        composite_layup.CompositePly(
            suppressed=False,
            plyName=ply_name,
            region=region,
            material=ply.material.name,
            thicknessType=SPECIFY_THICKNESS,
            thickness=ply.thickness,
            orientationType=SPECIFY_ORIENT,
            orientationValue=ply.orientation,
            additionalRotationType=ROTATION_NONE,
            additionalRotationField="",
            axis=AXIS_3,
            angle=0.0,
            numIntPoints=3,
        )

        return None


def main():
    pass


if __name__ == "__main__":
    main()


# End
