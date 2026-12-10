"""
Solid tubes

In this module the classes to create solid tubes can be found. This entails a 
single layer solid tube, and a layered solid tube.

Hydrogen Storage in Civil Aviation
Victor Poorte, 2023
"""


from abc import ABCMeta, abstractmethod
import math

import abaqus_sets
import tubes
from abaqus import OFF  # type: ignore
from abaqusConstants import (  # type: ignore
    COPLANAR_EDGES,
    DEFAULT,
    DEFORMABLE_BODY,
    GRADIENT,
    SIDE1,
    SIMPSON,
    SOLID,
    THREE_D,
)

import parts


class Laminate(ABCMeta):
    @property
    @abstractmethod
    def thickness(self):
        return None


class SolidTube(parts.Part):
    def __init__(
        self,
        inner_radius,
        length,
        thickness,
        circ_seed,
        length_seed,
        model_name=parts.MODEL_NAME,
    ):
        ## type: (float, float, float, int, int, str) -> None
        """Initialiser for the solid tube. This class entails a single layered
        tube, meaning that a single layer of shell elements goes through the
        thickness of the tube.

        Args:
            inner_radius (float): Inner radius of the tube.
            length (float): Length of the tube.
            thickness (float): Thickness of the tube.
            circ_seed (int): Seed for the number of elements along the circumference of the tube.
            length_seed (int): Seed for the number of elements along the length of the tube.
            model_name (str, optional): Name of the model to which the tube belongs. Defaults to parts.MODEL_NAME.

        Returns:
            None
        """
        super(SolidTube, self).__init__(tubes.TUBE_NAME, model_name=model_name)
        self.inner_radius = inner_radius
        self.length = length
        self.thickness = thickness
        self.circ_seed = circ_seed
        self.length_seed = length_seed

        return None

    @property
    def outer_radius(self):
        """Attribute to access the outer radius of the tube,"""
        return self.inner_radius + self.thickness

    def create_part(self, angle=180):
        """Method to create the solid tube. The part is created by
        revolution. Thus the angle that is provided is the angle of revolution.
        The revolution angle is of 180 deg, such that the tube can be analysed
        with an applied bending load.

        Args:
            angle (int, optional): Rotation angle of the part. Defaults to 180.

        Returns:
            None
        """
        sketch = self.model.ConstrainedSketch(
            name="__profile__", sheetSize=200.0
        )
        geometry = sketch.geometry
        sketch.ConstructionLine(point1=(0.0, -100.0), point2=(0.0, 100.0))
        sketch.FixedConstraint(entity=geometry[2])
        sketch.rectangle(
            point1=(self.inner_radius, 0.0),
            point2=(self.outer_radius, self.length),
        )

        part = self.model.Part(
            name=self.name, dimensionality=THREE_D, type=DEFORMABLE_BODY
        )
        part.BaseSolidRevolve(
            sketch=sketch, angle=angle, flipRevolveDirection=OFF
        )
        sketch.unsetPrimaryObject()
        del self.model.sketches["__profile__"]

        return None

    def create_part_set(self):
        self.part.Set(cells=self.part.cells, name=self.name)

    @property
    def edges(self):
        # type: () -> list[abaqus_sets.EdgeSet]
        edges = [
            (
                tubes.TubeSets.SYM_Z_UPPER_INNER,
                abaqus_sets.Coordinates(self.inner_radius, self.length / 2, 0),
                self.length_seed,
            ),
            (
                tubes.TubeSets.SYM_Z_UPPER_OUTER,
                abaqus_sets.Coordinates(self.outer_radius, self.length / 2, 0),
                self.length_seed,
            ),
            (
                tubes.TubeSets.SYM_Z_LOWER_INNER,
                abaqus_sets.Coordinates(
                    -self.inner_radius, self.length / 2, 0
                ),
                self.length_seed,
            ),
            (
                tubes.TubeSets.SYM_Z_LOWER_OUTER,
                abaqus_sets.Coordinates(
                    -self.outer_radius, self.length / 2, 0
                ),
                self.length_seed,
            ),
            (
                tubes.TubeSets.SYM_Y_INNER,
                abaqus_sets.Coordinates(0, 0, self.inner_radius),
                self.circ_seed,
            ),
            (
                tubes.TubeSets.SYM_Y_OUTER,
                abaqus_sets.Coordinates(0, 0, self.outer_radius),
                self.circ_seed,
            ),
            (
                tubes.TubeSets.END_CAP_INNER,
                abaqus_sets.Coordinates(0, self.length, self.inner_radius),
                self.circ_seed,
            ),
            (
                tubes.TubeSets.END_CAP_OUTER,
                abaqus_sets.Coordinates(0, self.length, self.outer_radius),
                self.circ_seed,
            ),
        ]
        return [
            abaqus_sets.EdgeSet(name, coord, seed)
            for name, coord, seed in edges
        ]

    @property
    def element_type_region(self):
        return (self.part.cells[:],)

    @property
    def outer_surface(self):
        """Method to access te outer surface of the tube."""
        return abaqus_sets.SurfaceSet(
            tubes.TubeSets.OUTER,
            abaqus_sets.Coordinates(0, self.length / 2, self.outer_radius),
        )

    @property
    def inner_surface(self):
        """Method to access the inner surface of the tube."""
        return abaqus_sets.SurfaceSet(
            tubes.TubeSets.INNER,
            abaqus_sets.Coordinates(0, self.length / 2, self.inner_radius),
        )

    @property
    def end_cap_surface(self):
        """Method to access the end cap surface of the tube."""
        return abaqus_sets.SurfaceSet(
            tubes.TubeSets.END_CAP,
            abaqus_sets.Coordinates(
                0, self.length, (self.inner_radius + self.outer_radius) / 2
            ),
        )

    @property
    def sym_y_surface(self):
        """Surface which cuts the tube at half the length."""
        return abaqus_sets.SurfaceSet(
            tubes.TubeSets.SYM_Y,
            abaqus_sets.Coordinates(
                0, 0, (self.inner_radius + self.outer_radius) / 2
            ),
        )

    @property
    def sym_z_lower_surface(self):
        """Lower surface originating from the lengthwise cut."""
        return abaqus_sets.SurfaceSet(
            tubes.TubeSets.SYM_Z_LOWER,
            abaqus_sets.Coordinates(
                (self.inner_radius + self.outer_radius) / 2, self.length / 2, 0
            ),
        )

    @property
    def sym_z_upper_surface(self):
        """Upper surface originating from the lengthwise cut."""
        return abaqus_sets.SurfaceSet(
            tubes.TubeSets.SYM_Z_UPPER,
            abaqus_sets.Coordinates(
                -(self.inner_radius + self.outer_radius) / 2,
                self.length / 2,
                0,
            ),
        )

    @property
    def faces(self):
        # type: () -> list[abaqus_sets.SurfaceSet]
        return [
            self.inner_surface,
            self.outer_surface,
            self.end_cap_surface,
            self.sym_y_surface,
            self.sym_z_lower_surface,
            self.sym_z_upper_surface,
        ]

    def create_laminate(self, laminate, symmetric=False):
        # This is required for the field output generation
        self.layups = [parts.PartComponents.LAYUP]

        # Set the reference orientation of the layup
        reference_surface = tubes.TubeSets.CONNECTOR.join(
            [parts.PartComponents.SURFACE, tubes.TubeSets.OUTER]
        )
        reference_edge = tubes.TubeSets.CONNECTOR.join(
            [parts.PartComponents.EDGE, tubes.TubeSets.SYM_Z_LOWER_INNER]
        )

        # Assign layup to part
        self.assign_layup_to_region(
            self.part.sets[self.name],
            reference_surface,
            reference_edge,
            laminate,
            parts.PartComponents.LAYUP,
            symmetric,
        )

    def assign_layup_to_region(
        self,
        region,
        reference_surface,
        reference_edge,
        laminate,
        layup_name,
        symmetric,
    ):
        """Method to access a laminate to the provided region.

        In the single layered tube this is to assign the laminate to the whole
        tube, whereas in the layered tube this is used iteratively to assign
        the laminates to each section.

        Args:
            region (object): Region as defined by an abaqus object.
            reference_surface (object): Reference surface used to define the orientation of the laminate, in the form of an abaqus object.
            reference_edge (object): Reference edge to used to define the orientation of the laminate, in the form of an Abaqus object.
            laminate (Laminate): Laminate to be assigned.
            layup_name (str): Name of the layup.
            symmetric (bool): Indicating whether the laminate is to be generated symmetrically.

        Returns:
            None
        """
        # This is the abaqus instance of the layup
        compositeLayup = self.create_compositeLayup(layup_name, symmetric)

        self.set_composite_reference_orientation(
            compositeLayup, reference_surface, reference_edge
        )

        # Add the plies to the layup
        for i, ply in enumerate(laminate.plies, 1):
            self.create_ply(
                compositeLayup,
                ply,
                region,
                "Ply-{ply_number}".format(ply_number=i),
            )

    def create_compositeLayup(self, layup_name, symmetric):
        # type: (str, bool) -> object
        """Method to create the abaqus instance of the composite layup. This
        is for a solid part.

        Args:
            layup_name (str): Name to be given to the layup.
            symmetric (bool): Whether the layup is to be created symmetric.

        Returns:
            CompositeLayup: Class of abaqus
        """
        compositeLayup = self.part.CompositeLayup(
            name=layup_name,
            description="",
            elementType=SOLID,
            symmetric=symmetric,
        )
        compositeLayup.Section(
            preIntegrate=OFF,
            integrationRule=SIMPSON,
            poissonDefinition=DEFAULT,
            thicknessModulus=None,
            temperature=GRADIENT,
            useDensity=OFF,
        )

        return compositeLayup

    def create_extraction_element_sets(self):
        delta = 0.5
        theta = math.pi / self.circ_seed
        for i in range(self.circ_seed / 2):
            # Create one section of the circumference
            x_min = (
                self.inner_radius * math.sin(math.pi / 2 - (i + 1) * theta)
                - delta
            )
            x_max = (
                self.outer_radius * math.sin(math.pi / 2 - i * theta) + delta
            )
            z_min = (
                self.inner_radius * math.cos(math.pi / 2 - i * theta) - delta
            )
            z_max = (
                self.outer_radius * math.cos(math.pi / 2 - (i + 1) * theta)
                + delta
            )
            bounding_box = abaqus_sets.BoundingBox(
                x_min,
                -delta,
                z_min,
                x_max,
                self.length / self.length_seed + delta,
                z_max,
            )
            self.create_element_set(
                tubes.TubeSets.CIRCUMFERENTIAL_ELEMENT + "-" + str(i + 1),
                bounding_box,
            )
            # Create the other section of the circumference
            x_min = self.outer_radius * math.sin(-(i + 1) * theta) - delta
            x_max = self.inner_radius * math.sin(-i * theta) + delta
            z_min = self.inner_radius * math.cos(-(i + 1) * theta) - delta
            z_max = self.outer_radius * math.cos(-i * theta) + delta
            bounding_box = abaqus_sets.BoundingBox(
                x_min,
                -delta,
                z_min,
                x_max,
                self.length / self.length_seed + delta,
                z_max,
            )
            self.create_element_set(
                tubes.TubeSets.CIRCUMFERENTIAL_ELEMENT
                + "-"
                + str(i + 1 + self.circ_seed / 2),
                bounding_box,
            )

    def create_lower_pin_set(self):
        delta = 0.5
        bounding_box = tubes.abaqus_sets.BoundingBox(
            -delta,
            -delta,
            self.inner_radius - delta,
            delta,
            delta,
            self.outer_radius + delta,
        )
        self.create_node_set_from_bounding_box(
            tubes.TubeSets.PIN_IN_SYMMETRY, bounding_box
        )

    def create_mesh_sets(self):
        for face in self.faces:
            self.create_node_set_from_face(face)

        self.create_extraction_element_sets()
        self.create_lower_pin_set()

        return None

    def assign_element_stack_direction(self):
        """Assign element stack direction. The laminate is assumed to be stacked
        from the inner layer, outwards. As would be done with filament winding.
        """
        face = self.part.faces.findAt(self.outer_surface.coordinates.tuple)
        self.part.assignStackDirection(
            referenceRegion=face, cells=self.part.cells[:]
        )


