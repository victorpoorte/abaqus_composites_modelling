"""
Material

Module to define the materials which are to be used in Abaqus.

Hydrogen Storage for Civil Aviation
Victor Poorte, 2023
"""


class PlyMaterial:
    def __init__(
        self,
        name,
        density,
        E1,
        E2,
        E3,
        v12,
        v13,
        v23,
        G12,
        G13,
        G23,
        alpha1,
        alpha2,
    ):
        # type: (str, float, float, float, float, float, float, float, float, float, float, float, float) -> None
        """Class to define the ply material in Abaqus.

        Args:
            name (str): Name of the material. This is to be used in later
            stages for the creation in the laminate.
            density (float): Density of the lamina.
            E1 (float): Elastic modulus in the longitudinal direction.
            E2 (float): Elastic modulus in the traverse direction.
            E3 (float): Elastic modulus in the out of plane direction.
            v12 (float): Poisson ratio in the 12 direction.
            v13 (float): Poisson ratio in the 13 direction.
            v23 (float): Poisson ratio in the 23 direction.
            G12 (float): Shear modulus in the 12 direction.
            G13 (float): Shear modulus in the 13 direction.
            G23 (float): Shear modulus in the 23 direction.
            alpha1 (float): Coefficient of thermal expansion in the
            longitudinal direction.
            alpha2 (float): Coefficient of thermal expansion in the
            traverse direction. Note that for the material the out of place
            thermal expansion is assumed to be equal to traverse value.

        Returns:
            _type_: _description_
        """
        self.name = name
        self.density = density
        self.E1 = E1
        self.E2 = E2
        self.E3 = E3
        self.v12 = v12
        self.v13 = v13
        self.v23 = v23
        self.G12 = G12
        self.G13 = G13
        self.G23 = G23
        self.alpha1 = alpha1
        self.alpha2 = alpha2

        return None

    @classmethod
    def T300_934(cls):
        """Class method to define the T300/934 material used in the paper of Xia."""
        mat_density = 1.4e-9  # [kg/m^3]
        mat_E1 = 141.1e3  # [MPa]
        mat_E2 = 10.7e3  # [MPa]
        mat_E3 = 10.7e3  # [MPa]
        mat_v12 = 0.268  # [-]
        mat_v13 = 0.268  # [-]s
        mat_v23 = 0.495  # [-]
        mat_G12 = 3.88e3  # [MPa]
        mat_G13 = 3.88e3  # [MPa]
        mat_G23 = 3.88e3  # [MPa]
        alpha1 = 0.006e-6
        alpha2 = 30.04e-6

        return cls(
            "T300/934",
            mat_density,
            mat_E1,
            mat_E2,
            mat_E3,
            mat_v12,
            mat_v13,
            mat_v23,
            mat_G12,
            mat_G13,
            mat_G23,
            alpha1,
            alpha2,
        )

    @classmethod
    def T300_N5208(cls):
        """Class method to define the T300/N5208 material used in the paper of Parnas."""
        mat_density = 1.4e-9  # [kg/m^3]
        mat_E1 = 181.0e3  # [MPa]
        mat_E2 = 10.3e3  # [MPa]
        mat_E3 = 10.3e3  # [MPa]
        mat_v12 = 0.28  # [-]
        mat_v13 = 0.28  # [-]
        mat_v23 = 0.28  # [-]
        mat_G12 = 7.17e3  # [MPa]
        mat_G13 = 7.17e3  # [MPa]
        mat_G23 = 7.17e3  # [MPa]
        alpha1 = 0.02e-6  # [-]
        alpha2 = 22.5e-6  # [-]

        return cls(
            "T300/N5208",
            mat_density,
            mat_E1,
            mat_E2,
            mat_E3,
            mat_v12,
            mat_v13,
            mat_v23,
            mat_G12,
            mat_G13,
            mat_G23,
            alpha1,
            alpha2,
        )


class FailureLoads:
    def __init__(
        self,
        longitudinal_tension,
        longitudinal_compression,
        traverse_tension,
        traverse_compression,
        in_plan_shear,
    ):
        # type: (float, float, float, float, float) -> None
        """Class to define the failure loads of a lamina.

        Args:
            longitudinal_tension (float): Tensile failure load in the
            longitudinal (fibre) direction.
            longitudinal_compression (float): Compressive failure load in the
            longitudinal (fibre) direction.
            traverse_tension (float): Tensile failure load in the traverse
            (matrix) direction.
            traverse_compression (float): Compressive failure load in the
            traverse (matrix) direction.
            in_plan_shear (float): In plane shear failure load.
        """
        self.longitudinal_tension = longitudinal_tension
        self.longitudinal_compression = longitudinal_compression
        self.traverse_tension = traverse_tension
        self.traverse_compression = traverse_compression
        self.in_plane_shear = in_plan_shear

    @classmethod
    def parnas_material(cls):
        """Class method to define the failure loads of the material used in the
        paper of Parnas."""
        fibre_tension = 1500  # [MPa]
        fibre_compression = 1500  # [MPa]
        matrix_tensions = 40  # [MPa]
        matrix_compression = 146  # [MPa]
        in_plan_shear = 68  # [MPa]

        return cls(
            fibre_tension,
            fibre_compression,
            matrix_tensions,
            matrix_compression,
            in_plan_shear,
        )


class Ply:
    def __init__(self, material, orientation, thickness):
        # type: (PlyMaterial, float, float) -> None
        """Class to define a ply.

        Args:
            material (PlyMaterial): Material of the ply/layer/
            orientation (float): Orientation of the layer. Note: In Abaqus the
            orientations are defined in degree.
            thickness (float): Thickness of the ply.
        """
        self.material = material
        self.orientation = orientation
        self.thickness = thickness


class Layup:
    def __init__(self, plies, name="Layup"):
        # type: (list[Ply], str) -> None
        """Class to define a layup or laminate.

        Args:
            plies (list[Ply]): List of plies of the layup.
            name (str, optional): Name of the layup. Used in Abaqus for
            referencing Defaults to "Layup".
        """
        self.name = name
        self.plies = plies

        return None

    @property
    def thickness(self):
        # type: () -> float
        """Total thickness of the layup"""
        return sum(ply.thickness for ply in self.plies)


def main():
    pass


if __name__ == "__main__":
    main()


# End
