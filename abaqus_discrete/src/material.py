class Ply:
    def __init__(self, material, thickness, orientation):
        self.material = material
        self.thickness = thickness
        self.orientation = orientation


class PlyMaterial:
    def __init__(
        self,
        name,
        E1,
        E2,
        v12,
        G12,
        G13,
        G23,
    ):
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
        self.E1 = E1
        self.E2 = E2
        self.v12 = v12
        self.G12 = G12
        self.G13 = G13
        self.G23 = G23

        return None

    @property
    def table(self):
        return ((self.E1, self.E2, self.v12, self.G12, self.G13, self.G23),)

    @classmethod
    def kassapoglou(cls, name="Material-1"):
        e1 = 73.1e3
        e2 = e1
        v12 = 0.05
        g12 = 5.17e3
        g13 = g12
        g23 = g12
        return cls(name, e1, e2, v12, g12, g13, g23)


def main():
    pass


if __name__ == "__main__":
    main()


# End
