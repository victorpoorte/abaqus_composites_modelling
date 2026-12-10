"""
Shell Tube

In this module the tube modelled as a shell can be found.

Hydrogen Storage for Civil Aviation
Victor Poorte, 2023
"""

import math
from abc import ABCMeta, abstractmethod
from imp import reload

import abaqus_sets
import tubes
from abaqus import OFF, mdb  # type: ignore
from abaqusConstants import (  # type: ignore
    DEFAULT,
    DEFORMABLE_BODY,
    FROM_SECTION,
    GRADIENT,
    MIDDLE_SURFACE,
    SHELL,
    SIMPSON,
    STANDALONE,
    THREE_D,
    UNIFORM,
)

import parts

reload(parts)
reload(tubes)


class Layup(ABCMeta):
    @property
    @abstractmethod
    def name(self):
        pass

    @property
    @abstractmethod
    def plies(self):
        pass


class ShellTube(parts.Part):
    def __init__(
        self,
        inner_radius,
        length,
        thickness,
        circ_seed,
        length_seed,
        model_name=parts.MODEL_NAME,
    ):
        # type: (float, float,float, int, int, str) -> None
        """Class to define a shell tube.

        Args:
            inner_radius (float): Inner radius of the tube.
            length (float): Length of the tube.
            thickness (float): Thickness of te tube.
            circ_seed (int): Seed for the number of elements along the circumference of the tube.
            length_seed (int): Seed for the number of elements along the length of the tube.
            model_name (str, optional): Name of the model. Defaults to parts.MODEL_NAME.

        Returns:
            None
        """
        self.inner_radius = inner_radius
        self.length = length
        self.thickness = thickness
        self.circ_seed = circ_seed
        self.length_seed = length_seed
        super(ShellTube, self).__init__(tubes.TUBE_NAME, model_name)

        return None

    def create_part(self, angle=180):
        # type: (float) -> None
        """Method to create the shell tube. The part is created by
        revolution. Thus the angle that is provided is the angle of revolution.
        The revolution angle is of 180 deg, such that the tube can be analysed
        with an applied bending load.

        Args:
            angle (int, optional): Rotation angle of the part. Defaults to 180.

        Returns:
            None
        """
        s = mdb.models[self.model_name].ConstrainedSketch(
            name="__profile__", sheetSize=200.0
        )
        g = s.geometry
        s.setPrimaryObject(option=STANDALONE)
        s.ConstructionLine(point1=(0.0, -100.0), point2=(0.0, 100.0))
        s.FixedConstraint(entity=g[2])
        s.Line(
            point1=(self.inner_radius, 0.0),
            point2=(self.inner_radius, self.length),
        )
        s.VerticalConstraint(entity=g[3], addUndoState=False)
        p = mdb.models[self.model_name].Part(
            name=self.name, dimensionality=THREE_D, type=DEFORMABLE_BODY
        )
        p.BaseShellRevolve(sketch=s, angle=angle, flipRevolveDirection=OFF)
        s.unsetPrimaryObject()
        del mdb.models[self.model_name].sketches["__profile__"]

        return None

    def create_part_set(self):
        self.create_face_set(
            self.name,
            abaqus_sets.Coordinates(0, self.length / 2, self.inner_radius),
        )

    @property
    def edges(self):
        # type: () -> list[abaqus_sets.EdgeSet]
        edges = [
            (
                tubes.TubeSets.SYM_Z_UPPER,
                abaqus_sets.Coordinates(self.inner_radius, self.length / 2, 0),
                self.length_seed,
            ),
            (
                tubes.TubeSets.SYM_Z_LOWER,
                abaqus_sets.Coordinates(
                    -self.inner_radius, self.length / 2, 0
                ),
                self.length_seed,
            ),
            (
                tubes.TubeSets.SYM_Y,
                abaqus_sets.Coordinates(0, 0, self.inner_radius),
                self.circ_seed,
            ),
            (
                tubes.TubeSets.END_CAP,
                abaqus_sets.Coordinates(0, self.length, self.inner_radius),
                self.circ_seed,
            ),
        ]
        return [
            abaqus_sets.EdgeSet(name, coord, seed)
            for name, coord, seed in edges
        ]

    @property
    def faces(self):
        # type: () -> list[abaqus_sets.SurfaceSet]
        return [
            abaqus_sets.SurfaceSet(
                self.name,
                abaqus_sets.Coordinates(0, self.length / 2, self.inner_radius),
            )
        ]

    def create_extraction_element_sets(self):
        # type: () -> None
        """Method to create a set of elements along the circumference of the
        tube's symmetry. This is to be used to extract the results.

        Returns:
            None
        """
        theta = math.pi / self.circ_seed
        delta = 0.5

        for i in range(self.circ_seed):
            theta_i = i * theta
            theta_ii = theta_i + theta
            self.extraction_set_name = (
                tubes.TubeSets.CIRCUMFERENTIAL_ELEMENT + "-" + str(i + 1)
            )
            theta_i = i * theta
            theta_ii = theta_i + theta
            x_min = self.inner_radius * math.cos(theta_ii) - delta
            x_max = self.inner_radius * math.cos(theta_i) + delta

            y_min = -delta
            y_max = self.length / self.length_seed + delta

            if theta_ii <= math.pi / 2:
                z_min = self.inner_radius * math.sin(theta_i) - delta
                z_max = self.inner_radius * math.sin(theta_ii) + delta
            else:
                z_min = self.inner_radius * math.sin(theta_ii) - delta
                z_max = self.inner_radius * math.sin(theta_i) + delta
            bounding_box = abaqus_sets.BoundingBox(
                x_min,
                y_min,
                z_min,
                x_max,
                y_max,
                z_max,
            )
            self.create_element_set(self.extraction_set_name, bounding_box)

        return None

    @property
    def element_type_region(self):
        return (self.part.faces[:],)

    def create_mesh_sets(self):
        # type: () -> None
        for edge in self.edges:
            self.create_node_set_from_edge_set(edge)

        self.create_extraction_element_sets()

    def create_laminate(self, layup, symmetric=False):
        # type: (Layup, bool) -> None
        # This is required for the field output generation
        self.layups = [parts.PartComponents.LAYUP]

        # This is the abaqus instance of the layup
        compositeLayup = self.create_compositeLayup(layup.name, symmetric)

        # Set the reference orientation of the layup
        surface_name = parts.PartComponents.CONNECTOR.join(
            [parts.PartComponents.SURFACE, self.name]
        )
        reference_edge_name = parts.PartComponents.CONNECTOR.join(
            [parts.PartComponents.EDGE, tubes.TubeSets.SYM_Z_UPPER]
        )
        self.set_composite_reference_orientation(
            compositeLayup, surface_name, reference_edge_name
        )

        # Add the plies to the layup
        for i, ply in enumerate(layup.plies, 1):
            self.create_ply(
                compositeLayup,
                ply,
                self.part.sets[self.name],
                "Ply-{ply_number}".format(ply_number=i),
            )

    def create_compositeLayup(self, layup_name, symmetric):
        # type: (str, bool) -> object
        """Method to create the abaqus instance of the composite layup. This
        is for a shell part.

        Args:
            layup_name (str): Name to be given to the layup.
            symmetric (bool): Whether the layup is to be created symmetric.

        Returns:
            CompositeLayup: Class of abaqus
        """
        compositeLayup = self.part.CompositeLayup(
            name=layup_name,
            description="",
            elementType=SHELL,
            offsetType=MIDDLE_SURFACE,
            symmetric=symmetric,
            thicknessAssignment=FROM_SECTION,
        )
        compositeLayup.Section(
            preIntegrate=OFF,
            integrationRule=SIMPSON,
            thicknessType=UNIFORM,
            poissonDefinition=DEFAULT,
            temperature=GRADIENT,
            useDensity=OFF,
        )

        return compositeLayup


def main():
    pass


if __name__ == "__main__":
    main()


# End