class ThickLayeredTube(SolidTube):
    @property
    def y_symmetric_inner_edge_name(self):
        return tubes.TubeSets.CONNECTOR.join(
            [parts.PartComponents.EDGE, tubes.TubeSets.SYM_Y_INNER]
        )

    def inner_edge_coordinates(self):
        # type: () -> tuple[float]
        """This method returns the coordinates of the inner layer of a partition
        that is to be created. This corresponds to the outer layer of te
        previous layer, or the inner radius for the first layer.

        Returns:
            tube(float): Coordinates for the inner edge.
        """
        return (self.inner_radius, self.length / 2, 0)

    def partition_face_coordinates(self, thickness, offset_from_inner_edge):
        # type: (float, float) -> tuple[float]
        """This method is used to create the coordinates which are to be
        used to select the face that is to be partitioned to create the
        laminate layers. Or to create a set from the partitioned cell.

        Args:
            thickness (float): Thickness of the layer that is to be created
            offset_from_inner_edge (float): Offset of the inner layer to the
            inner radius of the edge.
        """
        return (
            self.inner_radius + offset_from_inner_edge + thickness / 2,
            self.length / 2,
            0,
        )

    def create_cell_partition(self, thickness, offset_from_inner_edge):
        # type: (float, float) -> None
        """Method to create a circumferential partition of the tube, of
        thickness as provided, with the inner part with an offset from the
        inner radius of the tube as provided.

        This is to be used to create the circumferential sections of the
        laminate.

        It is chosen to create section such that the tube shares the nodes,
        reducing the computational effort.

        Args:
            thickness (float): Thickness of the layer/section to be created.
            offset_from_inner_edge (float): Offset of the inner surface of the layer from the inner radius of the tube.
        """

        # Create a line on the face of the tube, which is used to revolve
        # and actually create the section.
        self.create_face_partition(thickness, offset_from_inner_edge)
        # Face location and edge location for finding instances
        face_location = self.partition_face_coordinates(
            thickness, offset_from_inner_edge
        )
        # find the edge which is to be revolved
        partition_edge = self.part.edges.findAt(
            self.partition_edge_coordinates(thickness, offset_from_inner_edge)
        )
        # Find the edge which defines the sweep direction.
        sweep_edge = self.part.sets[self.y_symmetric_inner_edge_name].edges[0]
        # Create partition
        self.create_revolved_partition(
            face_location, partition_edge, sweep_edge
        )

    def create_face_partition(self, thickness, offset_from_inner_edge):
        # type: (float, float) -> None
        """Method to create a partition of the face of the tube. The partition
        is used to create the layer partitions through the thickness of the
        tube.

        Args:
            thickness (float): Thickness of the partition.
            offset_from_inner_edge (float): Offset of the inner surface of the partition to the inner surface of the tube.

        Returns:
            None
        """
        # Define the faces to be partitioned
        face = self.part.faces.findAt(
            self.partition_face_coordinates(thickness, offset_from_inner_edge)
        )
        inner_edge = self.part.edges.findAt(self.inner_edge_coordinates())

        # Create sketch of the partition line
        transform = self.part.MakeSketchTransform(
            sketchPlane=face,
            sketchUpEdge=inner_edge,
            sketchPlaneSide=SIDE1,
            origin=(
                self.inner_radius + offset_from_inner_edge + thickness,
                0.0,
                0.0,
            ),
        )
        sketch = self.model.ConstrainedSketch(
            name="__profile__",
            sheetSize=self.length,
            gridSpacing=50,
            transform=transform,
        )
        self.part.projectReferencesOntoSketch(
            sketch=sketch, filter=COPLANAR_EDGES
        )
        sketch.Line(point1=(0.0, 0.0), point2=(0.0, self.length))

        # Create the partition
        self.part.PartitionFaceBySketch(
            sketchUpEdge=inner_edge, faces=[face], sketch=sketch
        )
        del self.model.sketches["__profile__"]

        return None

    def create_laminate_partitions(self, layers):
        # type: (list[Laminate]) -> None
        """Method to create the through the thickness partitions of the part.

        Args:
            layers (list[Laminate]): List of laminate, representing the through the thickness laminates of the tube.
        """
        inner_radius_offset = 0
        for i, laminate in enumerate(layers[:-1], 1):
            self.create_cell_partition(laminate.thickness, inner_radius_offset)
            inner_radius_offset += laminate.thickness
            self.create_cell_set(
                laminate.thickness, inner_radius_offset, self.cell_set_name(i)
            )

        # The last cell set needs to be created as its not included in the loop
        # This cell is not included as the partition does not need to be created
        # as its already there due to the previous section. It only needs to be
        # named.
        inner_radius_offset += layers[-1].thickness
        self.create_cell_set(
            layers[-1].thickness,
            inner_radius_offset,
            self.cell_set_name(i + 1),
        )

    def create_laminate_reference_surfaces(self, layers):
        # type: (list[Laminate]) -> None
        """Method to create the reference surface of the sections to be used
        to define the orientations of laminate.

        Note: The outer surfaces need to be taken to ensure the right normal
        direction of the laminate.

        Args:
            layers (list[Laminate]): List of laminates going through the thickness of the laminate.

        Returns:
            None
        """
        inner_radius_offset = 0
        for i, layer in enumerate(layers, 1):
            inner_radius_offset += layer.thickness
            name = self.reference_surface_name(i)
            cords = abaqus_sets.Coordinates(
                0, self.length / 2, self.inner_radius + inner_radius_offset
            )
            self.create_surface_set(name, cords)

        return None

    def create_laminate_reference_edges(self, layers):
        # type: (list[Laminate]) -> None
        """Method to create the reference edges of the sections, to be used to
        define the orientations of the laminates.

        Note: Using the appropriate edge is crucial for the orientation of the
        laminate.

        Args:
            layers (list[Laminate]): List of laminates going through the thickness of the tube.

        Returns:
            None
        """
        inner_radius_offset = 0
        for i, layer in enumerate(layers, 1):
            name = self.reference_edge_name(i)
            coordinates = abaqus_sets.Coordinates(
                self.inner_radius + inner_radius_offset, self.length / 2, 0
            )
            self.create_edge_set(name, coordinates)
            inner_radius_offset += layer.thickness

    @staticmethod
    def cell_set_name(index):
        """Method to create the name of the section name for the given index."""
        return parts.PartComponents.CONNECTOR.join(
            [parts.PartComponents.CELL, str(index)]
        )

    @staticmethod
    def reference_edge_name(index):
        """Method to create the name of the edge name for the given index."""
        return parts.PartComponents.CONNECTOR.join(
            [
                parts.PartComponents.EDGE,
                parts.PartComponents.LAMINA,
                str(index),
            ]
        )

    @staticmethod
    def reference_surface_name(index):
        """Method to create the name of the surface name for the given index."""
        return parts.PartComponents.CONNECTOR.join(
            [
                parts.PartComponents.SURFACE,
                parts.PartComponents.LAMINA,
                str(index),
            ]
        )

    def create_laminate(self, layers, symmetric=False):
        # Preparations of the layers for the laminate
        self.create_laminate_partitions(layers)
        self.create_laminate_reference_surfaces(layers)
        self.create_laminate_reference_edges(layers)

        def layup_name(index):
            return parts.PartComponents.CONNECTOR.join(
                [parts.PartComponents.LAYUP, str(index)]
            )

        # This is to be used later in the output requests
        self.layups = [layup_name(i) for i, _ in enumerate(layers, 1)]

        for i, laminate in enumerate(layers, 1):
            self.assign_layup_to_region(
                self.part.sets[self.cell_set_name(i)],
                self.reference_surface_name(i),
                self.reference_edge_name(i),
                laminate,
                layup_name(i),
                symmetric,
            )

        return None

    def create_cell_set(self, thickness, offset_from_inner_radius, set_name):
        # type: (float, float, str) -> None
        """Method to create a cell set of a partition.

        Args:
            thickness (float): Thickness of the partition.
            offset_from_inner_radius (float): Offset of the inner surface of the partition to the inner surface of the tube.
            set_name (str): Name of the set.

        Returns:
            None
        """
        cell = self.part.cells.findAt(
            self.partition_cell_set_coordinates(
                offset_from_inner_radius, thickness
            )
        )
        i = cell.index
        self.part.Set(cells=self.part.cells[i : i + 1], name=set_name)

    def partition_cell_set_coordinates(
        self, offset_from_inner_radius, thickness
    ):
        # type: (float, float) -> tuple[float]
        """Method to create the coordinates tuple to locate the section.

        Args:
            offset_from_inner_radius (float): Offset of the inner surface of the section from the inner surface of the tube.
            thickness (float): Thickness pf the section.

        Returns:
            tuple[float]: Tuple with the coordinated used to locate the section.
        """
        return (
            self.inner_radius + offset_from_inner_radius - thickness / 2,
            self.length / 2,
            0,
        )

    def partition_edge_coordinates(self, thickness, offset_from_inner_edge):
        # type: (float, float) -> tuple[float]
        """Coordinates of the edge that is revolved to create the cell
        partitions.

        Args:
            thickness (float): Thickness of the layer.
            offset_from_inner_edge (float): Offset of the inner face to the
            inner radius.

        Returns:
            tuple(float): Coordinates of the partition edge.
        """
        return (
            self.inner_radius + offset_from_inner_edge + thickness,
            self.length / 2,
            0,
        )

    def create_revolved_partition(
        self, face_location, partition_edge, sweep_edge
    ):
        # type: (tuple[float], str, str) -> None
        """Method to create a revolved partition.

        Args:
            face_location (tuple[float]): Location of the face where the partition sketch has been created, used to locate the cell which is to be partitioned.
            partition_edge (object): Abacus object presenting the edge which is going to be revolved to create the section.
            sweep_edge (object): Abaqus object presenting the edge which guides the section revolution (Inner edge of the tube.)
        """
        cells = self.part.cells.findAt(face_location)
        self.part.PartitionCellBySweepEdge(
            sweepPath=sweep_edge, cells=cells, edges=(partition_edge,)
        )


def main():
    pass


if __name__ == "__main__":
    main()


# End
